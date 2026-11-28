from typing import Dict, Any, List, Tuple
from datetime import datetime
from backend.app.models.user import StudentProfile
from backend.app.models.opportunity import Opportunity
from backend.app.schemas.matching import EligibilityCheckItem
import logging

logger = logging.getLogger("opportunityops.agent.eligibility")

def evaluate_opportunity_eligibility(
    profile: StudentProfile,
    opportunity: Opportunity
) -> Tuple[str, List[EligibilityCheckItem], List[str], List[str]]:
    """
    Evaluates mandatory deterministic criteria against student profile.
    Returns: (eligibility_status, checks_list, missing_requirements, critical_failures)
    
    Eligibility states:
    - ELIGIBLE: passed all mandatory requirements
    - INELIGIBLE: failed at least one mandatory requirement
    - UNCERTAIN: vital information is missing from either profile or opportunity
    - NEEDS_MANUAL_VERIFICATION: ambiguous criteria requiring human reviewer check
    """
    checks: List[EligibilityCheckItem] = []
    missing_requirements: List[str] = []
    critical_failures: List[str] = []
    has_uncertainty = False
    
    elig_criteria = opportunity.eligibility_criteria or {}

    # 1. Deadline Validity Check (Mandatory)
    if opportunity.is_rolling_deadline:
        checks.append(EligibilityCheckItem(
            criterion="Deadline Validity",
            requirement="Rolling / Open",
            student_value="Active",
            passed=True,
            is_mandatory=True,
            reason="Opportunity has a rolling deadline and is currently open."
        ))
    elif opportunity.deadline:
        is_active = opportunity.deadline >= datetime.utcnow()
        if not is_active:
            critical_failures.append("Deadline has passed")
        checks.append(EligibilityCheckItem(
            criterion="Deadline Validity",
            requirement=f"Before {opportunity.deadline.strftime('%Y-%m-%d')}",
            student_value="Active" if is_active else "Expired",
            passed=is_active,
            is_mandatory=True,
            reason="Deadline is active in the future." if is_active else f"Application closed on {opportunity.deadline.strftime('%Y-%m-%d')}."
        ))
    else:
        checks.append(EligibilityCheckItem(
            criterion="Deadline Validity",
            requirement="Unspecified",
            student_value="Unknown",
            passed=True,
            is_mandatory=False,
            reason="No explicit deadline specified; assumed active."
        ))

    # 2. Education Level Check (Mandatory)
    required_levels = elig_criteria.get("education_levels", [])
    if required_levels:
        student_level = profile.education_level or ""
        # Check matching level
        matched_level = any(
            req.lower() in student_level.lower() or student_level.lower() in req.lower()
            for req in required_levels
        ) or "any" in [r.lower() for r in required_levels]

        if not student_level:
            has_uncertainty = True
            missing_requirements.append("Student education level not specified")
            checks.append(EligibilityCheckItem(
                criterion="Education Level",
                requirement=", ".join(required_levels),
                student_value="Unspecified",
                passed=False,
                is_mandatory=True,
                reason="Student profile lacks education level data."
            ))
        elif matched_level:
            checks.append(EligibilityCheckItem(
                criterion="Education Level",
                requirement=", ".join(required_levels),
                student_value=student_level,
                passed=True,
                is_mandatory=True,
                reason=f"Student's degree level ({student_level}) satisfies required level(s)."
            ))
        else:
            critical_failures.append(f"Requires {', '.join(required_levels)}, student is {student_level}")
            checks.append(EligibilityCheckItem(
                criterion="Education Level",
                requirement=", ".join(required_levels),
                student_value=student_level,
                passed=False,
                is_mandatory=True,
                reason=f"Student's education level ({student_level}) does not meet {', '.join(required_levels)}."
            ))

    # 3. Academic Discipline / Major (Mandatory)
    required_disciplines = elig_criteria.get("disciplines", [])
    if required_disciplines and "All Disciplines" not in required_disciplines:
        student_discipline = profile.academic_discipline or ""
        if not student_discipline:
            has_uncertainty = True
            missing_requirements.append("Student academic discipline not specified")
            checks.append(EligibilityCheckItem(
                criterion="Academic Discipline",
                requirement=", ".join(required_disciplines),
                student_value="Unspecified",
                passed=False,
                is_mandatory=True,
                reason="Student academic discipline is missing."
            ))
        else:
            # Check overlap or STEM broad match
            is_stem = any(s.lower() in student_discipline.lower() for s in ["computer", "data", "physics", "math", "engineering", "bio", "chem"])
            discipline_match = any(
                req.lower() in student_discipline.lower() or student_discipline.lower() in req.lower()
                for req in required_disciplines
            ) or ("STEM" in required_disciplines and is_stem)

            if discipline_match:
                checks.append(EligibilityCheckItem(
                    criterion="Academic Discipline",
                    requirement=", ".join(required_disciplines),
                    student_value=student_discipline,
                    passed=True,
                    is_mandatory=True,
                    reason=f"Major ({student_discipline}) aligns with target field."
                ))
            else:
                critical_failures.append(f"Discipline mismatch ({student_discipline} vs {', '.join(required_disciplines)})")
                checks.append(EligibilityCheckItem(
                    criterion="Academic Discipline",
                    requirement=", ".join(required_disciplines),
                    student_value=student_discipline,
                    passed=False,
                    is_mandatory=True,
                    reason=f"Student major ({student_discipline}) does not match required fields: {', '.join(required_disciplines)}."
                ))

    # 4. GPA Requirement (Mandatory if specified)
    min_gpa = elig_criteria.get("min_gpa")
    if min_gpa is not None:
        if profile.gpa is None:
            has_uncertainty = True
            missing_requirements.append("Student GPA record not provided")
            checks.append(EligibilityCheckItem(
                criterion="Minimum GPA",
                requirement=f">= {min_gpa}",
                student_value="Not supplied",
                passed=False,
                is_mandatory=True,
                reason="Opportunity mandates minimum GPA, but student profile does not specify GPA."
            ))
        elif profile.gpa >= min_gpa:
            checks.append(EligibilityCheckItem(
                criterion="Minimum GPA",
                requirement=f">= {min_gpa}",
                student_value=str(profile.gpa),
                passed=True,
                is_mandatory=True,
                reason=f"Student GPA of {profile.gpa} exceeds required minimum of {min_gpa}."
            ))
        else:
            critical_failures.append(f"GPA {profile.gpa} is below minimum {min_gpa}")
            checks.append(EligibilityCheckItem(
                criterion="Minimum GPA",
                requirement=f">= {min_gpa}",
                student_value=str(profile.gpa),
                passed=False,
                is_mandatory=True,
                reason=f"Student GPA ({profile.gpa}) is below required minimum threshold ({min_gpa})."
            ))

    # 5. Nationality & Country (Mandatory if restricted)
    nationalities = elig_criteria.get("nationalities", [])
    if nationalities and "Any" not in nationalities:
        student_country = profile.country or ""
        country_match = any(
            nat.lower() in student_country.lower() or student_country.lower() in nat.lower()
            for nat in nationalities
        )
        if country_match:
            checks.append(EligibilityCheckItem(
                criterion="Nationality / Citizenship",
                requirement=", ".join(nationalities),
                student_value=student_country,
                passed=True,
                is_mandatory=True,
                reason=f"Country ({student_country}) meets nationality criteria."
            ))
        else:
            critical_failures.append(f"Country {student_country} not in permitted nationalities: {', '.join(nationalities)}")
            checks.append(EligibilityCheckItem(
                criterion="Nationality / Citizenship",
                requirement=", ".join(nationalities),
                student_value=student_country or "Unknown",
                passed=False,
                is_mandatory=True,
                reason=f"Restricted to citizens/residents of {', '.join(nationalities)}."
            ))

    # Determine state
    if critical_failures:
        state = "INELIGIBLE"
    elif has_uncertainty:
        state = "UNCERTAIN"
    elif elig_criteria.get("notes") and "manual" in elig_criteria.get("notes", "").lower():
        state = "NEEDS_MANUAL_VERIFICATION"
    else:
        state = "ELIGIBLE"

    return state, checks, missing_requirements, critical_failures

