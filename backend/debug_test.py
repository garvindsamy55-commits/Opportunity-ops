import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asyncio
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, AsyncSessionWrapper
from app.models.models import User, StudentProfile
from app.core.security import get_password_hash
from app.connectors.registry import ConnectorRegistry
from app.matching.engine import ExplainableMatchingEngine

async def debug_test():
    print("1. Creating engine...", flush=True)
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    sync_session = Session()
    db = AsyncSessionWrapper(sync_session)

    print("2. Creating user...", flush=True)
    user = User(email="test@mit.edu", hashed_password=get_password_hash("pass"), full_name="Test", is_active=True)
    db.add(user)
    await db.flush()
    print(f"User ID: {user.id}", flush=True)

    prof = StudentProfile(user_id=user.id, education_level="Undergraduate", academic_discipline="Computer Science & AI", institution="MIT", country="United States", skills=["Python", "ML"], interests=["AI"], preferred_opportunity_types=["Scholarships"], location_preferences=["Remote"])
    db.add(prof)
    await db.commit()
    await db.refresh(user)
    print("3. User created successfully.", flush=True)

    print("4. Running discovery...", flush=True)
    registry = ConnectorRegistry()
    opps = await registry.run_discovery(db=db, user_id=user.id)
    print(f"Discovered {len(opps)} opportunities.", flush=True)

    print("5. Running matching...", flush=True)
    matches = await ExplainableMatchingEngine.run_matching_for_user(user.id, db)
    print(f"Matches count: {len(matches)}", flush=True)
    print("ALL DONE!", flush=True)

if __name__ == "__main__":
    asyncio.run(debug_test())
