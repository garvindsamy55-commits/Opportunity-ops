"""Domain allowlist validation for browser automation."""
from urllib.parse import urlparse
from app.config import get_settings

settings = get_settings()


def is_domain_allowlisted(url: str) -> tuple[bool, str]:
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        if not hostname:
            return False, "Invalid URL: missing hostname"

        hostname_lower = hostname.lower()

        for allowed in settings.ALLOWED_DOMAINS:
            allowed_lower = allowed.lower()
            if hostname_lower == allowed_lower or hostname_lower.endswith(f".{allowed_lower}"):
                return True, f"Domain '{hostname}' is allowlisted ({allowed})"

        return False, f"Domain '{hostname}' is not in the browser automation allowlist"
    except Exception as e:
        return False, f"URL parse error: {str(e)}"
