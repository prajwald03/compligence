from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class AmendmentExtraction(BaseModel):
    authority: str
    title: str
    notification_no: str
    category: str
    effective_date: str
    is_compliance_obligation: bool
    summary: str
    obligation_impact: str
    severity: str

class AlertResponse(BaseModel):
    id: int
    authority: str
    title: str
    notification_no: str
    category: str
    effective_date: str
    is_compliance_obligation: bool
    summary: str
    obligation_impact: str
    severity: str
    status: str
    created_at: datetime
    delta_report: Optional[str] = None
    
    model_config = {"from_attributes": True}

class CrawlRequest(BaseModel):
    url: str
    content: str

class PolicyDocumentResponse(BaseModel):
    id: int
    filename: str
    clause_count: int
    uploaded_at: datetime
    
    model_config = {"from_attributes": True}

class MetricsResponse(BaseModel):
    total_scanned: int
    updates_required: int
    new_policies_needed: int
    high_severity: int
