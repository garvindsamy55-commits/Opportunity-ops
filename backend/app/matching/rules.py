"""Deterministic eligibility rules and validation logic for opportunities."""
from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime, timezone
import re
from app.models.models import StudentProfile, Opportunity


class EligibilityRuleEngine:
    @staticmethod
    def evaluate_deadline(opp: Opportunity) -> Dict[str, Any]:
        if not opp.deadline:
            return {
                "check": "Deadline Validity",
                "passed": True,
                "status": "Uncertain",
                "is_mandatory": True,
                "explanation": "No fixed deadline specified or rolling admissions.",
                "evidence": (opp.evidence_references or {}).get("deadline_evidence", "Rolling / unstated")
            }

        now = datetime.now(timezone.utc)
        deadline = opp.deadline
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)

        if deadline < now:
            return {
                "check": "Deadline Validity",
                "passed": False,
                "status": "Ineligible",
                "is_mandatory": True,
                "explanation": f"Deadline expired on {deadline.strftime('%Y-%m-%d')}.",
                "evidence": f"Current date {now.strftime('%Y-%m-%d')} is after deadline."
            }

        days_left = (deadline - now).days
        return {
            "check": "Deadline Validity",
            "passed": True,
            "status": "Eligible",
            "is_mandatory": True,
            "explanation": f"Active opportunity with {days_left} days remaining until deadline ({deadline.strftime('%Y-%m-%d')}).",
            "evidence": (opp.evidence_references or {}).get("deadline_evidence", "Verified active deadline")
        }

    @staticmethod
    def evaluate_education_level(profile: StudentProfile, opp: Opportunity) -> Dict[str, Any]:
        req_levels = (opp.eligibility_criteria or {}).get("education_level", [])
        if not req_levels:
            desc = opp.description.lower()
            if "undergraduate only" in desc and "undergraduate" not in profile.education_level.lower():
                return {
                    "check": "Education Level",
                    "passed": False,
                    "status": "Ineligible",
                    "is_mandatory": True,
                    "explanation": f"Requires Undergraduate standing; current level is {profile.education_level}.",
                    "evidence": "Found 'undergraduate only' restriction in opportunity details."
                }
            return {
                "check": "Education Level",
                "passed": True,
                "status": "Eligible",
                "is_mandatory": False,
                "explanation": f"Open to all academic standing levels including {profile.education_level}.",
                "evidence": "No restrictive education levels specified."
            }

        norm_profile_level = profile.education_level.lower()
        matched = any(level.lower() in norm_profile_level or norm_profile_level in level.lower() for level in req_levels)

        if matched:
            return {
                "check": "Education Level",
                "passed": True,
                "status": "Eligible",
                "is_mandatory": True,
                "explanation": f"Student level '{profile.education_level}' satisfies required levels: {', '.join(req_levels)}.",
                "evidence": f"Matched criteria {req_levels}"
            }
        else:
            return {
                "check": "Education Level",
                "passed": False,
                "status": "Ineligible",
                "is_mandatory": True,
                "explanation": f"Opportunity is designated for {', '.join(req_levels)}, but current profile is {profile.education_level}.",
                "evidence": f"Expected {req_levels}, found {profile.education_level}"
            }

    @staticmethod
    def evaluate_discipline(profile: StudentProfile, opp: Opportunity) -> Dict[str, Any]:
        req_disciplines = (opp.eligibility_criteria or {}).get("disciplines", [])
        if not req_disciplines:
            return {
                "check": "Academic Discipline",
                "passed": True,
                "status": "Eligible",
                "is_mandatory": False,
                "explanation": f"Interdisciplinary opportunity welcoming {profile.academic_discipline}.",
                "evidence": "No restricted fields of study specified."
            }

        student_disc = profile.academic_discipline.lower()
        matched = any(
            d.lower() in student_disc or student_disc in d.lower() or
            ("computer" in student_disc and "ai" in d.lower())
            for d in req_disciplines
        )

        if matched:
            return {
                "check": "Academic Discipline",
                "passed": True,
                "status": "Eligible",
                "is_mandatory": True,
                "explanation": f"Field of study '{profile.academic_discipline}' directly aligns with target disciplines: {', '.join(req_disciplines)}.",
                "evidence": f"Found discipline match with {req_disciplines}"
            }
        else:
            return {
                "check": "Academic Discipline",
                "passed": True,
                "status": "Needs manual verification",
                "is_mandatory": False,
                "explanation": f"Opportunity lists specific fields ({', '.join(req_disciplines)}). Requires review for {profile.academic_discipline}.",
                "evidence": "Adjacent academic discipline"
            }

    @staticmethod
    def evaluate_location_eligibility(profile: StudentProfile, opp: Opportunity) -> Dict[str, Any]:
        loc = opp.location.lower()
        if "remote" in loc or "flexible" in loc or "global" in loc:
            return {
                "check": "Location / Citizenship",
                "passed": True,
                "status": "Eligible",
                "is_mandatory": True,
                "explanation": "Opportunity offers remote, global, or fully funded travel participation.",
                "evidence": opp.location
            }

        student_country = (profile.country or "").lower()
        pref_locations = [p.lower() for p in (profile.location_preferences or [])]

        if student_country and student_country in loc:
            return {
                "check": "Location / Citizenship",
                "passed": True,
                "status": "Eligible",
                "is_mandatory": True,
                "explanation": f"Student residence/country ({profile.country}) matches program location ({opp.location}).",
                "evidence": opp.location
            }

        if any(pref in loc for pref in pref_locations):
            return {
                "check": "Location / Citizenship",
                "passed": True,
                "status": "Eligible",
                "is_mandatory": False,
                "explanation": f"Opportunity location ({opp.location}) is included in student preferences.",
                "evidence": opp.location
            }

        return {
            "check": "Location / Citizenship",
            "passed": True,
            "status": "Needs manual verification",
            "is_mandatory": False,
            "explanation": f"Program located in {opp.location}. Confirm visa or international sponsorship eligibility.",
            "evidence": opp.location
        }
