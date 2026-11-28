from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

class ApprovalActionRequest(BaseModel):
    notes: Optional[str] = None

class ApprovalRequestOut(BaseModel):
    id: str
    user_id: str
    application_id: str
    execution_id: str
    requested_action: str
    opportunity_title: str
    website_domain: str
    target_url: str
    form_fields: List[Dict[str, Any]]
    uploaded_documents: List[Dict[str, Any]]
    potential_risks: List[str]
    status: str # PENDING, APPROVED, REJECTED, EXPIRED
    expires_at: datetime
    created_at: datetime
    resolved_at: Optional[datetime]
    resolution_notes: Optional[str]

    class Config:
        from_attributes = True
