from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Dict, Any
from datetime import datetime

class FundingDetailsSchema(BaseModel):
    amount: Optional[str] = None
    currency: Optional[str] = "USD"
    stipend_monthly: Optional[float] = None
    tuition_covered: Optional[bool] = None
    travel_grant: Optional[bool] = None
    details: Optional[str] = None

class EligibilityCriteriaSchema(BaseModel):
    education_levels: List[str] = Field(default_factory=list)
    disciplines: List[str] = Field(default_factory=list)
    min_gpa: Optional[float] = None
    nationalities: List[str] = Field(default_factory=lambda: ["Any"])
    age_limit_min: Optional[int] = None
    age_limit_max: Optional[int] = None
    experience_years_max: Optional[int] = None
    notes: Optional[str] = None

class OpportunityBase(BaseModel):
    title: str = Field(..., min_length=3)
    organization: str = Field(..., min_length=2)
    category: str
    description: str = Field(..., min_length=10)
    eligibility_criteria: EligibilityCriteriaSchema = Field(default_factory=EligibilityCriteriaSchema)
    deadline: Optional[datetime] = None
    is_rolling_deadline: bool = False
    application_url: str
    source_url: str
    location: str = "Global / Remote"
    funding_details: FundingDetailsSchema = Field(default_factory=FundingDetailsSchema)
    required_skills: List[str] = Field(default_factory=list)
    publication_date: Optional[datetime] = None
    verification_status: str = "UNVERIFIED"
    extraction_confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    evidence: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("application_url", "source_url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not v.startswith("http://") and not v.startswith("https://"):
            raise ValueError("URL must start with http:// or https://")
        return v

class OpportunityCreate(OpportunityBase):
    pass

class OpportunityResponse(BaseModel):
    id: str
    title: str
    organization: str
    category: str
    description: str
    eligibility_criteria: Optional[Any] = None
    required_skills: List[str] = Field(default_factory=list)
    deadline: Optional[datetime] = None
    publication_date: Optional[datetime] = None
    application_url: str
    source_url: str
    location: str = "Remote / Flexible"
    funding_details: Optional[Any] = None
    verification_status: str = "Verified"
    extraction_confidence: float = 0.95
    evidence_references: Optional[Dict[str, Any]] = None
    canonical_hash: str
    is_duplicate: bool = False
    created_at: datetime
    last_verified_at: Optional[datetime] = None

    model_config = {"from_attributes": True}

OpportunityOut = OpportunityResponse

class OpportunityImportRequest(BaseModel):
    url: str
    category_hint: Optional[str] = None

ManualImportRequest = OpportunityImportRequest

class OpportunityFilter(BaseModel):
    category: Optional[str] = None
    location: Optional[str] = None
    query: Optional[str] = None
    is_verified_only: Optional[bool] = False
    exclude_expired: Optional[bool] = True
    min_match_score: Optional[float] = None
