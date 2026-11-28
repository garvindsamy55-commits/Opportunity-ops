from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

class StudentProfileBase(BaseModel):
    full_name: str
    education_level: str
    academic_discipline: str
    institution: str
    country: str
    gpa: Optional[float] = None
    graduation_year: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    interests: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    preferred_opportunity_types: List[str] = Field(default_factory=list)
    location_preferences: List[str] = Field(default_factory=list)
    application_preferences: Dict[str, Any] = Field(default_factory=dict)

class StudentProfileCreate(StudentProfileBase):
    pass

class StudentProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    education_level: Optional[str] = None
    academic_discipline: Optional[str] = None
    institution: Optional[str] = None
    country: Optional[str] = None
    gpa: Optional[float] = None
    graduation_year: Optional[str] = None
    skills: Optional[List[str]] = None
    interests: Optional[List[str]] = None
    achievements: Optional[List[str]] = None
    preferred_opportunity_types: Optional[List[str]] = None
    location_preferences: Optional[List[str]] = None
    application_preferences: Optional[Dict[str, Any]] = None

class StudentProfileOut(StudentProfileBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
