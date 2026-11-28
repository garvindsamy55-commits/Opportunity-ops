import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Float
from sqlalchemy.orm import relationship
from backend.app.database import Base
import uuid

def generate_uuid():
    return str(uuid.uuid4())

class MatchEvaluation(Base):
    __tablename__ = "match_evaluations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    opportunity_id = Column(String(36), ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Eligibility status: ELIGIBLE, INELIGIBLE, UNCERTAIN, NEEDS_MANUAL_VERIFICATION
    eligibility_status = Column(String(50), nullable=False, index=True)
    
    overall_match_score = Column(Float, nullable=False) # 0.0 to 100.0%
    semantic_relevance_score = Column(Float, nullable=False) # 0.0 to 100.0%
    
    # Detailed explainability
    eligibility_checks = Column(JSON, default=list)
    # [
    #   {"criterion": "Education Level", "requirement": "Undergraduate", "student_value": "Undergraduate", "passed": true, "is_mandatory": true, "reason": "Matches student status"},
    #   {"criterion": "Academic Discipline", "requirement": "Computer Science / STEM", "student_value": "Computer Science", "passed": true, "is_mandatory": true, "reason": "Direct match"},
    #   {"criterion": "GPA Requirement", "requirement": ">= 3.5", "student_value": "3.85", "passed": true, "is_mandatory": true, "reason": "3.85 exceeds minimum 3.5"},
    #   {"criterion": "Deadline Validity", "requirement": "Future date", "student_value": "Active", "passed": true, "is_mandatory": true, "reason": "Deadline active"}
    # ]
    
    matched_skills = Column(JSON, default=list)
    missing_requirements = Column(JSON, default=list)
    reasons_for_recommendation = Column(JSON, default=list)
    
    confidence_score = Column(Float, default=0.95)
    data_freshness = Column(DateTime, default=datetime.datetime.utcnow)
    evaluated_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="matches")
    opportunity = relationship("Opportunity", back_populates="matches")
