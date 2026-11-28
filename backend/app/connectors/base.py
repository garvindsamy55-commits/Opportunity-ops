"""Base connector architecture, data normalization, deduplication, and evidence extraction."""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timezone
import hashlib
import re
from urllib.parse import urlparse
from pydantic import BaseModel
from app.core.prompt_safety import sanitize_untrusted_text


class RawOpportunity(BaseModel):
    title: str
    organization: str
    category: str
    description: str
    raw_eligibility: Optional[str] = None
    raw_deadline: Optional[str] = None
    raw_skills: Optional[List[str]] = None
    application_url: str
    source_url: str
    location: str = "Remote / Flexible"
    funding_details: Optional[str] = None
    publication_date: Optional[datetime] = None


class NormalizedOpportunity(BaseModel):
    title: str
    organization: str
    category: str
    description: str
    eligibility_criteria: Dict[str, Any]
    required_skills: List[str]
    deadline: Optional[datetime]
    publication_date: Optional[datetime]
    application_url: str
    source_url: str
    location: str
    funding_details: Optional[str]
    verification_status: str
    extraction_confidence: float
    evidence_references: Dict[str, Any]
    canonical_hash: str
    is_expired: bool = False


class BaseConnector(ABC):
    def __init__(self, name: str, source_category: str):
        self.name = name
        self.source_category = source_category

    @abstractmethod
    async def fetch(self) -> List[RawOpportunity]:
        pass

    def compute_canonical_hash(self, title: str, organization: str, application_url: str) -> str:
        norm_title = re.sub(r"[^a-z0-9]", "", title.lower())
        norm_org = re.sub(r"[^a-z0-9]", "", organization.lower())
        try:
            parsed = urlparse(application_url)
            domain = parsed.hostname.lower() if parsed.hostname else ""
            clean_path = parsed.path.rstrip("/")
        except Exception:
            domain = ""
            clean_path = ""
            
        combined = f"{norm_title}|{norm_org}|{domain}{clean_path}"
        return hashlib.sha256(combined.encode("utf-8")).hexdigest()

    @staticmethod
    def canonicalize_url(url: str) -> str:
        parsed = urlparse(url)
        clean_path = parsed.path.rstrip("/")
        query = "&".join(
            p for p in parsed.query.split("&")
            if not p.startswith("utm_") and not p.startswith("ref=")
        )
        return f"{parsed.scheme}://{parsed.netloc}{clean_path}{'?' + query if query else ''}"

    def parse_deadline(self, text: Optional[str]) -> Tuple[Optional[datetime], Optional[str]]:
        if not text:
            return None, None
            
        text = text.strip()
        patterns = [
            (r"(\d{4})-(\d{1,2})-(\d{1,2})", "%Y-%m-%d"),
            (r"(\d{1,2})/(\d{1,2})/(\d{4})", "%m/%d/%Y"),
            (r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s+(\d{4})", "%B %d %Y"),
            (r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.?\s+(\d{1,2}),?\s+(\d{4})", "%b %d %Y"),
        ]
        
        for pat, fmt in patterns:
            match = re.search(pat, text, re.IGNORECASE)
            if match:
                snippet = match.group(0)
                clean_snippet = snippet.replace(",", "").replace(".", "")
                try:
                    dt = datetime.strptime(clean_snippet, fmt)
                    dt = dt.replace(tzinfo=timezone.utc)
                    return dt, f"Found exact deadline match: '{snippet}' in source text"
                except Exception:
                    continue
                    
        return None, None

    def normalize(self, raw: RawOpportunity) -> NormalizedOpportunity:
        clean_desc, desc_injected, _ = sanitize_untrusted_text(raw.description)
        clean_title, _, _ = sanitize_untrusted_text(raw.title)
        clean_org, _, _ = sanitize_untrusted_text(raw.organization)
        
        deadline_dt, deadline_evidence = self.parse_deadline(raw.raw_deadline or raw.description)
        
        now = datetime.now(timezone.utc)
        is_expired = deadline_dt is not None and deadline_dt < now

        evidence = {
            "source_connector": self.name,
            "discovered_at": now.isoformat(),
            "deadline_evidence": deadline_evidence or "No unambiguous deadline text identified",
            "injection_flags": ["Prompt injection neutralized in text"] if desc_injected else [],
        }
        
        eligibility = {}
        if raw.raw_eligibility:
            eligibility["raw_text"] = raw.raw_eligibility
            if re.search(r"\b(undergraduate|bachelor|undergrad)\b", raw.raw_eligibility, re.IGNORECASE):
                eligibility["education_level"] = ["Undergraduate"]
            if re.search(r"\b(master|graduate|ms|phd|postdoc)\b", raw.raw_eligibility, re.IGNORECASE):
                eligibility["education_level"] = eligibility.get("education_level", []) + ["Master's", "PhD"]
            
            disciplines = []
            for d in ["Computer Science", "Engineering", "Mathematics", "Physics", "Biology", "AI / Machine Learning", "Data Science"]:
                if re.search(rf"\b{re.escape(d)}\b", raw.raw_eligibility, re.IGNORECASE):
                    disciplines.append(d)
            if disciplines:
                eligibility["disciplines"] = disciplines

        skills = raw.raw_skills or []
        if not skills and raw.description:
            skill_keywords = ["Python", "C++", "PyTorch", "TensorFlow", "Machine Learning", "Deep Learning", "Algorithms", "Research", "Data Science", "Linear Algebra", "Robotics", "NLP"]
            skills = [s for s in skill_keywords if re.search(rf"\b{re.escape(s)}\b", raw.description, re.IGNORECASE)]

        canonical_hash = self.compute_canonical_hash(clean_title, clean_org, raw.application_url)

        return NormalizedOpportunity(
            title=clean_title,
            organization=clean_org,
            category=raw.category,
            description=clean_desc,
            eligibility_criteria=eligibility,
            required_skills=skills,
            deadline=deadline_dt,
            publication_date=raw.publication_date,
            application_url=raw.application_url,
            source_url=raw.source_url,
            location=raw.location,
            funding_details=raw.funding_details,
            verification_status="Verified" if not desc_injected else "Needs Review",
            extraction_confidence=0.95 if not desc_injected else 0.70,
            evidence_references=evidence,
            canonical_hash=canonical_hash,
            is_expired=is_expired
        )
