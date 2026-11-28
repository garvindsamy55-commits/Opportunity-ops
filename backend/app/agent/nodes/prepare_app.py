from typing import Dict, Any, List, Tuple
from backend.app.models.user import StudentProfile
from backend.app.models.opportunity import Opportunity
import logging

logger = logging.getLogger("opportunityops.agent.prepare_app")

def generate_safe_application_document(
    doc_type: str,
    profile: StudentProfile,
    opportunity: Opportunity,
    custom_instructions: str = ""
) -> Tuple[str, str, List[str]]:
    """
    Generates tailored, highly professional application materials WITHOUT fabricating credentials.
    Inserts explicit [NEEDS USER INPUT: ...] tags for unverified or missing claims.
    Returns: (title, content, missing_info_flags)
    """
    missing_flags = []
    
    # Check student facts
    name = profile.full_name or "Applicant"
    discipline = profile.academic_discipline or "Academic Studies"
    institution = profile.institution or "[Your Institution]"
    education_level = profile.education_level or "Undergraduate"
    skills = profile.skills or []
    interests = profile.interests or []
    achievements = profile.achievements or []
    
    if not achievements:
        missing_flags.append("No specific academic awards or honors listed in profile. Add specific honors if available.")
    if not skills:
        missing_flags.append("No specialized technical skills listed in profile.")

    skills_str = ", ".join(skills) if skills else "[Specific Technical Skills - e.g. Python, Statistical Modeling]"
    interests_str = ", ".join(interests) if interests else "[Specific Research Interests]"

    opp_title = opportunity.title
    opp_org = opportunity.organization

    if doc_type == "COVER_LETTER":
        title = f"Cover Letter - {opp_title}"
        content = f"""Dear Selection Committee,

I am writing to express my strong interest in the {opp_title} at {opp_org}. As an ambitious {education_level} student majoring in {discipline} at {institution}, I have developed a rigorous foundation in {skills_str}.

My academic background is driven by a deep fascination with {interests_str}. At {institution}, I have consistently sought opportunities to bridge theoretical principles with hands-on problem solving. 

What draws me specifically to {opp_org} is your renowned work in {opportunity.category.lower()} and your commitment to pushing the frontiers of {discipline}. The project scope outlined in the {opp_title} aligns directly with my goal of contributing to high-impact research.

Key qualifications from my background that I bring to this role include:
• Demonstrated proficiency in {skills_str}.
• Academic engagement in {discipline} with a cumulative GPA of {profile.gpa or '[Please confirm current GPA]'}.
"""
        if achievements:
            content += f"• Notable achievements including: {', '.join(achievements)}.\n"
        else:
            content += "• [Action Required: Detail your specific capstone, lab project, or academic publication here].\n"

        content += f"""
I welcome the opportunity to discuss how my academic background and dedication can contribute to the team at {opp_org}. Thank you for your time and consideration.

Sincerely,
{name}
{institution}
"""

    elif doc_type == "MOTIVATION_STATEMENT":
        title = f"Statement of Motivation - {opp_title}"
        content = f"""STATEMENT OF MOTIVATION
Applicant: {name}
Program: {opp_title} ({opp_org})

1. Academic Trajectory & Purpose
My decision to pursue advanced opportunities in {discipline} stems from a desire to solve complex global challenges. Throughout my academic career at {institution}, I have focused my coursework and practical investigations on {interests_str}. Participating in {opp_title} represents the ideal opportunity to deepen my technical expertise and collaborate with leading researchers.

2. Synergy with {opp_org}
{opp_org} provides an unparalleled research ecosystem. Specifically, I am motivated by the prospect of applying my skills in {skills_str} to active projects. This aligns seamlessly with my long-term academic aspirations to pursue graduate research and contribute scholarly advancements in the field.

3. Preparedness and Commitment
I bring proven determination, collaborative experience, and technical adaptability. While at {institution}, I have maintained a rigorous academic standing. 

[USER VERIFICATION REQUIRED: Please insert 2-3 sentences describing a specific project or paper you authored at {institution}]:
• Project Summary: [Your Project Description]
• Outcome / Finding: [Specific Results]

I am eager to dedicate my full focus and energy to the {opp_title} and make a tangible contribution to your organization.
"""

    elif doc_type == "RESEARCH_STATEMENT":
        title = f"Research Interest Statement - {opp_title}"
        content = f"""RESEARCH INTEREST STATEMENT
Applicant: {name} | Discipline: {discipline}
Target Institution: {opp_org}

Research Themes:
My research interests lie at the intersection of {discipline} and {interests_str}. In particular, I am interested in investigating novel computational and experimental approaches that enhance accuracy, reproducibility, and scalability.

Methodological Foundation:
My toolkit includes {skills_str}. I am comfortable conducting independent literature reviews, formulating hypotheses, and executing structured experimental workflows.

Proposed Direction at {opp_org}:
In the context of the {opp_title}, I propose to focus on:
1. Exploratory data analysis and modeling utilizing {skills[0] if skills else 'advanced analytical techniques'}.
2. Evaluating benchmark datasets against standard metrics.
3. [Action Required: Specify your proposed research questions or laboratory method interest relevant to {opp_org}].

This fellowship/internship will provide critical empirical exposure that will shape my prospective thesis research.
"""

    elif doc_type == "QA_DRAFT":
        title = f"Application Questions Draft - {opp_title}"
        content = f"""DRAFT RESPONSES FOR PORTAL QUESTIONS ({opp_title})

Question 1: Why are you applying to {opp_org}?
Response:
I am applying to {opp_org} because of its global leadership in {opportunity.category.lower()} and innovation in {discipline}. As a student at {institution}, I have cultivated relevant proficiencies in {skills_str}. This program offers the exact collaborative research environment where I can both contribute meaningfully and grow as a researcher.

Question 2: Describe a significant technical challenge you have overcome.
Response:
[DRAFT TEMPLATE - Please personalize with your genuine project]:
During my studies at {institution}, I worked on a project involving {skills[0] if skills else 'data analysis'}. We encountered [describe obstacle, e.g., noisy data, convergence issues, or resource constraints]. I addressed this by [describe your analytical action] which resulted in [describe outcome].

Question 3: How does this program fit into your 5-year academic plan?
Response:
My 5-year goal is to complete my degree in {discipline} and transition into [advanced graduate studies or professional R&D]. Participating in {opp_title} is a cornerstone of this plan, providing empirical rigor and mentorship from top scientists at {opp_org}.
"""

    elif doc_type == "RESUME_SUGGESTION":
        title = f"Resume Tailoring Recommendations - {opp_title}"
        content = f"""RESUME TAILORING ADVICE FOR {opp_title}

Opportunity Requirements:
• Required Skills: {', '.join(opportunity.required_skills) if opportunity.required_skills else 'General research acumen'}
• Academic Category: {opportunity.category}
• Host: {opp_org}

Recommended Bullet Improvements:
1. Elevate Technical Keywords:
   Ensure your skills section highlights {skills_str}. For any course project involving these, add quantifiable metrics (e.g. 'Improved efficiency by 18%' or 'Analyzed dataset of 50k samples').

2. Highlight Research Autonomy:
   Frame your experience using strong action verbs: 'Formulated', 'Engineered', 'Benchmarked', 'Synthesized'.

3. Tailor Coursework Section:
   List 4-5 key courses in {discipline} directly relevant to {opp_org}'s focus area.

Missing Elements to Add:
{chr(10).join(f'- {flag}' for flag in missing_flags) if missing_flags else '- Your profile contains all standard sections required for this category.'}
"""
    else:
        title = f"Application Note - {opp_title}"
        content = f"Application drafting note for {opp_title}."

    return title, content, missing_flags
