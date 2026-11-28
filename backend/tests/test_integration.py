"""Integration tests for discovery, matching, preparation, approvals, and kill switch."""
import pytest
from datetime import datetime, timezone, timedelta
from sqlalchemy import select
from app.models.models import Opportunity, StudentProfile, Application, ApprovalRequest, AuditLog
from app.connectors.registry import ConnectorRegistry
from app.matching.engine import ExplainableMatchingEngine
from app.workspace.generator import DocumentDraftingEngine
from app.agent.runner import AgentRunner
from app.config import get_settings


@pytest.mark.asyncio
async def test_discovery_and_matching_integration(test_db, test_user):
    # 1. Run discovery
    registry = ConnectorRegistry()
    opps = await registry.run_discovery(db=test_db, user_id=test_user.id)
    assert len(opps) > 0

    # 2. Run explainable matching
    matches = await ExplainableMatchingEngine.run_matching_for_user(test_user.id, test_db)
    assert len(matches) > 0

    # Verify at least one eligible match with strong score
    eligible = [m for m in matches if m.eligibility_status == "Eligible"]
    assert len(eligible) > 0
    best_score = max(m.overall_score for m in eligible)
    assert best_score >= 35.0


@pytest.mark.asyncio
async def test_application_preparation_and_drafting(test_db, test_user):
    prof_res = await test_db.execute(select(StudentProfile).where(StudentProfile.user_id == test_user.id))
    profile = prof_res.scalar_one()

    opp = Opportunity(
        title="OpenAI Residency 2027",
        organization="OpenAI",
        category="Research Fellowships",
        description="Conduct cutting-edge research in safe AI systems.",
        required_skills=["Python", "Deep Learning"],
        application_url="https://openai.com/careers/residency",
        source_url="https://openai.com",
        location="San Francisco, CA",
        canonical_hash="openai_test_hash"
    )
    test_db.add(opp)
    await test_db.commit()

    # Generate document drafts
    cover_letter = DocumentDraftingEngine.generate_cover_letter(test_user, profile, opp)
    assert test_user.full_name in cover_letter
    assert "OpenAI" in cover_letter
    assert "Alex Researcher" in cover_letter

    motivation = DocumentDraftingEngine.generate_motivation_statement(test_user, profile, opp)
    assert "STATEMENT OF MOTIVATION" in motivation

    qa_answers = DocumentDraftingEngine.generate_application_answers(test_user, profile, opp)
    assert "Q1: Why are you applying" in qa_answers


@pytest.mark.asyncio
async def test_emergency_kill_switch_integration(test_db, test_user):
    settings = get_settings()
    settings.KILL_SWITCH_ACTIVE = False

    # Trigger emergency kill switch
    await AgentRunner.trigger_emergency_kill_switch(user_id=test_user.id, db=test_db)
    assert settings.KILL_SWITCH_ACTIVE is True

    # Verify audit trail contains kill switch action
    audit_res = await test_db.execute(
        select(AuditLog).where(AuditLog.action == "Activate Emergency Kill Switch")
    )
    log = audit_res.scalar_one_or_none()
    assert log is not None
    assert log.result == "Success"

    # Reset kill switch for other tests
    settings.KILL_SWITCH_ACTIVE = False
