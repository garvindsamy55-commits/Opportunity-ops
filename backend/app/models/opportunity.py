import datetime
from sqlalchemy import Column, String, Boolean, DateTime, Text, JSON, Float
from sqlalchemy.orm import relationship
from backend.app.database import Base
import uuid

def generate_uuid():
    return str(uuid.uuid4())

class OpportunitySource(Base):
    __tablename__ = "opportunity_sources"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    source_type = Column(String(50), nullable=False) # RSS, API, PORTAL, MANUAL
    base_url = Column(String(1024), nullable=False)
    is_active = Column(Boolean, default=True)
    last_crawled_at = Column(DateTime, nullable=True)
    trust_score = Column(Float, default=1.0) # 0.0 to 1.0 based on verified authority
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Opportunity(Base):
    __tablename__ = "opportunities"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    title = Column(String(512), nullable=False, index=True)
    organization = Column(String(255), nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True) 
    # Categories: Scholarship, Research Internship, Research Fellowship, Academic Competition, Hackathon, Innovation Challenge, Conference, Grant, Training Programme
    description = Column(Text, nullable=False)
    
    # Detailed criteria & structured fields
    eligibility_criteria = Column(JSON, default=dict)
    # e.g.: {"education_levels": ["Undergraduate", "Master's"], "disciplines": ["STEM"], "min_gpa": 3.5, "nationalities": ["Any"], "age_limit": null}
    
    deadline = Column(DateTime, nullable=True, index=True)
    is_rolling_deadline = Column(Boolean, default=False)
    application_url = Column(String(1024), nullable=False)
    source_url = Column(String(1024), nullable=False)
    canonical_url = Column(String(1024), nullable=False, index=True)
    location = Column(String(255), default="Global / Remote")
    
    funding_details = Column(JSON, default=dict)
    # e.g.: {"amount": "$10,000", "currency": "USD", "stipend_monthly": 2500, "travel_grant": true, "tuition_covered": true}
    
    required_skills = Column(JSON, default=list) # ["Python", "Research Writing", "Linear Algebra"]
    publication_date = Column(DateTime, nullable=True)
    
    # Provenance and Validation
    verification_status = Column(String(50), default="UNVERIFIED") # VERIFIED, UNVERIFIED, SUSPICIOUS, EXPIRED
    verification_timestamp = Column(DateTime, nullable=True)
    extraction_confidence = Column(Float, default=0.9)
    evidence = Column(JSON, default=dict) 
    # e.g.: {"deadline_quote": "Applications close November 30, 2026 at 23:59 EST", "source_html_snippet": "...", "eligibility_quote": "..."}
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    matches = relationship("MatchEvaluation", back_populates="opportunity", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="opportunity", cascade="all, delete-orphan")
