from datetime import datetime
import re
from typing import Optional, Tuple
import logging

logger = logging.getLogger("opportunityops.utils.date_normalizer")

# Regex date patterns
MONTH_NAMES = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
    "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12
}

def normalize_deadline(raw_date_str: Optional[str]) -> Tuple[Optional[datetime], bool]:
    """
    Parses messy date strings into normalized UTC datetime and identifies rolling deadlines.
    Returns: (parsed_datetime, is_rolling)
    """
    if not raw_date_str:
        return None, False
        
    cleaned = raw_date_str.strip().lower()
    
    # Check for rolling / ongoing deadlines
    if any(term in cleaned for term in ["rolling", "open until filled", "ongoing", "continuous", "anytime"]):
        return None, True
        
    # Standard ISO formats: 2026-11-30, 2026-11-30T23:59:59
    try:
        if "t" in cleaned:
            dt = datetime.fromisoformat(cleaned.split("+")[0].split("z")[0])
            return dt, False
        if re.match(r"^\d{4}-\d{2}-\d{2}$", cleaned):
            dt = datetime.strptime(cleaned, "%Y-%m-%d")
            return dt, False
    except Exception:
        pass

    # Pattern: Month Day, Year (e.g. November 30, 2026 or Nov 30, 2026)
    match_mdy = re.search(r"([a-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", cleaned)
    if match_mdy:
        month_str, day_str, year_str = match_mdy.groups()
        month = MONTH_NAMES.get(month_str.lower())
        if month:
            try:
                dt = datetime(int(year_str), month, int(day_str), 23, 59, 59)
                return dt, False
            except ValueError:
                pass

    # Pattern: Day Month Year (e.g. 15 December 2026)
    match_dmy = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]+)\.?,?\s+(\d{4})", cleaned)
    if match_dmy:
        day_str, month_str, year_str = match_dmy.groups()
        month = MONTH_NAMES.get(month_str.lower())
        if month:
            try:
                dt = datetime(int(year_str), month, int(day_str), 23, 59, 59)
                return dt, False
            except ValueError:
                pass

    # Pattern: MM/DD/YYYY or DD/MM/YYYY
    match_slash = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", cleaned)
    if match_slash:
        m_or_d, d_or_m, y = match_slash.groups()
        try:
            # Assume YYYY at end, try MM/DD/YYYY
            dt = datetime(int(y), int(m_or_d), int(d_or_m), 23, 59, 59)
            return dt, False
        except ValueError:
            try:
                dt = datetime(int(y), int(d_or_m), int(m_or_d), 23, 59, 59)
                return dt, False
            except ValueError:
                pass

    logger.warning(f"Unable to parse ambiguous deadline: '{raw_date_str}'")
    return None, False

def is_deadline_expired(deadline: Optional[datetime], is_rolling: bool = False) -> bool:
    """Checks whether the deadline has elapsed."""
    if is_rolling or deadline is None:
        return False
    return deadline < datetime.utcnow()
