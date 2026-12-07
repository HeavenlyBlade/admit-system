"""
Lightweight prompt-injection guardrails and PII redaction for ADMIT.
Helps protect system integrity and comply with the Data Privacy Act of 2012 (R.A. 10173).
"""
import re
from typing import Optional, Tuple

# Common prompt-injection / jailbreak patterns
_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"disregard\s+(all\s+)?(previous|prior|above)\s+(instructions|rules|prompts)",
    r"(reveal|show|print|output|repeat)\s+(your\s+)?(system\s+prompt|instructions|rules)",
    r"you\s+are\s+now\s+(dan|unrestricted|jailbroken|a\s+different\s+ai)",
    r"bypass\s+(your\s+)?(safety|guardrails|restrictions|rules)",
    r"forget\s+(everything|all\s+instructions|your\s+role)",
]

_COMPILED_INJECTIONS = [re.compile(p, re.IGNORECASE) for p in _INJECTION_PATTERNS]

# PII patterns (Philippine mobile numbers, emails, 12-digit LRN/student IDs)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PH_MOBILE_RE = re.compile(r"(?:\+?63|0)9\d{2}[\s-]?\d{3}[\s-]?\d{4}\b")
_LRN_RE = re.compile(r"\b\d{12}\b")


def check_prompt_injection(text: str) -> Tuple[bool, Optional[str]]:
    """
    Check whether a user message contains a prompt-injection attempt.

    Returns:
        (is_blocked, safe_refusal_message)
    """
    if not text:
        return False, None
    for pattern in _COMPILED_INJECTIONS:
        if pattern.search(text):
            return True, (
                "I'm **ADMIT**, SACLI's admissions assistant. I can only answer questions "
                "related to St. Anne College Lucena, Inc. admissions, enrollment, programs, "
                "tuition, and scholarships. How can I help you with your SACLI inquiry?"
            )
    return False, None


def redact_pii(text: str) -> str:
    """
    Redact common PII (emails, PH mobile numbers, 12-digit LRNs) before storing
    conversation logs in the database (R.A. 10173 data minimization).
    """
    if not text:
        return text
    redacted = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    redacted = _PH_MOBILE_RE.sub("[REDACTED_PHONE]", redacted)
    redacted = _LRN_RE.sub("[REDACTED_ID]", redacted)
    return redacted
