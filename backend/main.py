import uvicorn
from fastapi import FastAPI, UploadFile, File, Depends, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from database import engine, Base, get_db, Alert, CrawlLog, PolicyDocument
from schemas import AlertResponse, CrawlRequest, PolicyDocumentResponse, MetricsResponse
from chroma_store import add_policy_chunks, query_policies, get_total_chunks, delete_policy_document
from gemini_helper import extract_amendment, generate_delta_report, generate_side_by_side_comparison
import pdfplumber
import docx
import hashlib
import uuid
import os
import io
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="CompliSense PoC API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/policies/upload")
async def upload_policy(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF supported in PoC for now")
    
    # Read PDF text
    text = ""
    try:
        content = await file.read()
        pdf_file = io.BytesIO(content)
        with pdfplumber.open(pdf_file) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read PDF. It might be encrypted or corrupted. Error: {str(e)}")
    
    # Simple chunking by double newlines or naive length for PoC
    chunks = []
    raw_chunks = text.split('\n\n')
    for idx, rc in enumerate(raw_chunks):
        rc = rc.strip()
        if len(rc) > 20: # skip very small noise chunks
            chunk_id = str(uuid.uuid4())
            chunks.append({
                "id": chunk_id,
                "text": rc,
                "metadata": {
                    "filename": file.filename,
                    "chunk_index": idx
                }
            })
    if not chunks:
        raise HTTPException(status_code=400, detail="Could not extract any text. The document might be a scanned image or empty.")
        
    add_policy_chunks(chunks)
    
    # Save to DB
    doc = db.query(PolicyDocument).filter(PolicyDocument.filename == file.filename).first()
    if not doc:
        doc = PolicyDocument(filename=file.filename, clause_count=len(chunks))
        db.add(doc)
    else:
        doc.clause_count = len(chunks)
    db.commit()
    
    return {"message": f"Uploaded and indexed {len(chunks)} chunks from {file.filename}"}

@app.post("/api/compare_amendment")
async def compare_amendment(file: UploadFile = File(...)):
    if not (file.filename.endswith('.pdf') or file.filename.endswith('.docx')):
        raise HTTPException(status_code=400, detail="Only PDF and DOCX supported")
    
    text = ""
    try:
        content = await file.read()
        if file.filename.endswith('.pdf'):
            pdf_file = io.BytesIO(content)
            with pdfplumber.open(pdf_file) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        elif file.filename.endswith('.docx'):
            docx_file = io.BytesIO(content)
            doc = docx.Document(docx_file)
            text = "\n".join([para.text for para in doc.paragraphs])
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read document. Error: {str(e)}")
                
    if not text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from document. It might be a scanned image or empty.")
        
    extracted = extract_amendment(text)
    if not extracted:
        search_query = text[:2000] 
    else:
        search_query = f"{extracted.get('title', '')} {extracted.get('summary', '')} {extracted.get('obligation_impact', '')}"
        
    rag_results = query_policies(search_query, n_results=5)
    relevant_texts = []
    if rag_results and rag_results['documents']:
        relevant_texts = rag_results['documents'][0]
        
    comparison = generate_side_by_side_comparison(text, relevant_texts)
    
    if not comparison:
        raise HTTPException(status_code=500, detail="Failed to generate comparison")
        
    return comparison

@app.post("/api/crawler")
async def trigger_crawler(req: CrawlRequest, db: Session = Depends(get_db)):
    # Hash check for dedup
    content_hash = hashlib.sha256((req.url + req.content).encode('utf-8')).hexdigest()
    exists = db.query(CrawlLog).filter(CrawlLog.content_hash == content_hash).first()
    if exists:
        return {"message": "Content already processed", "status": "skipped"}
    
    # 1. Extract structured amendment via LLM
    extracted = extract_amendment(req.content)
    if not extracted or not extracted.get("is_compliance_obligation"):
        # Log and ignore noise
        log = CrawlLog(source_url=req.url, content_hash=content_hash)
        db.add(log)
        db.commit()
        return {"message": "Ignored regulatory noise", "status": "NO_ACTION"}
    
    # 2. RAG matching against policies
    search_query = f"{extracted['title']} {extracted['summary']} {extracted['obligation_impact']}"
    rag_results = query_policies(search_query, n_results=3)
    relevant_texts = []
    if rag_results and rag_results['documents']:
        relevant_texts = rag_results['documents'][0]
    
    # 3. Generate Delta Impact Report
    analysis = generate_delta_report(extracted, relevant_texts)
    if not analysis:
        raise HTTPException(status_code=500, detail="Failed to analyze impact")
    
    status = analysis.get("status", "NO_ACTION")
    delta_report = analysis.get("delta_report", "")
    
    # Save to DB
    alert = Alert(
        authority=extracted.get("authority"),
        title=extracted.get("title"),
        notification_no=extracted.get("notification_no"),
        category=extracted.get("category"),
        effective_date=extracted.get("effective_date"),
        is_compliance_obligation=extracted.get("is_compliance_obligation"),
        summary=extracted.get("summary"),
        obligation_impact=extracted.get("obligation_impact"),
        severity=extracted.get("severity"),
        status=status,
        delta_report=delta_report
    )
    db.add(alert)
    log = CrawlLog(source_url=req.url, content_hash=content_hash)
    db.add(log)
    db.commit()
    db.refresh(alert)
    
    return {"message": "Processed successfully", "alert": alert}

@app.get("/api/alerts", response_model=list[AlertResponse])
async def get_alerts(show_zero_action: bool = False, db: Session = Depends(get_db)):
    query = db.query(Alert)
    if not show_zero_action:
        query = query.filter(Alert.status != "NO_ACTION")
    alerts = query.order_by(Alert.id.desc()).all()
    return alerts

@app.get("/api/metrics", response_model=MetricsResponse)
async def get_metrics(db: Session = Depends(get_db)):
    total_scanned = db.query(CrawlLog).count()
    updates_required = db.query(Alert).filter(Alert.status == "UPDATE_REQUIRED").count()
    new_policies_needed = db.query(Alert).filter(Alert.status == "NEW_POLICY_NEEDED").count()
    high_severity = db.query(Alert).filter(Alert.severity == "High").count()
    
    return {
        "total_scanned": total_scanned,
        "updates_required": updates_required,
        "new_policies_needed": new_policies_needed,
        "high_severity": high_severity
    }

@app.get("/api/policies", response_model=list[PolicyDocumentResponse])
async def get_policies(db: Session = Depends(get_db)):
    return db.query(PolicyDocument).order_by(PolicyDocument.id.desc()).all()

@app.delete("/api/policies/{doc_id}")
async def delete_policy(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(PolicyDocument).filter(PolicyDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Policy not found")
    
    # Delete from Chroma
    delete_policy_document(doc.filename)
    
    # Delete from DB
    db.delete(doc)
    db.commit()
    return {"message": "Policy deleted"}

@app.get("/api/storage_stat")
async def get_storage_stat():
    return {"total_chunks": get_total_chunks()}

@app.post("/api/scan")
async def run_scan(db: Session = Depends(get_db)):
    # Simulate scanning the 2 endpoints with hardcoded demo data
    
    import uuid
    # 1. Ministry of Labour
    labor_url = f"https://gazette.gov.in/labor/2026/GSR412E?id={uuid.uuid4()}"
    labor_content = """
    Ministry of Labour & Employment
    NOTIFICATION
    New Delhi, the 1st October, 2026
    G.S.R. 412(E).—In exercise of the powers conferred by section 112 of the Factories Act, 1948, the Central Government hereby makes the following rules further to amend the Factories Rules, namely:—
    1. (1) These rules may be called the Factories (Amendment) Rules, 2026.
       (2) They shall come into force on the 1st day of November, 2026.
    2. In the Factories Rules, in rule 78, for the words "fifty hours", the words "one hundred and twenty-five hours" shall be substituted.
    Furthermore, the employer shall mandatorily deploy automated digital logging for overtime attendance tracking to ensure compliance with this limit.
    """
    
    # 2. eGazette (Administrative Noise)
    noise_url = f"https://gazette.gov.in/personnel/2026/transfer?id={uuid.uuid4()}"
    noise_content = """
    Ministry of Personnel, Public Grievances and Pensions
    ORDER
    New Delhi, the 5th October, 2026
    The President is pleased to appoint Shri A.K. Sharma, IAS (UP:2001), currently serving as Joint Secretary, Ministry of Home Affairs, to the post of Additional Secretary, Ministry of Finance, with immediate effect.
    """
    
    async def process_content(url, content):
        content_hash = hashlib.sha256((url + content).encode('utf-8')).hexdigest()
        exists = db.query(CrawlLog).filter(CrawlLog.content_hash == content_hash).first()
        if exists:
            return
        
        extracted = extract_amendment(content)
        if not extracted or not extracted.get("is_compliance_obligation"):
            log = CrawlLog(source_url=url, content_hash=content_hash)
            db.add(log)
            db.commit()
            return
            
        search_query = f"{extracted['title']} {extracted['summary']} {extracted['obligation_impact']}"
        rag_results = query_policies(search_query, n_results=3)
        relevant_texts = []
        if rag_results and rag_results['documents']:
            relevant_texts = rag_results['documents'][0]
        
        analysis = generate_delta_report(extracted, relevant_texts)
        if not analysis:
            return
            
        status = analysis.get("status", "NO_ACTION")
        delta_report = analysis.get("delta_report", "")
        
        alert = Alert(
            authority=extracted.get("authority"),
            title=extracted.get("title"),
            notification_no=extracted.get("notification_no"),
            category=extracted.get("category"),
            effective_date=extracted.get("effective_date"),
            is_compliance_obligation=extracted.get("is_compliance_obligation"),
            summary=extracted.get("summary"),
            obligation_impact=extracted.get("obligation_impact"),
            severity=extracted.get("severity"),
            status=status,
            delta_report=delta_report
        )
        db.add(alert)
        log = CrawlLog(source_url=url, content_hash=content_hash)
        db.add(log)
        db.commit()

    await process_content(labor_url, labor_content)
    await process_content(noise_url, noise_content)
    
    return {"message": "Scan completed"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
