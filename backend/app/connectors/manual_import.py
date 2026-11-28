"""Manual URL Import connector with SSRF defense, HTML extraction, and prompt injection isolation."""
from typing import Optional
import httpx
from bs4 import BeautifulSoup
from app.connectors.base import BaseConnector, RawOpportunity, NormalizedOpportunity
from app.core.ssrf import is_safe_external_url
from app.core.prompt_safety import sanitize_untrusted_text


class ManualImportConnector(BaseConnector):
    def __init__(self):
        super().__init__(name="Manual URL Importer", source_category="General Opportunity")

    async def fetch(self) -> list[RawOpportunity]:
        return []

    async def import_from_url(self, url: str, category_hint: Optional[str] = None) -> NormalizedOpportunity:
        is_safe, reason = is_safe_external_url(url, allow_local_sandbox=True)
        if not is_safe:
            raise ValueError(f"URL security policy violation: {reason}")

        headers = {
            "User-Agent": "OpportunityOps-Academic-Agent/1.0 (+https://opportunityops.internal/bot)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        }
        
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True, headers=headers) as client:
            resp = await client.get(url)
            if resp.status_code != 200:
                raise ValueError(f"Failed to fetch URL. HTTP status: {resp.status_code}")
            html_text = resp.text

        soup = BeautifulSoup(html_text, "html.parser")
        for script in soup(["script", "style", "nav", "footer", "header", "noscript"]):
            script.decompose()

        title = ""
        if soup.title and soup.title.string:
            title = soup.title.string.strip()
        h1 = soup.find("h1")
        if h1 and h1.get_text():
            title = h1.get_text().strip()
        if not title:
            title = "Academic Opportunity from " + url

        body_text = soup.get_text(separator="\n", strip=True)
        sanitized_text, injection_detected, flags = sanitize_untrusted_text(body_text[:10000])

        from urllib.parse import urlparse
        domain = urlparse(url).hostname or "External Organization"
        org_name = domain.split(".")[-2].capitalize() if "." in domain else domain

        category = category_hint or "Research Internships"
        lower_text = sanitized_text.lower()
        if "scholarship" in lower_text or "fellowship" in lower_text:
            category = "Scholarships"
        elif "hackathon" in lower_text:
            category = "Hackathons"
        elif "competition" in lower_text:
            category = "Academic Competitions"
        elif "grant" in lower_text:
            category = "Grants"
        elif "conference" in lower_text:
            category = "Conferences"

        raw = RawOpportunity(
            title=title[:200],
            organization=org_name,
            category=category,
            description=sanitized_text[:1500],
            application_url=url,
            source_url=url,
            raw_deadline=sanitized_text,
            raw_eligibility=sanitized_text,
            location="Remote / Flexible"
        )

        normalized = self.normalize(raw)
        if injection_detected:
            normalized.evidence_references["security_warning"] = "Prompt injection attempt detected and defused."
            normalized.verification_status = "Flagged Untrusted"

        return normalized
