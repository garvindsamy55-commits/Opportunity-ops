import pytest
from datetime import datetime, timezone
from app.models.models import StudentProfile, Opportunity
from app.matching.engine import ExplainableMatchingEngine

def create_mock_student(level="Undergraduate", discipline="Computer Science", country="United States"):
    return StudentProfile(
        id="student_1",
        user_id="user_1",
        education_level=level,
        academic_discipline=discipline,
        institution="MIT",
        country=country,
        skills=["Python", "Machine Learning", "Algorithms"],
        interests=["Autonomous Agents", "Artificial Intelligence"],
        preferred_opportunity_types=["Research Internships", "Scholarships"],
        location_preferences=["Remote", "United States", "Global"]
    )

def create_mock_opportunity(
    levels=["Undergraduate", "Master's"],
    disciplines=["Computer Science", "STEM"],
    category="Research Internships"
):
    return Opportunity(
        id="opp_1",
        title="AI Summer Fellowship 2027",
        organization="Global Research Labs",
        category=category,
        description="Cutting-edge machine learning and data research fellowship for computer science students.",
        eligibility_criteria={
            "education_level": levels,
            "disciplines": disciplines,
            "nationalities": ["Any"]
        },
        deadline=datetime(2027, 4, 15, tzinfo=timezone.utc),
        application_url="https://example.com/apply",
        source_url="https://example.com/info",
        location="Remote",
        required_skills=["Python", "Machine Learning"],
        canonical_hash="mock_hash_123",
        evidence_references={"deadline_evidence": "Applications close April 15, 2027"}
    )

def test_eligible_student():
    student = create_mock_student(level="Undergraduate", discipline="Computer Science")
    opp = create_mock_opportunity()
    
    result = ExplainableMatchingEngine.calculate_match(student, opp)
    assert result["eligibility_status"] == "Eligible"
    assert result["overall_score"] > 60.0
    assert "Python" in result["matched_skills"]

def test_ineligible_due_to_degree_level_mismatch():
    student = create_mock_student(level="High School")
    opp = create_mock_opportunity(levels=["PhD", "Postdoc"])
    
    result = ExplainableMatchingEngine.calculate_match(student, opp)
    assert result["eligibility_status"] == "Ineligible"
    assert result["overall_score"] <= 25.0

def test_expired_opportunity_ineligible():
    student = create_mock_student()
    opp = create_mock_opportunity()
    opp.deadline = datetime(2020, 1, 1, tzinfo=timezone.utc)
    
    result = ExplainableMatchingEngine.calculate_match(student, opp)
    assert result["eligibility_status"] == "Ineligible"
    assert result["overall_score"] <= 25.0
