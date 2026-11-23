import pytest
from engine.security.ssrf_validator import validate_url_safety, ensure_url_safe, SSRFValidationError


class TestSSRFStress:
    """Adversarial stress testing against SSRF validator across obfuscated and hostile IP encodings."""

    @pytest.mark.parametrize("adversarial_url", [
        # Dword integer representation of 127.0.0.1
        "https://2130706433/",
        # Hex representation of 127.0.0.1
        "https://0x7f000001/",
        # Standard IPv4 loopbacks
        "https://127.0.0.1/",
        "https://127.1.2.3:8080/",
        # RFC 1918 Private Ranges
        "https://10.0.0.1/",
        "https://10.255.255.254/",
        "https://172.16.0.1/",
        "https://172.31.255.255/",
        "https://192.168.0.1/",
        "https://192.168.1.254/",
        # Cloud Metadata (IMDSv1/v2)
        "https://169.254.169.254/latest/meta-data/",
        "https://169.254.169.253/",
        # IPv6 Loopback
        "https://[::1]/",
        "https://[0:0:0:0:0:0:0:1]/",
        # IPv4-mapped IPv6 addresses
        "https://[::ffff:127.0.0.1]/",
        "https://[::ffff:10.0.0.1]/",
        "https://[::ffff:169.254.169.254]/",
        "https://[::ffff:192.168.1.1]/",
        # IPv6 Link-Local
        "https://[fe80::1]/",
        # IPv6 Unique Local Address (ULA)
        "https://[fc00::1]/",
        "https://[fd00::1]/",
        "https://[fd00:ec2::254]/",
        # Disallowed hostnames and suffixes
        "https://localhost/",
        "https://localhost:8000/",
        "https://api.localhost/",
        "https://service.local/",
        "https://db.internal/",
        "https://router.lan/",
        "https://metadata.google.internal/computeMetadata/v1/",
        "https://instance-data/",
        # Credentials embedding disallowed IP
        "https://user:password@127.0.0.1:443/",
        "https://admin:token@169.254.169.254/",
        # Non-HTTPS schemes
        "http://127.0.0.1/",
        "http://example.com/",
        "ftp://example.com/",
        "file:///etc/passwd",
        "gopher://127.0.0.1:70/",
    ])
    def test_ssrf_rejects_adversarial_targets(self, adversarial_url: str):
        """Verify all hostile, internal, metadata, or obfuscated URLs are strictly rejected."""
        is_safe, error, resolved_ips = validate_url_safety(adversarial_url)
        assert is_safe is False, f"Expected {adversarial_url} to be rejected, but it was accepted!"
        assert error is not None

        with pytest.raises(SSRFValidationError):
            ensure_url_safe(adversarial_url)

    def test_ssrf_malformed_and_giant_urls(self):
        """Ensure malformed, empty, or giant URLs fail cleanly without unhandled exceptions."""
        cases = [
            "",
            "   ",
            "not_a_url",
            "https://",
            "https:///path",
            "https://" + "a" * 10000 + ".com",
            None,
        ]
        for case in cases:
            is_safe, error, _ = validate_url_safety(case)
            assert is_safe is False
            assert error is not None
