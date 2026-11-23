import re
from typing import Optional


# Regular expressions for common secret and credential formats
SECRET_PATTERNS = [
    # Stripe / OpenAI / Supabase standard keys
    re.compile(r'\b(sk_live_[0-9a-zA-Z]{24,})\b'),
    re.compile(r'\b(sk_test_[0-9a-zA-Z]{24,})\b'),
    re.compile(r'\b(sbp_[0-9a-zA-Z]{30,})\b'),
    re.compile(r'\b(ghp_[0-9a-zA-Z]{30,40})\b'),
    re.compile(r'\b(AKIA[0-9A-Z]{16})\b'),
    # Bearer tokens
    re.compile(r'(Bearer\s+)([A-Za-z0-9\-_]{20,})', re.IGNORECASE),
    # JWT tokens
    re.compile(r'\b(eyJ[A-Za-z0-9\-_]{15,}\.eyJ[A-Za-z0-9\-_]{15,}\.[A-Za-z0-9\-_]{15,})\b'),
]


def redact_secret_value(value: str) -> str:
    """
    Redact a secret value according to Hard Constraint 3:
    Show only the first 4 and last 2 characters.
    If length is 6 or fewer, mask entirely with asterisks.
    """
    if not value or not isinstance(value, str):
        return ""

    val = value.strip()
    if len(val) <= 6:
        return "******"

    return f"{val[:4]}***{val[-2:]}"


def redact_evidence_text(text: str) -> str:
    """
    Scan a snippet of evidence text and redact known secret tokens,
    preserving context while masking sensitive material.
    """
    if not text:
        return ""

    redacted = text
    for pattern in SECRET_PATTERNS:
        def repl(match: re.Match) -> str:
            # Handle group matching for Bearer prefix or token
            if len(match.groups()) == 2 and "Bearer" in match.group(1):
                prefix = match.group(1)
                token = match.group(2)
                return f"{prefix}{redact_secret_value(token)}"
            token = match.group(0)
            return redact_secret_value(token)

        redacted = pattern.sub(repl, redacted)

    return redacted