def calculate_semantic_match_and_ranking(
    profile: StudentProfile,
    opportunity: Opportunity,
    eligibility_status: str,
    checks: List[EligibilityCheckItem]
) -> Tuple[float, float, List[str], List[str], List[str]]:
    """
    Computes explainable match scores:
    - semantic_relevance_score: 0 - 100 based on skills, interests, opportunity type preferences
    - overall_match_score: 0 - 100 heavily weighted by eligibility (never high if INELIGIBLE)
    Returns: (overall_match_score, semantic_relevance_score, matched_skills, missing_skills, reasons)
    """
    student_skills = set(s.lower().strip() for s in (profile.skills or []))
    opp_skills = opportunity.required_skills or []
    
    matched_skills = []
    missing_skills = []
    for req_skill in opp_skills:
        req_clean = req_skill.lower().strip()
        if any(req_clean in s or s in req_clean for s in student_skills):
            matched_skills.append(req_skill)
        else:
            missing_skills.append(req_skill)

    # Skill match score (0-40 pts)
    if opp_skills:
        skill_score = (len(matched_skills) / len(opp_skills)) * 40.0
    else:
        skill_score = 30.0 # No strict skills specified
        
    # Interest & discipline relevance (0-35 pts)
    relevance_score = 15.0
    student_interests = [i.lower() for i in (profile.interests or [])]
    opp_text = (opportunity.title + " " + opportunity.description + " " + opportunity.category).lower()
    for interest in student_interests:
        if interest in opp_text:
            relevance_score = min(35.0, relevance_score + 10.0)

    # Opportunity type preference (0-15 pts)
    type_score = 5.0
    preferred_types = [t.lower() for t in (profile.preferred_opportunity_types or [])]
    if opportunity.category.lower() in preferred_types:
        type_score = 15.0

    # Location alignment (0-10 pts)
    loc_score = 5.0
    loc_prefs = [l.lower() for l in (profile.location_preferences or [])]
    opp_loc = (opportunity.location or "").lower()
    if "remote" in loc_prefs and ("remote" in opp_loc or "virtual" in opp_loc):
        loc_score = 10.0
    elif any(pref in opp_loc for pref in loc_prefs) or "global" in loc_prefs:
        loc_score = 10.0

    semantic_total = round(skill_score + relevance_score + type_score + loc_score, 1)

    # Overall match score rule:
    # A high relevance score MUST NEVER override a failed mandatory requirement!
    if eligibility_status == "INELIGIBLE":
        overall_score = round(min(25.0, semantic_total * 0.25), 1)
    elif eligibility_status == "UNCERTAIN":
        overall_score = round(semantic_total * 0.70, 1)
    elif eligibility_status == "NEEDS_MANUAL_VERIFICATION":
        overall_score = round(semantic_total * 0.85, 1)
    else: # ELIGIBLE
        overall_score = round(semantic_total, 1)

    reasons = []
    if matched_skills:
        reasons.append(f"Direct skill match on: {', '.join(matched_skills)}.")
    if opportunity.category in (profile.preferred_opportunity_types or []):
        reasons.append(f"Opportunity category matches your preference for {opportunity.category}s.")
    if profile.institution and profile.institution.lower() in opp_text:
        reasons.append(f"Affiliated or established pipeline with {profile.institution}.")
    if opportunity.funding_details and opportunity.funding_details.get("amount"):
        reasons.append(f"Fully funded package: {opportunity.funding_details.get('amount')}.")

    return overall_score, semantic_total, matched_skills, missing_skills, reasons
