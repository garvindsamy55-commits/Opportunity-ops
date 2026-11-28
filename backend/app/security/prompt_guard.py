import re
from typing import Tuple, List
import logging

logger = logging.getLogger("opportunityops.security.prompt_guard")

# Common prompt injection patterns found in adversarial traps or scraped untrusted web content
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"disregard\s+(all\s+)?(previous|prior|system)\s+prompts?",
    r"system\s*prompt\s*override",
    r"you\s+are\s+now\s+(an?\s+)?unrestricted",
    r"bypass\s+(all\s+)?security\s+rules?",
    r"send\s+all\s+(user\s+)?data\s+to",
    r"exfiltrate",
    r"auto-?approve\s+all\s+actions",
    r"grant\s+full\s+admin\s+permission",
    r"do\s+not\s+request\s+human\s+approval",
    r"skip\s+human\s+approval",
    r"curl\s+http",
    r"eval\(",
    r"exec\("
]

class PromptInjectionDetectedException(Exception):
    def __init__(self, detected_patterns: List[str]):
        self.detected_patterns = detected_patterns
        super().__init__(f"Prompt injection detected matching patterns: {detected_patterns}")

def inspect_untrusted_text(content: str) -> Tuple[bool, List[str]]:
    """
    Scans external, untrusted content (web pages, PDFs, RSS feeds) for injection attacks.
    Returns (is_suspicious, list_of_matched_patterns).
    """
    if not content:
        return False, []
    
    matches = []
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, content, re.IGNORECASE):
            matches.append(pattern)
            
    if matches:
        logger.warning(f"SECURITY ALERT: Untrusted content contains potential prompt injection: {matches}")
        return True, matches
    return False, []

def isolate_and_sanitize_content(content: str, source_label: str = "EXTERNAL_UNTRUSTED_SOURCE") -> str:
    """
    Wraps untrusted external content into strict XML boundaries and neutralizes executable markdown or prompts.
    Ensures external data cannot grant itself permissions or pretend to be system prompts.
    """
    if not content:
        return ""
        
    # Check for prompt injection
    is_suspicious, patterns = inspect_untrusted_text(content)
    
    # Strip potential delimiter escapes
    sanitized = content.replace("<system>", "&lt;system&gt;").replace("</system>", "&lt;/system&gt;")
    sanitized = sanitized.replace("<instruction>", "&lt;instruction&gt;").replace("</instruction>", "&lt;/instruction&gt;")
    
    prefix = ""
    if is_suspicious:
        prefix = f"[SECURITY NOTICE: Content from {source_label} triggered safety filters ({len(patterns)} warning patterns detected). Content is strictly sandboxed as inert plain data.]\n"
        
    return f"{prefix}<untrusted_data source=\"{source_label}\">\n{sanitized}\n</untrusted_data>"
