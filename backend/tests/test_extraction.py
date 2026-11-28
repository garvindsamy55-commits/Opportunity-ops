import pytest
from datetime import datetime, timezone
from app.connectors.base import BaseConnector

class DummyConnector(BaseConnector):
    async def fetch(self):
        return []

def test_extract_deadline_iso_format():
    conn = DummyConnector("Test", "Scholarships")
    dt, evidence = conn.parse_deadline("The application deadline is 2027-01-31 strictly.")
    assert dt is not None
    assert dt.year == 2027
    assert dt.month == 1
    assert dt.day == 31

def test_extract_deadline_human_format():
    conn = DummyConnector("Test", "Scholarships")
    dt, evidence = conn.parse_deadline("Submissions close on November 30, 2026")
    assert dt is not None
    assert dt.year == 2026
    assert dt.month == 11
    assert dt.day == 30

def test_canonical_url_deduplication():
    conn = DummyConnector("Test", "Scholarships")
    hash1 = conn.compute_canonical_hash(
        title="Rhodes Scholarship 2027",
        organization="Rhodes Trust",
        application_url="https://www.rhodeshouse.ox.ac.uk/apply?utm_source=twitter"
    )
    hash2 = conn.compute_canonical_hash(
        title="rhodes scholarship 2027",
        organization="rhodes trust",
        application_url="https://www.rhodeshouse.ox.ac.uk/apply"
    )
    assert hash1 == hash2
