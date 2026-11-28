"""Connector Registry: orchestrates all connectors, deduplication, and persistence."""
from typing import List, Dict, Any, Optional
from sqlalchemy import select
from app.database import AsyncSession
from app.models.models import Opportunity, AuditLog
from app.connectors.base import NormalizedOpportunity
from app.connectors.portal_connector import PortalConnector
from app.seeds.seed_data import CURATED_OPPORTUNITIES


class ConnectorRegistry:
    def __init__(self):
        self.connectors = []
        self.connectors.append(
            PortalConnector(
                name="Curated Official Portals",
                source_category="Curated All Categories",
                opportunities_data=CURATED_OPPORTUNITIES
            )
        )

    @classmethod
    async def seed_initial_opportunities(cls, db: AsyncSession) -> List[Opportunity]:
        registry = cls()
        return await registry.run_discovery(db=db)

    async def run_discovery(
        self,
        db: AsyncSession,
        user_id: Optional[str] = None,
        categories: Optional[List[str]] = None
    ) -> List[Opportunity]:
        discovered_records: List[Opportunity] = []
        all_normalized: List[NormalizedOpportunity] = []

        for connector in self.connectors:
            try:
                raw_list = await connector.fetch()
                for raw in raw_list:
                    if categories and raw.category not in categories:
                        continue
                    norm = connector.normalize(raw)
                    all_normalized.append(norm)
            except Exception as e:
                audit = AuditLog(
                    user_id=user_id,
                    agent_node="DISCOVERY",
                    tool_name=connector.name,
                    action="Connector Fetch",
                    input_summary=f"Fetching from {connector.name}",
                    output_summary="Failed to fetch connector",
                    permission_level="READ",
                    result="Failure",
                    error_details=str(e)
                )
                db.add(audit)

        new_count = 0
        duplicate_count = 0

        for norm in all_normalized:
            stmt = select(Opportunity).where(Opportunity.canonical_hash == norm.canonical_hash)
            res = await db.execute(stmt)
            existing = res.scalar_one_or_none()

            if existing:
                duplicate_count += 1
                continue

            opp = Opportunity(
                title=norm.title,
                organization=norm.organization,
                category=norm.category,
                description=norm.description,
                eligibility_criteria=norm.eligibility_criteria,
                required_skills=norm.required_skills,
                deadline=norm.deadline,
                publication_date=norm.publication_date,
                application_url=norm.application_url,
                source_url=norm.source_url,
                location=norm.location,
                funding_details=norm.funding_details,
                verification_status=norm.verification_status,
                extraction_confidence=norm.extraction_confidence,
                evidence_references=norm.evidence_references,
                canonical_hash=norm.canonical_hash,
                is_duplicate=False,
            )
            db.add(opp)
            discovered_records.append(opp)
            new_count += 1

        audit = AuditLog(
            user_id=user_id,
            agent_node="DISCOVERY",
            tool_name="ConnectorRegistry",
            action="Run Discovery",
            input_summary=f"Discovered {len(all_normalized)} raw opportunities",
            output_summary=f"Saved {new_count} new opportunities, detected {duplicate_count} duplicates",
            permission_level="READ",
            result="Success"
        )
        db.add(audit)
        await db.commit()

        return discovered_records
