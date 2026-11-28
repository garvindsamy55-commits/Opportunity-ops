"""Pytest fixtures and configuration for OpportunityOps."""
import sys
from pathlib import Path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import pytest
import asyncio
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, AsyncSessionWrapper
from app.models.models import User, StudentProfile, Opportunity, MatchResult, Application, ApprovalRequest, AuditLog
from app.core.security import get_password_hash, create_access_token

@pytest.fixture
async def test_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    
    sync_session = Session()
    wrapper = AsyncSessionWrapper(sync_session)
    try:
        yield wrapper
    finally:
        await wrapper.close()
        Base.metadata.drop_all(engine)
        engine.dispose()

@pytest.fixture
async def test_user(test_db):
    user = User(
        email="test_student@mit.edu",
        hashed_password=get_password_hash("securepass123"),
        full_name="Alex Researcher",
        is_active=True
    )
    test_db.add(user)
    await test_db.flush()

    profile = StudentProfile(
        user_id=user.id,
        education_level="Undergraduate",
        academic_discipline="Computer Science & AI",
        institution="MIT",
        country="United States",
        skills=["Python", "Machine Learning", "PyTorch", "Algorithms"],
        interests=["Autonomous Agents", "Artificial Intelligence"],
        academic_achievements=["Dean's Honor List"],
        preferred_opportunity_types=["Scholarships", "Research Internships", "Research Fellowships"],
        location_preferences=["Remote", "United States"]
    )
    test_db.add(profile)
    await test_db.commit()
    await test_db.refresh(user)
    return user
