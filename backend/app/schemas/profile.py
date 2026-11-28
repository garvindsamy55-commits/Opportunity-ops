"""Pydantic schemas for student profile onboarding and management."""
from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class ProfileBase(BaseModel):
    education_level: str = "Undergraduate"
    academic_discipline: str = "Computer Science"
    institution: str = ""
    country: str = ""
    skills: List[str] = Field(default_factory=list)
    interests: List[str] = Field(default_factory=list)
    academic_achievements: List[str] = Field(default_factory=list)
    preferred_opportunity_types: List[str] = Field(
        default_factory=lambda: [
            "Scholarships",
            "Research Internships",
            "Research Fellowships",
            "Academic Competitions",
            "Hackathons",
            "Student Innovation Challenges",
            "Conferences",
            "Grants",
        ]
    )
    location_preferences: List[str] = Field(default_factory=lambda: ["Remote", "Hybrid", "On-site"])
    application_preferences: Dict[str, Any] = Field(default_factory=dict)


class ProfileCreate(ProfileBase):
    pass


class ProfileUpdate(BaseModel):
    education_level: Optional[str] = None
    academic_discipline: Optional[str] = None
    institution: Optional[str] = None
    country: Optional[str] = None
    skills: Optional[List[str]] = None
    interests: Optional[List[str]] = None
    academic_achievements: Optional[List[str]] = None
    preferred_opportunity_types: Optional[List[str]] = None
    location_preferences: Optional[List[str]] = None
    application_preferences: Optional[Dict[str, Any]] = None


class ProfileResponse(ProfileBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


ProfileOut = ProfileResponse

