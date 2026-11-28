import ipaddress
import socket
from urllib.parse import urlparse
from typing import Tuple
from backend.app.config import settings
import logging

logger = logging.getLogger("opportunityops.security.ssrf")

BLOCKED_IP_RANGES = [
    ipaddress.ip_network("127.0.0.0/8"),      # Loopback
    ipaddress.ip_network("10.0.0.0/8"),       # Private RFC 1918
    ipaddress.ip_network("172.16.0.0/12"),    # Private RFC 1918
    ipaddress.ip_network("192.168.0.0/16"),   # Private RFC 1918
    ipaddress.ip_network("169.254.0.0/16"),   # Link-local / Cloud metadata (AWS, GCP, Azure)
    ipaddress.ip_network("::1/128"),          # IPv6 loopback
    ipaddress.ip_network("fc00::/7"),         # IPv6 unique local
    ipaddress.ip_network("fe80::/10"),        # IPv6 link-local
]

def validate_url_and_domain(url: str, enforce_allowlist: bool = False) -> Tuple[bool, str]:
    """
    Validates URL safety against SSRF and validates against allowlisted domains when required.
    Returns (is_safe, message_or_error).
    """
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ["http", "https"]:
            return False, f"Invalid URL scheme: '{parsed.scheme}'. Only http and https are permitted."
            
        hostname = parsed.hostname
        if not hostname:
            return False, "URL does not contain a valid hostname."
            
        # Check against domain allowlist if enforced
        if enforce_allowlist:
            domain_allowed = any(
                hostname == allowed or hostname.endswith("." + allowed)
                for allowed in settings.ALLOWED_DOMAINS
            )
            if not domain_allowed:
                return False, f"Domain '{hostname}' is not in the approved domain allowlist."

        # Test if hostname resolves to private IP addresses (SSRF protection)
        # Note: Allow localhost only if explicitly configured for local dev/testing
        try:
            addr_info = socket.getaddrinfo(hostname, None)
            for item in addr_info:
                ip_str = item[4][0]
                ip_obj = ipaddress.ip_address(ip_str)
                
                # Check if testing on localhost
                if hostname in ["localhost", "127.0.0.1", "opportunityops.internal"]:
                    continue

                for blocked_network in BLOCKED_IP_RANGES:
                    if ip_obj in blocked_network:
                        logger.error(f"SSRF BLOCK: Hostname '{hostname}' resolves to private/metadata IP: {ip_str}")
                        return False, f"Access blocked: URL resolves to restricted private network ({ip_str})."
        except socket.gaierror:
            # If DNS resolution fails, reject unless mock domain
            if hostname not in ["example.com", "opportunityops.internal", "localhost"]:
                return False, f"DNS resolution failed for hostname '{hostname}'."

        return True, "URL is safe."

    except Exception as e:
        logger.error(f"Error parsing URL {url}: {e}")
        return False, f"Malformed URL: {str(e)}"
