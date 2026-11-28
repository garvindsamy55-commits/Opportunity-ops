"""Portal Connector for curated academic opportunities."""
from typing import List, Dict, Any, Optional
from app.connectors.base import BaseConnector, RawOpportunity


class PortalConnector(BaseConnector):
    def __init__(self, name: str = "Curated Portals", source_category: str = "Curated", opportunities_data: Optional[List[Dict[str, Any]]] = None):
        super().__init__(name=name, source_category=source_category)
        self.raw_data = opportunities_data or []

    async def fetch(self) -> List[RawOpportunity]:
        results = []
        for item in self.raw_data:
            results.append(
                RawOpportunity(
                    title=item["title"],
                    organization=item["organization"],
                    category=item.get("category", self.source_category),
                    description=item["description"],
                    raw_eligibility=item.get("raw_eligibility"),
                    raw_deadline=item.get("raw_deadline"),
                    raw_skills=item.get("raw_skills", []),
                    application_url=item["application_url"],
                    source_url=item.get("source_url", item["application_url"]),
                    location=item.get("location", "Remote / Flexible"),
                    funding_details=item.get("funding_details"),
                    publication_date=item.get("publication_date")
                )
            )
        return results
