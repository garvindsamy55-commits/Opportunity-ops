from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from backend.app.schemas.opportunity import OpportunityOut

class EligibilityCheckItem(BaseModel):
    criterion: str
    requirement: str
    student_value: str
    passed: bool
    is_mandatory: bool
    reason: str

class MatchEvaluationOut(BaseModel):
    id: str
    user_id: str
    opportunity_id: str
    eligibility_status: str # ELIGIBLE, INELIGIBLE, UNCERTAIN, NEEDS_MANUAL_VERIFICATION
    overall_match_score: float
    semantic_relevance_score: float
    eligibility_checks: List[EligibilityCheckItem]
    matched_skills: List[str]
    missing_requirements: List[str]
    reasons_for_recommendation: List[str]
    confidence_score: float
    data_freshness: datetime
    evaluated_at: datetime
    opportunity: Optional[OpportunityOut] = None

    class Config:
        from_attributes = True

class MatchRunRequest(BaseModel):
    opportunity_ids: Optional[List[str]] = None
    force_recalculate: bool = False
