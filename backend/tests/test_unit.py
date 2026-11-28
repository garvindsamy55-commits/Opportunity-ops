"""Unit tests for extraction, deadline parsing, eligibility evaluation, and canonical hashing."""
import pytest
from datetime import datetime, timezone, timedelta
from app.connectors.base import BaseConnector, RawOpportunity
from app.matching.rules import EligibilityRuleEngine
from app.matching.engine import ExplainableMatchingEngine
from app.models.models import StudentProfile, Opportunity
from app.core.permissions import CentralAuthorizer, PermissionLevel
from fastapi import HTTPException


class DummyConnector(BaseConnector):
    async def fetch(self):
        return []


def test_deadline_parsing():
    conn = DummyConnector("TestConnector", "Scholarships")
    
    # Test valid date format YYYY-MM-DD
    dt, evidence = conn.parse_deadline("Application closes on 2027-10-15 strictly.")
    assert dt is not None
    assert dt.year == 2027
    assert dt.month == 10
    assert dt.day == 15
    assert "Found exact deadline match" in evidence

    # Test month name format
    dt2, evidence2 = conn.parse_deadline("Deadline is October 25, 2027.")
    assert dt2 is not None
    assert dt2.month == 10
    assert dt2.day == 25

    # Test no deadline / garbage string
    dt_none, ev_none = conn.parse_deadline("No fixed closing period.")
    assert dt_none is None
    assert ev_none is None


def test_canonical_hash_deduplication():
    conn = DummyConnector("TestConnector", "Scholarships")
    
    hash1 = conn.compute_canonical_hash(
        title="Rhodes Scholarship 2027",
        organization="Rhodes Trust",
        application_url="https://www.rhodeshouse.ox.ac.uk/apply"
    )
    
    # Same opportunity with different casing and whitespace
    hash2 = conn.compute_canonical_hash(
        title="  rhodes scholarship 2027  ",
        organization="RHODES TRUST",
        application_url="https://www.rhodeshouse.ox.ac.uk/apply/"
    )
    
    assert hash1 == hash2


def test_deterministic_eligibility_education():
    profile = StudentProfile(
        education_level="Undergraduate",
        academic_discipline="Computer Science",
        country="United States",
        skills=["Python"],
        interests=["AI"]
    )

    # Opportunity requiring Master's / PhD
    opp = Opportunity(
        title="Postgraduate Fellowship",
        organization="Research Foundation",
        category="Research Fellowships",
        description="Must be enrolled in Master's or PhD program.",
        eligibility_criteria={"education_level": ["Master's", "PhD"]},
        application_url="https://example.com",
        source_url="https://example.com",
        canonical_hash="testhash1"
    )

    check = EligibilityRuleEngine.evaluate_education_level(profile, opp)
    assert check["passed"] is False
    assert check["status"] == "Ineligible"
    assert check["is_mandatory"] is True


def test_deterministic_eligibility_expired_deadline():
    past_date = datetime.now(timezone.utc) - timedelta(days=10)
    opp = Opportunity(
        title="Past Hackathon",
        organization="Tech Org",
        category="Hackathons",
        description="Join our weekend challenge.",
        deadline=past_date,
        application_url="https://example.com",
        source_url="https://example.com",
        canonical_hash="testhash2"
    )

    check = EligibilityRuleEngine.evaluate_deadline(opp)
    assert check["passed"] is False
    assert check["status"] == "Ineligible"
    assert "Deadline expired" in check["explanation"]


def test_explainable_match_score_calculation():
    profile = StudentProfile(
        education_level="Undergraduate",
        academic_discipline="Computer Science",
        country="United States",
        skills=["Python", "Machine Learning", "Algorithms"],
        interests=["Autonomous Agents"],
        preferred_opportunity_types=["Research Internships"]
    )

    future_date = datetime.now(timezone.utc) + timedelta(days=60)
    opp = Opportunity(
        title="ML Research Summer Internship",
        organization="AI Institute",
        category="Research Internships",
        description="Join our team researching autonomous agents and machine learning.",
        required_skills=["Python", "Machine Learning", "PyTorch"],
        deadline=future_date,
        location="Remote",
        funding_details="Fully Funded: $10,000 stipend",
        application_url="https://example.com",
        source_url="https://example.com",
        canonical_hash="testhash3"
    )

    res = ExplainableMatchingEngine.calculate_match(profile, opp)
    assert res["eligibility_status"] == "Eligible"
    assert res["overall_score"] > 70.0
    assert "Python" in res["matched_skills"]
    assert "Machine Learning" in res["matched_skills"]
    assert len(res["recommendation_reasons"]) > 0


def test_central_authorizer_permissions():
    # READ should pass with READ
    assert CentralAuthorizer.check_permission(PermissionLevel.READ, PermissionLevel.READ, "ReadData") is True
    
    # PREPARE should fail with READ
    with pytest.raises(HTTPException):
        CentralAuthorizer.check_permission(PermissionLevel.PREPARE, PermissionLevel.READ, "DraftLetter")
        
    # EXECUTE without approval_id should fail
    with pytest.raises(HTTPException):
        CentralAuthorizer.check_permission(PermissionLevel.EXECUTE, PermissionLevel.EXECUTE, "SubmitForm", approval_id=None)
        
    # EXECUTE with approval_id should pass
    assert CentralAuthorizer.check_permission(PermissionLevel.EXECUTE, PermissionLevel.EXECUTE, "SubmitForm", approval_id="appr_token_123") is True
