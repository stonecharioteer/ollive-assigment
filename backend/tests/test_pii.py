"""Tests that sensitive user information is redacted before being stored in inference logs."""

from app.services.pii_redaction import redact_pii


def test_redact_email():
    """Email addresses in chat messages should be replaced before being written to logs so user privacy is protected."""
    text = "Contact me at user@example.com please"
    result = redact_pii(text)
    assert "[EMAIL_REDACTED]" in result
    assert "user@example.com" not in result


def test_redact_phone():
    """Phone numbers should be scrubbed from logs to prevent personal data leakage."""
    text = "Call me at 555-123-4567"
    result = redact_pii(text)
    assert "[PHONE_REDACTED]" in result
    assert "555-123-4567" not in result


def test_redact_ssn():
    """Social security numbers should never appear in stored inference logs."""
    text = "My SSN is 123-45-6789"
    result = redact_pii(text)
    assert "[SSN_REDACTED]" in result
    assert "123-45-6789" not in result


def test_redact_credit_card():
    """Credit card numbers in prompts should be masked in the audit trail."""
    text = "Card: 1234 5678 9012 3456"
    result = redact_pii(text)
    assert "[CC_REDACTED]" in result
    assert "1234 5678 9012 3456" not in result


def test_redact_none():
    """Messages that contain no PII should pass through unchanged."""
    text = "Hello, how are you today?"
    result = redact_pii(text)
    assert result == text


def test_redact_none_with_none_input():
    """A missing preview should not crash the redaction pipeline."""
    result = redact_pii(None)
    assert result is None
