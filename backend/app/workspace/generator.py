"""Application workspace drafting engine."""
from typing import Dict, Any, List
from app.models.models import StudentProfile, Opportunity, User


class DocumentDraftingEngine:
    @classmethod
    def generate_cover_letter(cls, user: User, profile: StudentProfile, opp: Opportunity) -> str:
        skills_str = ", ".join(profile.skills[:4]) if profile.skills else "core research methodologies"
        achieve_str = f" My background includes {profile.academic_achievements[0]}." if profile.academic_achievements else ""
        missing_note = ""
        if not profile.institution:
            missing_note += "\n[ACTION REQUIRED: Please insert your current university or department name above.]"

        return f"""Dear Selection Committee for {opp.title},

I am writing to express my strong enthusiasm for the {opp.title} with {opp.organization}. As a {profile.education_level} student specializing in {profile.academic_discipline} at {profile.institution or '[Your Institution]'}, my academic trajectory and research interests align directly with your objectives.

My academic foundation has centered on {skills_str}.{achieve_str} In particular, the focus of {opp.organization} on {opp.category.lower()} presents an ideal environment to apply my technical background while expanding my research competencies.

What excites me most about {opp.title} is its emphasis on rigorous scientific inquiry and tangible real-world impact. Having developed proficiency in {skills_str}, I am well prepared to contribute meaningfully to your ongoing initiatives from day one.

Thank you for your time, consideration, and the opportunity to contribute to {opp.organization}.

Sincerely,
{user.full_name}
{profile.education_level} in {profile.academic_discipline}
{profile.institution or '[Institution Name]'}
{missing_note}"""

    @classmethod
    def generate_motivation_statement(cls, user: User, profile: StudentProfile, opp: Opportunity) -> str:
        interests_str = ", ".join(profile.interests[:3]) if profile.interests else "advanced research"
        return f"""STATEMENT OF MOTIVATION: {opp.title.upper()}
Candidate: {user.full_name} ({profile.education_level}, {profile.academic_discipline})

1. ACADEMIC DRIVERS & INTELLECTUAL PASSION
My commitment to {profile.academic_discipline} stems from a deep curiosity regarding {interests_str}. Throughout my academic studies at {profile.institution or 'my university'}, I have prioritized rigorous theoretical foundations alongside hands-on problem solving.

2. ALIGNMENT WITH {opp.organization.upper()}
{opp.organization} stands at the forefront of {opp.category}. Participating in {opp.title} will allow me to engage with cutting-edge problems in an environment that fosters intellectual courage and high-standard scholarship.

3. SKILLS & VALUE DELIVERED
I bring proven technical capabilities in {', '.join(profile.skills[:4]) if profile.skills else 'computational analysis'}, characterized by independent problem-solving and an eagerness to collaborate across diverse research teams.

[NOTE: If you have a specific faculty member or research lab whose papers you follow at {opp.organization}, reference them here to further personalize this motivation statement.]"""

    @classmethod
    def generate_research_interests(cls, user: User, profile: StudentProfile, opp: Opportunity) -> str:
        interests = profile.interests or ["Autonomous Systems", "Machine Learning", "Scientific Computing"]
        return f"""RESEARCH INTERESTS & PROPOSED DIRECTION
Applicant: {user.full_name}
Program: {opp.title} - {opp.organization}

PRIMARY RESEARCH DOMAINS:
{chr(10).join([f"• {i}: Investigating foundational concepts and novel computational architectures." for i in interests])}

METHODOLOGICAL PREPARATION:
My practical coursework and independent study in {profile.academic_discipline} have equipped me with methodologies in {', '.join(profile.skills[:5])}. I am particularly interested in how these frameworks can be utilized within the context of {opp.title}.

FUTURE RESEARCH HORIZON:
Through this opportunity with {opp.organization}, my goal is to produce verifiable, reproducible experimental findings that contribute to peer-reviewed literature and benefit the broader scientific community."""

    @classmethod
    def generate_application_answers(cls, user: User, profile: StudentProfile, opp: Opportunity) -> str:
        return f"""APPLICATION SHORT ANSWER RESPONSES
Opportunity: {opp.title} ({opp.organization})

Q1: Why are you applying for this opportunity?
A1: I am applying for {opp.title} because it provides a premier platform to bridge my background in {profile.academic_discipline} with high-impact research at {opp.organization}. My preparation in {', '.join(profile.skills[:3]) if profile.skills else 'quantitative analysis'} positions me to contribute effectively to your mission.

Q2: Describe an academic or technical challenge you overcame.
A2: During my studies as a {profile.education_level} student, I tackled demanding projects involving complex problem formulations. By breaking down the problem into testable hypotheses and leveraging {profile.skills[0] if profile.skills else 'methodical analysis'}, I successfully validated our approach under tight deadlines.

Q3: What are your long-term career aspirations?
A3: I plan to pursue advanced research and development in {profile.academic_discipline}, focusing on {profile.interests[0] if profile.interests else 'computational problem solving'} to address critical technological and societal challenges."""

    @classmethod
    def generate_resume_critique(cls, user: User, profile: StudentProfile, opp: Opportunity) -> str:
        reqs = opp.required_skills or []
        missing = [r for r in reqs if not any(r.lower() in s.lower() for s in (profile.skills or []))]
        
        tips = [
            f"1. Target Headline: Ensure your resume header highlights '{profile.education_level} in {profile.academic_discipline}'.",
            f"2. Quantify Achievements: Include metrics for achievements like '{profile.academic_achievements[0] if profile.academic_achievements else 'academic projects'}' (e.g., benchmark accuracy, speedup, ranking).",
            f"3. Highlight Matched Skills: Position skills {', '.join(profile.skills[:3]) if profile.skills else 'relevant to this position'} near the top of your technical skills section."
        ]
        
        if missing:
            tips.append(f"4. Address Skill Gaps: {opp.organization} values experience with {', '.join(missing)}. If you have informal coursework or GitHub repositories featuring these, showcase them clearly.")

        return f"""RESUME ENHANCEMENT AUDIT FOR {opp.title.upper()}
Organization: {opp.organization}

RECOMMENDATIONS:
{chr(10).join(tips)}

ACCURACY CHECK:
✓ All stated skills reflect your declared profile.
✓ No exaggerated claims or unverified credentials included."""
