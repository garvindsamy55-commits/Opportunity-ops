import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from backend.app.database import Base
import uuid

def generate_uuid():
    return str(uuid.uuid4())

class ApprovalRequest(Base):
    __tablename__ = "approval_requests"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    application_id = Column(String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True)
    execution_id = Column(String(36), nullable=False, index=True)
    
    # Action details
    requested_action = Column(String(255), nullable=False) # e.g. "Submit Final Application Form to CERN Summer Student Portal"
    opportunity_title = Column(String(512), nullable=False)
    website_domain = Column(String(255), nullable=False)
    target_url = Column(String(1024), nullable=False)
    
    # Critical security review fields
    form_fields = Column(JSON, default=list) 
    # [{"field": "Name", "value": "Jane Doe"}, {"field": "Email", "value": "jane@example.com"}]
    uploaded_documents = Column(JSON, default=list) 
    # [{"title": "Cover_Letter_v1.pdf", "hash": "..."}]
    potential_risks = Column(JSON, default=list) 
    # ["Irreversible submission", "Personal data transmission to third-party domain"]
    
    # Status: PENDING, APPROVED, REJECTED, EXPIRED
    status = Column(String(50), default="PENDING", index=True)
    
    # Time-bound security
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    resolution_notes = Column(Text, nullable=True)

    user = relationship("User", back_populates="approvals")
    application = relationship("Application", back_populates="approvals")
