from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from backend.app.schemas.opportunity import OpportunityOut

class ApplicationDocumentCreate(BaseModel):
    doc_type: str # COVER_LETTER, MOTIVATION_STATEMENT, RESEARCH_STATEMENT, QA_DRAFT, RESUME_SUGGESTION
    title: str
    content: str
    missing_info_flags: List[str] = Field(default_factory=list)

class ApplicationDocumentOut(BaseModel):
    id: str
    application_id: str
    doc_type: str
    title: str
    content: str
    version: int
    missing_info_flags: List[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class ApplicationPrepareRequest(BaseModel):
    opportunity_id: str
    requested_document_types: List[str] = Field(
        default=["COVER_LETTER", "MOTIVATION_STATEMENT", "QA_DRAFT"]
    )
    custom_instructions: Optional[str] = None

class FormDraftOut(BaseModel):
    id: str
    application_id: str
    target_url: str
    form_fields: List[Dict[str, Any]]
    screenshot_path: Optional[str]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class ApplicationOut(BaseModel):
    id: str
    user_id: str
    opportunity_id: str
    status: str
    deadline: Optional[datetime]
    status_history: List[Dict[str, Any]]
    notes: Optional[str]
    follow_up_reminders: List[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    opportunity: Optional[OpportunityOut] = None
    documents: List[ApplicationDocumentOut] = Field(default_factory=list)
    form_drafts: List[FormDraftOut] = Field(default_factory=list)

    class Config:
        from_attributes = True
