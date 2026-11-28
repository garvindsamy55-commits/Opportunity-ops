"""SSRF protection and URL validation utilities."""
import ipaddress
import socket
from urllib.parse import urlparse
from app.config import get_settings

settings = get_settings()

BLOCKED_IP_RANGES = [
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("198.18.0.0/15"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("240.0.0.0/4"),
]


def is_safe_external_url(url: str, allow_local_sandbox: bool = True) -> tuple[bool, str]:
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False, f"Unsupported URL scheme: {parsed.scheme}. Only HTTP/HTTPS are allowed."
        
        hostname = parsed.hostname
        if not hostname:
            return False, "URL contains no hostname."
        
        if allow_local_sandbox and (hostname in ("localhost", "127.0.0.1", "opportunityops.internal")):
            return True, "Allowed local sandbox"

        try:
            addr_info = socket.getaddrinfo(hostname, None)
            for item in addr_info:
                ip_str = item[4][0]
                ip = ipaddress.ip_address(ip_str)
                for blocked in BLOCKED_IP_RANGES:
                    if ip in blocked:
                        return False, f"Target IP {ip} is in restricted network range {blocked}."
        except socket.gaierror:
            return False, f"Could not resolve hostname {hostname}."
            
        return True, "Safe URL"
    except Exception as e:
        return False, f"URL validation error: {str(e)}"
