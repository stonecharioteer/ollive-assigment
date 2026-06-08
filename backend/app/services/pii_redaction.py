import re


def redact_pii(text: str | None) -> str | None:
    """Apply regex-based PII redaction to text."""
    if not text:
        return text
    
    # Email addresses
    text = re.sub(
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        '[EMAIL_REDACTED]',
        text,
    )
    
    # Phone numbers (US format)
    text = re.sub(
        r'(\+?1[-\s]?)?\(?[0-9]{3}\)?[-\s]?[0-9]{3}[-\s]?[0-9]{4}',
        '[PHONE_REDACTED]',
        text,
    )
    
    # Credit card numbers (basic pattern)
    text = re.sub(
        r'\b(?:\d[ -]*?){13,16}\b',
        '[CC_REDACTED]',
        text,
    )
    
    # SSN patterns
    text = re.sub(
        r'\b\d{3}[-\s]?\d{2}[-\s]?\d{4}\b',
        '[SSN_REDACTED]',
        text,
    )
    
    return text
