# 🛡️ CompliSense (Compligence)

> **AI-Powered Regulatory Compliance Intelligence Platform**
>
> CompliSense automatically monitors government gazette notifications, extracts regulatory amendments using Google Gemini AI, compares them against your company's internal policies stored in a vector database (ChromaDB), and generates actionable delta impact reports — telling you exactly which policies need updating and how.

---

## Table of Contents

- [The Problem It Solves](#the-problem-it-solves)
- [How It Works — The Big Picture](#how-it-works--the-big-picture)
- [High-Level Architecture](#high-level-architecture)
- [Project Structure](#project-structure)
- [Detailed File-by-File Breakdown](#detailed-file-by-file-breakdown)
  - [Backend Files](#backend-files)
  - [Frontend Files](#frontend-files)
  - [Utility / Helper Scripts](#utility--helper-scripts)
  - [Data Directory](#data-directory)
- [The Three Core Pipelines](#the-three-core-pipelines)
  - [Pipeline 1: Policy Ingestion](#pipeline-1-policy-ingestion-upload--vectorize)
  - [Pipeline 2: Regulatory Scan](#pipeline-2-regulatory-scan-crawl--analyze)
  - [Pipeline 3: Amendment Comparison](#pipeline-3-amendment-comparison-upload--compare)
- [Database Schema](#database-schema)
- [API Reference](#api-reference)
- [Technology Stack](#technology-stack)
- [How to Run](#how-to-run)
- [Demo Walkthrough](#demo-walkthrough)

---

## The Problem It Solves

Indian companies must comply with regulations from dozens of government bodies (Ministry of Labour, MCA, RBI, SEBI, etc.). When a new gazette notification is published — say, changing the overtime limit from 50 hours to 125 hours — the compliance team must:

1. **Find** the notification (buried in hundreds of gazette entries daily)
2. **Understand** if it's a real compliance obligation or just administrative noise (like a bureaucrat transfer)
3. **Map** it to the company's existing internal policies
4. **Identify** the exact clauses that need changing
5. **Draft** the updated policy language

**CompliSense automates all five steps using AI + RAG (Retrieval-Augmented Generation).**

---

## How It Works — The Big Picture

```mermaid
graph LR
    A["🏛️ Government<br/>Gazette Sources"] -->|Crawl / Scan| B["🤖 Gemini AI<br/>Extract & Classify"]
    B -->|"Is it compliance?<br/>YES"| C["🔍 ChromaDB<br/>RAG Search"]
    B -->|"Is it noise?<br/>NO"| D["🗑️ Discard"]
    C -->|"Matching Policy<br/>Chunks"| E["📊 Gemini AI<br/>Delta Report"]
    E --> F["🚨 Alert Dashboard<br/>with Redline Diff"]

    style A fill:#e0e7ff,stroke:#4f46e5,color:#1e1b4b
    style B fill:#fef3c7,stroke:#d97706,color:#78350f
    style C fill:#d1fae5,stroke:#059669,color:#064e3b
    style D fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    style E fill:#fef3c7,stroke:#d97706,color:#78350f
    style F fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
```

---

## High-Level Architecture

```mermaid
graph TB
    subgraph FRONTEND["🖥️ Frontend — Single Page App"]
        UI["index.html<br/>Alpine.js + Tailwind CSS"]
    end

    subgraph BACKEND["⚙️ Backend — FastAPI Server"]
        MAIN["main.py<br/>API Routes & Orchestration"]
        GEMINI["gemini_helper.py<br/>Gemini AI Integration"]
        CHROMA["chroma_store.py<br/>Vector DB Operations"]
        DB["database.py<br/>SQLAlchemy ORM Models"]
        SCHEMA["schemas.py<br/>Pydantic Validation"]
    end

    subgraph STORAGE["💾 Persistent Storage"]
        SQLITE["SQLite DB<br/>complisense.db"]
        CHROMADB["ChromaDB<br/>chroma_db/"]
    end

    subgraph EXTERNAL["☁️ External Services"]
        GAPI["Google Gemini API<br/>LLM Processing"]
        STEF["SentenceTransformers<br/>all-MiniLM-L6-v2"]
    end

    UI <-->|"REST API<br/>HTTP :8000"| MAIN
    MAIN --> GEMINI
    MAIN --> CHROMA
    MAIN --> DB
    MAIN --> SCHEMA
    DB --> SQLITE
    CHROMA --> CHROMADB
    GEMINI --> GAPI
    CHROMA --> STEF

    style FRONTEND fill:#eff6ff,stroke:#3b82f6,color:#1e3a5f
    style BACKEND fill:#fefce8,stroke:#ca8a04,color:#713f12
    style STORAGE fill:#f0fdf4,stroke:#16a34a,color:#14532d
    style EXTERNAL fill:#fdf2f8,stroke:#db2777,color:#831843
```

---

## Project Structure

```
compligence/
├── backend/                          # All server-side code
│   ├── main.py                       # 🎯 FastAPI app — all API endpoints & orchestration logic
│   ├── database.py                   # 🗄️ SQLAlchemy models & DB connection (SQLite)
│   ├── gemini_helper.py              # 🤖 Google Gemini AI — extraction, delta reports, comparisons
│   ├── chroma_store.py               # 🔍 ChromaDB vector store — add, query, delete policy chunks
│   ├── schemas.py                    # 📐 Pydantic request/response models for API validation
│   ├── start_backend.ps1             # 🚀 PowerShell script to start the backend server
│   ├── create_sample_pdf.py          # 📄 Generates a sample employee handbook PDF for testing
│   ├── create_amendment_pdf.py       # 📄 Generates a sample government amendment PDF for testing
│   ├── upload_sample_policy.py       # 📤 Script to upload the sample PDF via API
│   ├── sample_employee_handbook.pdf  # 📑 Pre-generated sample company policy document
│   ├── sample_amendment.pdf          # 📑 Pre-generated sample gazette amendment document
│   └── data/                         # 💾 Persistent storage directory
│       ├── complisense.db            #     SQLite database file
│       └── chroma_db/                #     ChromaDB vector database directory
│
├── frontend/                         # All client-side code
│   └── index.html                    # 🖥️ Complete SPA — UI, state management, API calls
│
└── venv/                             # Python virtual environment
```

---

## Detailed File-by-File Breakdown

### Backend Files

---

#### 1. `main.py` — The Brain (API Server & Orchestrator)

> **294 lines** · FastAPI application with 9 API endpoints

This is the central nervous system of the entire application. It imports every other backend module and wires them together.

```mermaid
graph TD
    MAIN["main.py"]
    
    MAIN -->|imports| DB["database.py<br/>Models & Session"]
    MAIN -->|imports| SCH["schemas.py<br/>Validation"]
    MAIN -->|imports| CHR["chroma_store.py<br/>Vector Ops"]
    MAIN -->|imports| GEM["gemini_helper.py<br/>AI Processing"]
    MAIN -->|uses| PDF["pdfplumber<br/>PDF Text Extraction"]
    MAIN -->|uses| DOCX["python-docx<br/>DOCX Text Extraction"]

    style MAIN fill:#fbbf24,stroke:#b45309,color:#78350f
```

**What it does step by step:**

| Line Range | What Happens |
|---|---|
| `1–14` | Imports all dependencies: FastAPI, SQLAlchemy, pdfplumber, docx, hashlib, and all local modules |
| `16–24` | Creates the FastAPI app instance and configures CORS middleware (allows all origins for PoC) |
| `26–73` | **`POST /api/policies/upload`** — Reads a PDF, splits text into chunks by double-newline, assigns UUIDs to each chunk, stores them in ChromaDB, and records the document in SQLite |
| `75–116` | **`POST /api/compare_amendment`** — Accepts a PDF/DOCX amendment, extracts text, calls Gemini to understand it, uses RAG to find matching policies, and returns a side-by-side comparison |
| `118–170` | **`POST /api/crawler`** — The core pipeline: receives raw gazette text → SHA-256 dedup check → Gemini extraction → noise filtering → RAG matching → delta report generation → saves alert to DB |
| `172–178` | **`GET /api/alerts`** — Returns all alerts, with optional filter to hide `NO_ACTION` items |
| `180–192` | **`GET /api/metrics`** — Dashboard summary: total scanned, updates required, new policies needed, high severity count |
| `194–210` | **`GET /api/policies`** and **`DELETE /api/policies/{id}`** — CRUD for policy documents |
| `212–214` | **`GET /api/storage_stat`** — Returns total chunks count from ChromaDB |
| `216–290` | **`POST /api/scan`** — Demo scan endpoint with hardcoded gazette data: one real amendment (Factories Act overtime change) and one noise entry (bureaucrat transfer). Processes both through the full pipeline |
| `292–294` | Entry point: runs uvicorn on `0.0.0.0:8000` |

---

#### 2. `database.py` — The Memory (ORM & Persistence)

> **51 lines** · SQLAlchemy ORM setup with 3 tables

```mermaid
erDiagram
    CRAWL_LOGS {
        int id PK
        string source_url
        string content_hash UK "SHA-256 for dedup"
        datetime scraped_at
    }
    
    POLICY_DOCUMENTS {
        int id PK
        string filename UK
        int clause_count
        datetime uploaded_at
    }
    
    ALERTS {
        int id PK
        string authority "e.g. Ministry of Labour"
        string title "Amendment title"
        string notification_no "e.g. G.S.R. 412(E)"
        string category "LABOR | TAX | CORPORATE | OTHER"
        string effective_date
        bool is_compliance_obligation
        string summary
        string obligation_impact "What company must do"
        string severity "High | Medium | Low"
        string status "UPDATE_REQUIRED | NEW_POLICY_NEEDED | NO_ACTION"
        datetime created_at
        string delta_report "Markdown formatted diff/analysis"
    }
```

**What it does step by step:**

| Line Range | What Happens |
|---|---|
| `1–4` | Imports SQLAlchemy components and datetime |
| `6–11` | Creates SQLite engine at `./data/complisense.db`, configures session factory, and creates the declarative base |
| `13–18` | **`CrawlLog` model** — Tracks every URL processed. The `content_hash` (SHA-256) column with a unique constraint prevents the same content from being processed twice |
| `20–25` | **`PolicyDocument` model** — Metadata about each uploaded policy PDF: filename and how many chunks were extracted |
| `27–41` | **`Alert` model** — The richest table. Stores everything Gemini extracts from an amendment plus the final analysis status and delta report |
| `43` | `Base.metadata.create_all()` — Auto-creates all tables on import (migrations-free for PoC) |
| `45–50` | **`get_db()`** — FastAPI dependency injector. Yields a DB session, guarantees cleanup via `finally` |

---

#### 3. `gemini_helper.py` — The Intelligence (AI/LLM Layer)

> **134 lines** · Google Gemini AI integration with model fallback chain

This file is the AI brain. It sends carefully crafted prompts to Google Gemini and parses the structured JSON responses.

```mermaid
graph TD
    subgraph FALLBACK_CHAIN["Model Fallback Chain"]
        M1["gemini-3.5-flash-lite"] -->|fails| M2["gemini-3.8-flash"]
        M2 -->|fails| M3["gemini-3.5-flash"]
        M3 -->|fails| M4["gemini-3.1-flash-lite"]
    end

    GWF["generate_with_fallback()"] --> FALLBACK_CHAIN
    
    EA["extract_amendment()"] --> GWF
    GDR["generate_delta_report()"] --> GWF
    GSBS["generate_side_by_side_comparison()"] --> GWF

    style FALLBACK_CHAIN fill:#fef3c7,stroke:#d97706
```

**What it does step by step:**

| Line Range | What Happens |
|---|---|
| `1–7` | Imports, reads `GEMINI_API_KEY` from environment, and configures the Gemini SDK |
| `9–14` | **Fallback model list** — If one model is overloaded or fails, it tries the next (resilience) |
| `16–30` | **Two generation configs**: one for JSON output (`temperature=0.1`, strict) and one for plain text (`temperature=0.2`, slightly more creative) |
| `32–40` | Creates default model instances (kept for backward compatibility) |
| `42–65` | **`generate_with_fallback()`** — The core function. Tries each model in order, strips markdown fences from responses, parses JSON, and returns. Logs failures and continues to next model |
| `67–88` | **`extract_amendment()`** — Takes raw gazette text and sends a detailed prompt asking Gemini to extract: authority, title, notification number, category (LABOR/TAX/CORPORATE/OTHER), effective date, whether it's a real compliance obligation, summary, obligation impact, and severity. Returns structured JSON |
| `90–111` | **`generate_delta_report()`** — Takes the extracted amendment data + relevant policy snippets from RAG, asks Gemini to determine: `UPDATE_REQUIRED`, `NEW_POLICY_NEEDED`, or `NO_ACTION`, and generate a detailed markdown delta report with redline diffs |
| `113–133` | **`generate_side_by_side_comparison()`** — Takes amendment text + relevant policies, returns a JSON with `amendment_clause` (what the government says) and `policy_update` (what the company needs to change) |

---

#### 4. `chroma_store.py` — The Search Engine (Vector Database)

> **45 lines** · ChromaDB vector store with SentenceTransformer embeddings

This file manages the semantic search layer. It converts policy text into vector embeddings and enables "find me policies similar to this amendment" queries.

```mermaid
graph LR
    subgraph CHROMA["ChromaDB Vector Store"]
        COLL["Collection:<br/>company_policies"]
    end
    
    EMB["SentenceTransformer<br/>all-MiniLM-L6-v2"] -->|"Generates 384-dim<br/>embeddings"| COLL
    
    ADD["add_policy_chunks()"] -->|"Store"| COLL
    QUERY["query_policies()"] -->|"Semantic Search"| COLL
    COUNT["get_total_chunks()"] -->|"Count"| COLL
    DEL["delete_policy_document()"] -->|"Delete by filename"| COLL

    style CHROMA fill:#d1fae5,stroke:#059669,color:#064e3b
    style EMB fill:#e0e7ff,stroke:#4f46e5,color:#1e1b4b
```

**What it does step by step:**

| Line Range | What Happens |
|---|---|
| `1–4` | Imports ChromaDB and the embedding functions utility |
| `6–16` | Creates a **persistent** ChromaDB client (data survives restarts) at `./data/chroma_db/`. Initializes the `all-MiniLM-L6-v2` sentence transformer for generating 384-dimensional embeddings. Gets or creates a collection named `company_policies` |
| `18–31` | **`add_policy_chunks()`** — Takes a list of chunk dicts (each with `id`, `text`, `metadata`), extracts them into parallel arrays, and batch-inserts into ChromaDB |
| `33–38` | **`query_policies()`** — Performs semantic similarity search. Given a query text, finds the `n_results` most similar policy chunks. ChromaDB handles embedding the query and computing cosine similarity |
| `40–41` | **`get_total_chunks()`** — Returns the total number of chunks stored in the collection |
| `43–44` | **`delete_policy_document()`** — Deletes all chunks belonging to a specific filename using ChromaDB's metadata filter |

---

#### 5. `schemas.py` — The Contract (API Validation)

> **50 lines** · Pydantic models for request/response validation

```mermaid
classDiagram
    class AmendmentExtraction {
        +str authority
        +str title
        +str notification_no
        +str category
        +str effective_date
        +bool is_compliance_obligation
        +str summary
        +str obligation_impact
        +str severity
    }
    
    class AlertResponse {
        +int id
        +str status
        +datetime created_at
        +str delta_report
        +config: from_attributes
    }
    
    class CrawlRequest {
        +str url
        +str content
    }
    
    class PolicyDocumentResponse {
        +int id
        +str filename
        +int clause_count
        +datetime uploaded_at
    }
    
    class MetricsResponse {
        +int total_scanned
        +int updates_required
        +int new_policies_needed
        +int high_severity
    }

    AmendmentExtraction <|-- AlertResponse : extends fields
```

**What it does:**

- **`AmendmentExtraction`** — Schema for what Gemini extracts from raw gazette text
- **`AlertResponse`** — What the `/api/alerts` endpoint returns (includes `id`, `created_at`, `delta_report` on top of extraction fields)
- **`CrawlRequest`** — What the `/api/crawler` endpoint expects (a URL + raw content)
- **`PolicyDocumentResponse`** — What the `/api/policies` endpoint returns
- **`MetricsResponse`** — Dashboard summary numbers
- `model_config = {"from_attributes": True}` enables automatic conversion from SQLAlchemy ORM objects

---

### Frontend Files

---

#### 6. `index.html` — The Dashboard (Complete SPA)

> **624 lines** · Single-file application with Alpine.js + Tailwind CSS

```mermaid
graph TB
    subgraph HTML["index.html — Single Page App"]
        subgraph LIBS["External Libraries"]
            TW["Tailwind CSS<br/>Styling"]
            ALP["Alpine.js<br/>Reactivity"]
            MRK["Marked.js<br/>Markdown Rendering"]
        end

        subgraph TABS["Three Main Tabs"]
            T1["📊 Policy Impact Report<br/>Amendment comparison zone<br/>Actionable findings list<br/>Redline diff viewer"]
            T2["📁 Company Policies<br/>Drag-and-drop upload<br/>Indexed documents table<br/>Vector storage status"]
            T3["🌐 Regulatory Sources<br/>Monitored portals list<br/>Status indicators"]
        end

        subgraph STATE["Alpine.js State"]
            S1["alerts array"]
            S2["metrics object"]
            S3["policies array"]
            S4["storageStat object"]
            S5["compareResult object"]
        end

        HEADER["Header Bar<br/>Logo and Title<br/>Last scan time<br/>Run Scan button"]
        METRICS["4 Metric Cards<br/>Total Scanned<br/>Updates Required<br/>New Policies Needed<br/>High Severity"]
    end

    style HTML fill:#eff6ff,stroke:#3b82f6
    style TABS fill:#f8fafc,stroke:#94a3b8
    style STATE fill:#fef3c7,stroke:#d97706
```

**What it does section by section:**

| Line Range | Section | Description |
|---|---|---|
| `1–70` | **Head and Styles** | Loads Tailwind CSS (CDN), Alpine.js (reactive framework), Marked.js (markdown parser), and Google Fonts (Inter). Custom CSS for markdown diff styling (green for additions, red with strikethrough for removals) |
| `71–103` | **Header Bar** | Sticky top bar with app logo, "Last scan" timestamp, and the "Run Scan Now" button with a loading spinner animation |
| `108–125` | **Metric Cards** | Four glassmorphism cards showing: Total Scanned, Updates Required, New Policies Needed, High Severity. Values are reactively bound to API data |
| `127–144` | **Tab Navigation** | Three tabs with active state highlighting: Policy Impact Report, Company Policies, Regulatory Sources |
| `147–273` | **Tab 1: Policy Impact Report** | The main working area. Contains a drag-and-drop zone for amendment files (PDF/DOCX) that triggers side-by-side comparison, and a list of all actionable findings with color-coded status badges and markdown-rendered delta reports |
| `276–363` | **Tab 2: Company Policies** | Left column: drag-and-drop PDF upload zone + ChromaDB chunk counter. Right column: table of all indexed documents with filename, clause count, upload date, and delete button |
| `365–425` | **Tab 3: Regulatory Sources** | Grid of monitored government portals (eGazette, Ministry of Labour, MCA, RBI, SEBI, TeamLease RegTech) with active/inactive status indicators and external links |
| `429–621` | **JavaScript / Alpine.js** | Custom Marked.js renderer for diff syntax highlighting, and the complete `compligence()` Alpine.js component with: state variables, `init()` method, all `fetch*()` API calls, file upload/drop handlers, scan trigger, and markdown rendering |

---

### Utility / Helper Scripts

---

#### 7. `create_sample_pdf.py` — Test Data Generator

> **33 lines** · Uses ReportLab to generate a fake employee handbook PDF

Creates `sample_employee_handbook.pdf` with three sections:
- Section 1: General Conduct
- Section 2: Working Hours and Overtime (the key section — states "50 hours per quarter" and "manual ledger")
- Section 3: Environmental Policy

**Purpose:** This is the company policy that the amendment will conflict with, demonstrating the delta detection.

---

#### 8. `create_amendment_pdf.py` — Test Data Generator

> **37 lines** · Uses ReportLab to generate a fake government gazette amendment PDF

Creates `sample_amendment.pdf` simulating a real Indian gazette notification:
- Ministry of Labour and Employment notification
- G.S.R. 412(E) — Factories (Amendment) Rules, 2026
- Changes "fifty hours" to "one hundred and twenty-five hours"
- Mandates "automated digital logging" for overtime tracking

**Purpose:** This amendment directly conflicts with the sample handbook's overtime policy, creating a perfect demo scenario.

---

#### 9. `upload_sample_policy.py` — Test Helper

> **15 lines** · Uploads the sample handbook to the running API

A simple script that POSTs the PDF to `http://localhost:8000/policies/upload` so you don't have to use the UI during testing.

---

#### 10. `start_backend.ps1` — Launch Script

> **4 lines** · Sets the Gemini API key and starts uvicorn

```powershell
$env:GEMINI_API_KEY = "your-api-key-here"
..\venv\Scripts\python.exe -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

---

### Data Directory

| Path | Description |
|---|---|
| `data/complisense.db` | SQLite database storing alerts, crawl logs, and policy document metadata |
| `data/chroma_db/` | ChromaDB persistent storage — contains the vectorized policy chunks and their embeddings |

---

## The Three Core Pipelines

### Pipeline 1: Policy Ingestion (Upload and Vectorize)

> *"Give me your company handbook, I'll remember every clause."*

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant main.py
    participant pdfplumber
    participant chroma_store
    participant database

    User->>Frontend: Drags PDF into upload zone
    Frontend->>main.py: POST /api/policies/upload (multipart)
    main.py->>pdfplumber: Extract text from PDF
    pdfplumber-->>main.py: Raw text string
    main.py->>main.py: Split by double-newline<br/>Filter chunks > 20 chars<br/>Assign UUIDs
    main.py->>chroma_store: add_policy_chunks(chunks)
    Note over chroma_store: SentenceTransformer embeds<br/>each chunk into 384-dim vector<br/>Stores in ChromaDB
    main.py->>database: Upsert PolicyDocument record<br/>(filename + clause_count)
    main.py-->>Frontend: "Uploaded N chunks from file"
    Frontend->>Frontend: Refresh policies table and chunk count
```

**Key Design Decisions:**
- **Chunking strategy:** Split by `\n\n` (paragraph boundaries) — simple but effective for structured policy documents
- **Minimum chunk size:** 20 characters — filters out noise like blank lines and section headers
- **Embedding model:** `all-MiniLM-L6-v2` — runs locally, no API calls needed, fast, 384-dimensional vectors

---

### Pipeline 2: Regulatory Scan (Crawl and Analyze)

> *"Scan the gazette, find what matters, tell me what to fix."*

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant main.py
    participant gemini_helper
    participant chroma_store
    participant database

    User->>Frontend: Clicks "Run Scan Now"
    Frontend->>main.py: POST /api/scan
    
    Note over main.py: Process Item 1:<br/>Factories Act Amendment
    main.py->>main.py: SHA-256 hash check (dedup)
    main.py->>gemini_helper: extract_amendment(raw_text)
    Note over gemini_helper: Gemini AI classifies:<br/>is_compliance_obligation = true<br/>category = LABOR<br/>severity = High
    gemini_helper-->>main.py: Structured JSON
    main.py->>chroma_store: query_policies(search_query, n=3)
    Note over chroma_store: Semantic search finds<br/>matching policy chunks<br/>about overtime and working hours
    chroma_store-->>main.py: Top 3 relevant policy snippets
    main.py->>gemini_helper: generate_delta_report(amendment, policies)
    Note over gemini_helper: Gemini compares and outputs:<br/>status = UPDATE_REQUIRED<br/>delta_report = markdown with<br/>redline diff showing old vs new
    gemini_helper-->>main.py: status and delta_report
    main.py->>database: Save Alert + CrawlLog
    
    Note over main.py: Process Item 2:<br/>Bureaucrat Transfer Order
    main.py->>gemini_helper: extract_amendment(noise_text)
    Note over gemini_helper: Gemini classifies:<br/>is_compliance_obligation = false
    gemini_helper-->>main.py: is_compliance_obligation false
    main.py->>database: Save CrawlLog only (no alert)
    
    main.py-->>Frontend: Scan completed
    Frontend->>Frontend: Refresh alerts, metrics, everything
```

**Key Design Decisions:**
- **Deduplication:** SHA-256 hash of URL + content prevents reprocessing
- **Noise filtering:** Gemini's first job is classification — only real compliance obligations proceed further
- **RAG search:** Uses the amendment's title + summary + obligation as the search query (concatenated) for maximum semantic coverage
- **Delta reports:** Gemini generates markdown with diff/redline syntax so the frontend can render it with visual highlighting

---

### Pipeline 3: Amendment Comparison (Upload and Compare)

> *"Upload any government amendment PDF, I'll show you side-by-side what needs to change."*

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant main.py
    participant gemini_helper
    participant chroma_store

    User->>Frontend: Drops amendment PDF/DOCX
    Frontend->>main.py: POST /api/compare_amendment (multipart)
    main.py->>main.py: Extract text via pdfplumber or python-docx
    main.py->>gemini_helper: extract_amendment(text)
    gemini_helper-->>main.py: Extracted fields or null
    main.py->>main.py: Build search query from extracted fields<br/>or use first 2000 chars of raw text
    main.py->>chroma_store: query_policies(search_query, n=5)
    chroma_store-->>main.py: Top 5 matching policy chunks
    main.py->>gemini_helper: generate_side_by_side_comparison(text, policies)
    gemini_helper-->>main.py: amendment_clause and policy_update
    main.py-->>Frontend: JSON with both sides
    Frontend->>Frontend: Renders side-by-side view
```

---

## Database Schema

```mermaid
erDiagram
    CRAWL_LOGS ||--o{ ALERTS : "triggers creation of"
    POLICY_DOCUMENTS ||--o{ CHROMA_VECTORS : "chunks stored as"
    
    CRAWL_LOGS {
        int id PK "Auto-increment"
        string source_url "gazette URL"
        string content_hash "SHA-256 unique"
        datetime scraped_at "UTC timestamp"
    }
    
    ALERTS {
        int id PK "Auto-increment"
        string authority "Ministry name"
        string title "Amendment title"
        string notification_no "GSR number"
        string category "LABOR or TAX or CORPORATE or OTHER"
        string effective_date "YYYY-MM-DD"
        bool is_compliance_obligation "true or false"
        string summary "1-2 sentence summary"
        string obligation_impact "What to do"
        string severity "High or Medium or Low"
        string status "UPDATE_REQUIRED or NEW_POLICY_NEEDED or NO_ACTION"
        datetime created_at "UTC timestamp"
        string delta_report "Markdown analysis"
    }
    
    POLICY_DOCUMENTS {
        int id PK "Auto-increment"
        string filename "Unique filename"
        int clause_count "Number of chunks"
        datetime uploaded_at "UTC timestamp"
    }
    
    CHROMA_VECTORS {
        string id PK "UUID"
        string text "Chunk content"
        string embedding "384-dim vector"
        string metadata "filename and chunk_index"
    }
```

> **Note:** `CHROMA_VECTORS` is not a SQLite table — it lives inside ChromaDB's own storage engine. The diagram shows the logical relationship.

---

## API Reference

| Method | Endpoint | Purpose | Input | Output |
|---|---|---|---|---|
| `POST` | `/api/policies/upload` | Upload and vectorize a company policy PDF | `multipart/form-data` (PDF) | `{"message": "Uploaded N chunks"}` |
| `GET` | `/api/policies` | List all uploaded policy documents | — | `PolicyDocumentResponse[]` |
| `DELETE` | `/api/policies/{id}` | Delete a policy from DB and ChromaDB | Path param: doc ID | `{"message": "Policy deleted"}` |
| `POST` | `/api/scan` | Run regulatory scan with demo data | — | `{"message": "Scan completed"}` |
| `POST` | `/api/crawler` | Process raw gazette content | `{"url": "...", "content": "..."}` | Alert object or skip message |
| `POST` | `/api/compare_amendment` | Upload amendment for comparison | `multipart/form-data` (PDF/DOCX) | `{"amendment_clause": "...", "policy_update": "..."}` |
| `GET` | `/api/alerts` | Get compliance alerts | `?show_zero_action=true/false` | `AlertResponse[]` |
| `GET` | `/api/metrics` | Dashboard summary metrics | — | `MetricsResponse` |
| `GET` | `/api/storage_stat` | ChromaDB chunk count | — | `{"total_chunks": N}` |

---

## Technology Stack

```mermaid
mindmap
    root((CompliSense))
        Backend
            Python 3.x
            FastAPI
                Uvicorn ASGI Server
                Pydantic v2 Validation
            SQLAlchemy ORM
                SQLite Database
            Google Gemini AI
                Multi-model Fallback
                JSON Structured Output
            ChromaDB
                Persistent Vector Store
            SentenceTransformers
                all-MiniLM-L6-v2
            pdfplumber
                PDF Text Extraction
            python-docx
                DOCX Text Extraction
        Frontend
            HTML5 SPA
            Tailwind CSS CDN
                Glassmorphism Design
            Alpine.js
                Reactive State Management
            Marked.js
                Markdown to HTML
                Custom Diff Renderer
            Google Fonts
                Inter Typeface
        DevOps
            PowerShell Scripts
            Python venv
            HTTP Dev Server
```

---

## How to Run

### Prerequisites
- Python 3.10+
- A Google Gemini API key

### 1. Start the Backend

```powershell
cd backend
$env:GEMINI_API_KEY = "your-gemini-api-key"
..\venv\Scripts\python.exe -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Start the Frontend

```powershell
cd frontend
..\venv\Scripts\python -m http.server 8080
```

### 3. Open the App

Navigate to `http://localhost:8080` in your browser.

---

## Demo Walkthrough

```mermaid
graph TD
    S1["1. Upload Policy<br/>Go to Company Policies tab<br/>Upload sample_employee_handbook.pdf"] --> S2
    S2["2. Verify Indexing<br/>See document in table<br/>Check chunk count in ChromaDB"] --> S3
    S3["3. Run Scan<br/>Click Run Scan Now button<br/>Backend processes 2 gazette items"] --> S4
    S4["4. See Results<br/>Noise - bureaucrat transfer - is discarded<br/>Amendment - overtime change - creates alert"]
    S4 --> S5
    S5["5. Review Alert<br/>Status: UPDATE_REQUIRED<br/>Severity: High<br/>Delta report shows redline diff:<br/>50 hours changed to 125 hours<br/>manual ledger changed to automated digital logging"]
    S5 --> S6
    S6["6. Compare Amendment<br/>Go to Policy Impact tab<br/>Upload sample_amendment.pdf<br/>See side-by-side comparison"]

    style S1 fill:#e0e7ff,stroke:#4f46e5
    style S2 fill:#d1fae5,stroke:#059669
    style S3 fill:#fef3c7,stroke:#d97706
    style S4 fill:#fee2e2,stroke:#dc2626
    style S5 fill:#ede9fe,stroke:#7c3aed
    style S6 fill:#fce7f3,stroke:#db2777
```

**The demo scenario:**
- Your company handbook says overtime is capped at **50 hours** and tracked via **manual ledger**
- The government passes a new rule changing the cap to **125 hours** and mandating **automated digital logging**
- CompliSense detects the conflict, shows you exactly what changed, and tells you what to update in your policy

---

> Built with FastAPI, Google Gemini AI, ChromaDB, and Alpine.js
#   c o m p l i g e n c e  
 #   c o m p l i g e n c e  
 