"""SQLAlchemy database models for OpportunityOps."""
from datetime import datetime, timezone
import uuid
from typing import Optional, List, Dict, Any
from sqlalchemy import (
    String, Boolean, DateTime, Integer, Float, ForeignKey, Text, JSON
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    profile: Mapped[Optional["StudentProfile"]] = relationship("StudentProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    matches: Mapped[List["MatchResult"]] = relationship("MatchResult", back_populates="user", cascade="all, delete-orphan")
    applications: Mapped[List["Application"]] = relationship("Application", back_populates="user", cascade="all, delete-orphan")
    approvals: Mapped[List["ApprovalRequest"]] = relationship("ApprovalRequest", back_populates="user", cascade="all, delete-orphan")
    executions: Mapped[List["AgentExecution"]] = relationship("AgentExecution", back_populates="user", cascade="all, delete-orphan")
    audit_logs: Mapped[List["AuditLog"]] = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    education_level: Mapped[str] = mapped_column(String(100), default="Undergraduate")
    academic_discipline: Mapped[str] = mapped_column(String(150), default="Computer Science")
    institution: Mapped[str] = mapped_column(String(255), default="")
    country: Mapped[str] = mapped_column(String(100), default="")
    
    skills: Mapped[List[str]] = mapped_column(JSON, default=list)
    interests: Mapped[List[str]] = mapped_column(JSON, default=list)
    academic_achievements: Mapped[List[str]] = mapped_column(JSON, default=list)
    preferred_opportunity_types: Mapped[List[str]] = mapped_column(JSON, default=list)
    location_preferences: Mapped[List[str]] = mapped_column(JSON, default=list)
    application_preferences: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user: Mapped["User"] = relationship("User", back_populates="profile")


class Opportunity(Base):
    __tablename__ = "opportunities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    organization: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    
    eligibility_criteria: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    required_skills: Mapped[List[str]] = mapped_column(JSON, default=list)
    
    deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    publication_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    application_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    
    location: Mapped[str] = mapped_column(String(255), default="Remote / Flexible")
    funding_details: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    verification_status: Mapped[str] = mapped_column(String(50), default="Verified")
    extraction_confidence: Mapped[float] = mapped_column(Float, default=0.95)
    evidence_references: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    
    canonical_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    duplicate_of_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    last_verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    matches: Mapped[List["MatchResult"]] = relationship("MatchResult", back_populates="opportunity", cascade="all, delete-orphan")
    applications: Mapped[List["Application"]] = relationship("Application", back_populates="opportunity", cascade="all, delete-orphan")


class MatchResult(Base):
    __tablename__ = "match_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    opportunity_id: Mapped[str] = mapped_column(String(36), ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False, index=True)
    
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    eligibility_status: Mapped[str] = mapped_column(String(50), nullable=False)
    
    eligibility_checks: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    matched_skills: Mapped[List[str]] = mapped_column(JSON, default=list)
    missing_requirements: Mapped[List[str]] = mapped_column(JSON, default=list)
    recommendation_reasons: Mapped[List[str]] = mapped_column(JSON, default=list)
    
    confidence_score: Mapped[float] = mapped_column(Float, default=0.9)
    data_freshness_score: Mapped[float] = mapped_column(Float, default=1.0)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    user: Mapped["User"] = relationship("User", back_populates="matches")
    opportunity: Mapped["Opportunity"] = relationship("Opportunity", back_populates="matches")


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    opportunity_id: Mapped[str] = mapped_column(String(36), ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False, index=True)
    
    status: Mapped[str] = mapped_column(String(50), default="Discovered", index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    submission_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    application_url: Mapped[str] = mapped_column(String(1024), default="")
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    documents: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list)
    status_history: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user: Mapped["User"] = relationship("User", back_populates="applications")
    opportunity: Mapped["Opportunity"] = relationship("Opportunity", back_populates="applications")
    drafts: Mapped[List["ApplicationDraft"]] = relationship("ApplicationDraft", back_populates="application", cascade="all, delete-orphan")
    approvals: Mapped[List["ApprovalRequest"]] = relationship("ApprovalRequest", back_populates="application", cascade="all, delete-orphan")


class ApplicationDraft(Base):
    __tablename__ = "application_drafts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    application_id: Mapped[str] = mapped_column(String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    document_type: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1)
    review_status: Mapped[str] = mapped_column(String(50), default="Draft")
    user_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    application: Mapped["Application"] = relationship("Application", back_populates="drafts")


class ApprovalRequest(Base):
    __tablename__ = "approval_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    application_id: Mapped[str] = mapped_column(String(36), ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True)
    execution_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    
    action_name: Mapped[str] = mapped_column(String(150), nullable=False)
    target_domain: Mapped[str] = mapped_column(String(255), nullable=False)
    form_fields: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    uploaded_documents: Mapped[List[str]] = mapped_column(JSON, default=list)
    potential_risks: Mapped[List[str]] = mapped_column(JSON, default=list)
    
    status: Mapped[str] = mapped_column(String(50), default="Pending")
    approval_token: Mapped[Optional[str]] = mapped_column(String(128), unique=True, nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="approvals")
    application: Mapped["Application"] = relationship("Application", back_populates="approvals")


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    status: Mapped[str] = mapped_column(String(50), default="Running")
    current_stage: Mapped[str] = mapped_column(String(100), default="TRIGGER")
    current_task: Mapped[str] = mapped_column(String(255), default="Initializing autonomous loop")
    
    total_discoveries: Mapped[int] = mapped_column(Integer, default=0)
    total_matches: Mapped[int] = mapped_column(Integer, default=0)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    token_usage: Mapped[int] = mapped_column(Integer, default=0)
    
    is_paused: Mapped[bool] = mapped_column(Boolean, default=False)
    kill_switch_triggered: Mapped[bool] = mapped_column(Boolean, default=False)
    error_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="executions")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    execution_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True, index=True)
    
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)
    agent_node: Mapped[str] = mapped_column(String(100), nullable=False)
    tool_name: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(255), nullable=False)
    
    input_summary: Mapped[str] = mapped_column(Text, default="")
    output_summary: Mapped[str] = mapped_column(Text, default="")
    permission_level: Mapped[str] = mapped_column(String(50), default="READ")
    approval_ref: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    
    result: Mapped[str] = mapped_column(String(50), default="Success")
    error_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped[Optional["User"]] = relationship("User", back_populates="audit_logs")
