import datetime
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from backend.app.database import Base
import uuid

def generate_uuid():
    return str(uuid.uuid4())

class Application(Base):
    __tablename__ = "applications"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    opportunity_id = Column(String(36), ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Statuses: DISCOVERED, EVALUATING, MATCHED, PREPARING, AWAITING_APPROVAL, READY_TO_SUBMIT, SUBMITTED, UNDER_REVIEW, ACCEPTED, REJECTED, FAILED, EXPIRED
    status = Column(String(50), default="DISCOVERED", index=True)
    deadline = Column(DateTime, nullable=True)
    
    # Audit & Status history
    status_history = Column(JSON, default=list)
    # [{"status": "MATCHED", "timestamp": "...", "note": "Met all criteria"}]
    
    notes = Column(Text, nullable=True)
    follow_up_reminders = Column(JSON, default=list)
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", back_populates="applications")
    opportunity = relationship("Opportunity", back_populates="applications")
    documents = relationship("ApplicationDocument", back_populates="application", cascade="all, delete-orphan")
    form_drafts = relationship("FormDraft", back_populates="application", cascade="all, delete-orphan")
    approvals = relationship("ApprovalRequest", back_populates="application", cascade="all, delete-orphan")

class ApplicationDocument(Base):
    __tablename__ = "application_documents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    application_id = Column(String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # COVER_LETTER, MOTIVATION_STATEMENT, RESEARCH_STATEMENT, QA_DRAFT, RESUME_SUGGESTION
    doc_type = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    version = Column(Integer, default=1)
    
    missing_info_flags = Column(JSON, default=list) # list of items the user needs to provide or verify
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    application = relationship("Application", back_populates="documents")

class FormDraft(Base):
    __tablename__ = "form_drafts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    application_id = Column(String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True)
    target_url = Column(String(1024), nullable=False)
    form_fields = Column(JSON, default=list) 
    # [{"field_name": "Full Name", "selector": "#name", "value": "Jane Doe", "status": "MAPPED"}]
    screenshot_path = Column(String(1024), nullable=True)
    status = Column(String(50), default="INSPECTED") # INSPECTED, FILLED, PENDING_APPROVAL, SUBMITTED
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    application = relationship("Application", back_populates="form_drafts")
