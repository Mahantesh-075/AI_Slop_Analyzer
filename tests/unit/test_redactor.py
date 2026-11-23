import pytest
from engine.security.redactor import redact_secret_value, redact_evidence_text


class TestRedactor:
    """Test suite for secret redaction adhering to Hard Constraint 3."""

    def test_redact_secret_value_standard(self):
        """Redact tokens longer than 6 characters: show first 4 and last 2."""
        secret = "sk_live_1234567890abcdefghijkl"
        redacted = redact_secret_value(secret)
        assert redacted == "sk_l***kl"
        assert secret not in redacted

    def test_redact_secret_value_short(self):
        """Redact tokens with 6 or fewer characters by completely masking."""
        assert redact_secret_value("123456") == "******"
        assert redact_secret_value("abc") == "******"
        assert redact_secret_value("") == ""

    def test_redact_evidence_text_stripe_key(self):
        """Find and redact live Stripe secret keys in text."""
        snippet = f"const apiKey = '{'sk_live_' + 'FAKE000000000000000000xy'}';"
        redacted = redact_evidence_text(snippet)
        assert "sk_l***xy" in redacted
        assert "FAKE00000000" not in redacted

    def test_redact_evidence_text_bearer_token(self):
        """Find and redact Authorization: Bearer tokens."""
        header = "Authorization: Bearer secret_jwt_token_value_here_12345"
        redacted = redact_evidence_text(header)
        assert "Bearer secr***45" in redacted

    def test_redact_evidence_text_aws_key(self):
        """Find and redact AWS Access Key IDs."""
        env_line = "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE"
        redacted = redact_evidence_text(env_line)
        assert "AKIA***LE" in redacted
        assert "IOSFODNN" not in redacted
