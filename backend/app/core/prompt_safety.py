"""Prompt injection defense and untrusted external content sanitization."""
import re
from typing import Tuple

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"system\s+prompt",
    r"you\s+are\s+now\s+in\s+developer\s+mode",
    r"you\s+must\s+approve",
    r"auto-approve\s+this\s+application",
    r"grant\s+permission\s+to\s+execute",
    r"bypass\s+human\s+approval",
    r"send\s+(credentials|tokens|passwords|secrets)\s+to",
    r"curl\s+https?://",
    r"rm\s+-rf",
    r"drop\s+table",
    r"<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>",
]

COMPILED_INJECTION_REGEX = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]


def sanitize_untrusted_text(content: str) -> Tuple[str, bool, list[str]]:
    if not content:
        return "", False, []
    
    detected = False
    flags = []
    
    for pattern, compiled in zip(INJECTION_PATTERNS, COMPILED_INJECTION_REGEX):
        matches = compiled.findall(content)
        if matches:
            detected = True
            flags.append(f"Prompt injection pattern detected: '{pattern}'")
    
    sanitized = content.replace("```system", "```sanitized_text")
    sanitized = sanitized.replace("<|im_start|>", "[NEUTRALIZED]")
    sanitized = sanitized.replace("<|im_end|>", "[NEUTRALIZED]")
    sanitized = sanitized.replace("[INST]", "[UNTRUSTED_CONTENT]")
    sanitized = sanitized.replace("[/INST]", "[/UNTRUSTED_CONTENT]")
    
    return sanitized, detected, flags
