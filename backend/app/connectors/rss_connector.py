import feedparser
from typing import List, Dict, Any, Optional
from datetime import datetime
from backend.app.connectors.base import BaseConnector
from backend.app.utils.text_extractor import extract_structured_html
import logging

logger = logging.getLogger("opportunityops.connectors.rss")

class RSSConnector(BaseConnector):
    """
    Connects to academic RSS/Atom feeds for continuous discovery.
    """
    def __init__(self, name: str, feed_url: str, default_category: str = "Scholarship"):
        super().__init__(name=name, source_type="RSS", base_url=feed_url)
        self.default_category = default_category

    async def fetch(self, target_url: Optional[str] = None) -> Any:
        url = target_url or self.base_url
        feed = feedparser.parse(url)
        return feed

    def parse(self, feed: Any) -> List[Dict[str, Any]]:
        items = []
        for entry in getattr(feed, "entries", []):
            title = entry.get("title", "Untitled Opportunity")
            summary = entry.get("summary", entry.get("description", ""))
            link = entry.get("link", self.base_url)
            
            # Clean HTML summary
            clean = extract_structured_html(summary)
            desc = clean["description"] or summary
            
            published_parsed = entry.get("published_parsed")
            pub_date = datetime(*published_parsed[:6]) if published_parsed else datetime.utcnow()

            record = {
                "title": title,
                "organization": self.name,
                "category": self.default_category,
                "description": desc,
                "deadline_raw": "Rolling basis",
                "application_url": link,
                "source_url": link,
                "location": "Global",
                "eligibility": {
                    "education_levels": ["Undergraduate", "Master's", "PhD"],
                    "disciplines": ["All Disciplines"],
                    "nationalities": ["Any"]
                },
                "funding": {
                    "details": "See official announcement page"
                },
                "publication_date": pub_date,
                "evidence": {
                    "rss_source": self.base_url,
                    "guid": entry.get("id", link)
                },
                "confidence": 0.90,
                "is_verified": True
            }
            items.append(record)
        return items
