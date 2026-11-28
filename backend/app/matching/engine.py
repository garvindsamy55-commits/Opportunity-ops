"""Explainable AI Matching Engine."""
from typing import Dict, Any, List
from datetime import datetime, timezone
from sqlalchemy import select
from app.database import AsyncSession
from app.models.models import StudentProfile, Opportunity, MatchResult, User, AuditLog
from app.matching.rules import EligibilityRuleEngine


class ExplainableMatchingEngine:
    @classmethod
    def calculate_match(cls, profile: StudentProfile, opp: Opportunity) -> Dict[str, Any]:
        checks = {}
        deadline_check = EligibilityRuleEngine.evaluate_deadline(opp)
        education_check = EligibilityRuleEngine.evaluate_education_level(profile, opp)
        discipline_check = EligibilityRuleEngine.evaluate_discipline(profile, opp)
        location_check = EligibilityRuleEngine.evaluate_location_eligibility(profile, opp)

        checks["deadline"] = deadline_check
        checks["education_level"] = education_check
        checks["discipline"] = discipline_check
        checks["location"] = location_check

        mandatory_failed = False
        reasons_failed = []
        for name, chk in checks.items():
            if chk.get("is_mandatory") and not chk.get("passed"):
                mandatory_failed = True
                reasons_failed.append(chk["explanation"])

        if mandatory_failed:
            overall_eligibility = "Ineligible"
        elif any(chk.get("status") == "Needs manual verification" for chk in checks.values()):
            overall_eligibility = "Needs manual verification"
        elif any(chk.get("status") == "Uncertain" for chk in checks.values()):
            overall_eligibility = "Uncertain"
        else:
            overall_eligibility = "Eligible"

        student_skills = [s.strip().lower() for s in (profile.skills or [])]
        req_skills = opp.required_skills or []
        
        matched_skills = []
        missing_skills = []

        for req in req_skills:
            req_lower = req.strip().lower()
            if any(req_lower in s or s in req_lower for s in student_skills):
                matched_skills.append(req)
            else:
                missing_skills.append(req)

        if req_skills:
            skill_score = (len(matched_skills) / len(req_skills)) * 100.0
        else:
            skill_score = 80.0

        interests = [i.strip().lower() for i in (profile.interests or [])]
        preferred_types = [t.strip().lower() for t in (profile.preferred_opportunity_types or [])]
        
        category_match = opp.category.strip().lower() in preferred_types
        interest_match_count = sum(1 for item in interests if item in opp.description.lower() or item in opp.title.lower())
        
        interest_score = min(100.0, (50.0 if category_match else 20.0) + (interest_match_count * 20.0))

        discipline_weight = 100.0 if discipline_check["passed"] else 30.0
        calculated_score = (skill_score * 0.45) + (interest_score * 0.35) + (discipline_weight * 0.20)
        
        if overall_eligibility == "Ineligible":
            final_score = min(calculated_score * 0.25, 25.0)
        else:
            final_score = round(calculated_score, 1)

        reasons = []
        if overall_eligibility == "Ineligible":
            reasons.extend([f"Ineligible: {r}" for r in reasons_failed])
        else:
            if category_match:
                reasons.append(f"Directly matches your interest in {opp.category}.")
            if matched_skills:
                reasons.append(f"Your background in {', '.join(matched_skills[:3])} satisfies core requirements.")
            if opp.funding_details and "fully funded" in opp.funding_details.lower():
                reasons.append(f"Exceptional funding benefit: {opp.funding_details}.")
            if interest_match_count > 0:
                reasons.append("High contextual overlap with your research domain.")
            if not reasons:
                reasons.append(f"Strong academic opportunity aligned with {profile.academic_discipline}.")

        return {
            "overall_score": final_score,
            "eligibility_status": overall_eligibility,
            "eligibility_checks": checks,
            "matched_skills": matched_skills,
            "missing_requirements": missing_skills,
            "recommendation_reasons": reasons,
            "confidence_score": opp.extraction_confidence,
            "data_freshness_score": 1.0,
        }

    @classmethod
    async def run_matching_for_user(cls, user_id: str, db: AsyncSession) -> List[MatchResult]:
        prof_stmt = select(StudentProfile).where(StudentProfile.user_id == user_id)
        prof_res = await db.execute(prof_stmt)
        profile = prof_res.scalar_one_or_none()
        if not profile:
            return []

        opps_stmt = select(Opportunity).where(Opportunity.is_duplicate == False)
        opps_res = await db.execute(opps_stmt)
        opportunities = opps_res.scalars().all()

        match_records = []
        for opp in opportunities:
            calc = cls.calculate_match(profile, opp)
            
            match_stmt = select(MatchResult).where(
                MatchResult.user_id == user_id,
                MatchResult.opportunity_id == opp.id
            )
            existing_res = await db.execute(match_stmt)
            match_record = existing_res.scalar_one_or_none()

            if not match_record:
                match_record = MatchResult(
                    user_id=user_id,
                    opportunity_id=opp.id
                )
                db.add(match_record)

            match_record.overall_score = calc["overall_score"]
            match_record.eligibility_status = calc["eligibility_status"]
            match_record.eligibility_checks = calc["eligibility_checks"]
            match_record.matched_skills = calc["matched_skills"]
            match_record.missing_requirements = calc["missing_requirements"]
            match_record.recommendation_reasons = calc["recommendation_reasons"]
            match_record.confidence_score = calc["confidence_score"]
            match_record.data_freshness_score = calc["data_freshness_score"]
            match_record.calculated_at = datetime.now(timezone.utc)
            match_records.append(match_record)

        audit = AuditLog(
            user_id=user_id,
            agent_node="MATCHING",
            tool_name="ExplainableMatchingEngine",
            action="Run Matching",
            input_summary=f"Evaluated {len(opportunities)} opportunities for profile {profile.education_level} in {profile.academic_discipline}",
            output_summary=f"Generated {len(match_records)} explainable match results",
            permission_level="READ",
            result="Success"
        )
        db.add(audit)
        await db.commit()

        return match_records
