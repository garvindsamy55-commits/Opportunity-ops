import datetime
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text, JSON, Float
from sqlalchemy.orm import relationship
from backend.app.database import Base
import uuid

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    profile = relationship("StudentProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="user", cascade="all, delete-orphan")
    matches = relationship("MatchEvaluation", back_populates="user", cascade="all, delete-orphan")
    approvals = relationship("ApprovalRequest", back_populates="user", cascade="all, delete-orphan")
    executions = relationship("AgentExecution", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")

class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    education_level = Column(String(100), nullable=False) # High School, Undergraduate, Master's, PhD, Postdoc
    academic_discipline = Column(String(150), nullable=False) # Computer Science, Physics, Bioengineering, etc.
    institution = Column(String(255), nullable=False)
    country = Column(String(100), nullable=False)
    gpa = Column(Float, nullable=True) # e.g. 3.85 / 4.0
    graduation_year = Column(String(10), nullable=True)
    
    # JSON Arrays
    skills = Column(JSON, default=list) # ["Python", "Machine Learning", "Data Analysis", "PyTorch"]
    interests = Column(JSON, default=list) # ["AI Safety", "Quantum Computing", "Genomics"]
    achievements = Column(JSON, default=list) # ["Dean's List 2024", "1st Place University Hackathon"]
    preferred_opportunity_types = Column(JSON, default=list) # ["Scholarship", "Research Internship", "Fellowship"]
    location_preferences = Column(JSON, default=list) # ["Remote", "United States", "Europe", "Global"]
    application_preferences = Column(JSON, default=dict) # {"max_simultaneous_applications": 5, "auto_draft": true}
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", back_populates="profile")
