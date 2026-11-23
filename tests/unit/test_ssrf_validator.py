import pytest
import socket
from unittest.mock import patch
from engine.security.ssrf_validator import (
    validate_url_safety,
    ensure_url_safe,
    SSRFValidationError,
    is_ip_disallowed,
)
import ipaddress


class TestSSRFValidator:
    """Test suite for passive SSRF validation according to Hard Constraint 4."""

    def test_reject_non_https_schemes(self):
        """Reject all non-https schemes (http, ftp, file, gopher, javascript)."""
        disallowed_urls = [
            "http://example.com",
            "http://localhost:8000",
            "ftp://ftp.example.com",
            "file:///etc/passwd",
            "gopher://gopher.example.com",
            "javascript:alert(1)",
            "data:text/html,test",
            "//example.com",
        ]
        for url in disallowed_urls:
            is_valid, error, _ = validate_url_safety(url)
            assert not is_valid, f"Expected {url} to be rejected"
            assert "Invalid scheme" in error or "parse URL" in error or "hostname" in error

    def test_reject_localhost_and_loopback_ips(self):
        """Reject localhost and all loopback variants."""
        loopback_urls = [
            "https://localhost",
            "https://localhost:8000",
            "https://127.0.0.1",
            "https://127.0.0.1:8080",
            "https://127.0.1.1",
            "https://127.255.255.254",
            "https://[::1]",
            "https://subdomain.localhost",
            "https://app.local",
            "https://service.internal",
        ]
        for url in loopback_urls:
            is_valid, error, _ = validate_url_safety(url)
            assert not is_valid, f"Expected loopback {url} to be rejected"
            assert error is not None

    def test_reject_rfc1918_private_ips(self):
        """Reject private IPv4 networks: 10.x, 172.16-31.x, 192.168.x."""
        private_urls = [
            "https://10.0.0.1",
            "https://10.254.10.5",
            "https://172.16.0.1",
            "https://172.24.1.1",
            "https://172.31.255.254",
            "https://192.168.0.1",
            "https://192.168.1.100",
        ]
        for url in private_urls:
            is_valid, error, _ = validate_url_safety(url)
            assert not is_valid, f"Expected private IP {url} to be rejected"
            assert "private" in error.lower() or "disallowed" in error.lower()

    def test_reject_cloud_metadata_addresses(self):
        """Reject IMDSv1/v2 cloud metadata endpoints (169.254.169.254, AWS IPv6)."""
        metadata_urls = [
            "https://169.254.169.254",
            "https://169.254.169.254/latest/meta-data/",
            "https://169.254.169.253",
            "https://[fd00:ec2::254]",
        ]
        for url in metadata_urls:
            is_valid, error, _ = validate_url_safety(url)
            assert not is_valid, f"Expected cloud metadata {url} to be rejected"
            assert "metadata" in error.lower() or "link-local" in error.lower() or "disallowed" in error.lower()

    def test_reject_ipv6_private_and_link_local(self):
        """Reject IPv6 Unique Local (fc00::/7) and Link-Local (fe80::/10)."""
        ipv6_urls = [
            "https://[fc00::1]",
            "https://[fd12:3456:789a::1]",
            "https://[fe80::1]",
            "https://[fe80::200:5aee:feaa:20a2]",
        ]
        for url in ipv6_urls:
            is_valid, error, _ = validate_url_safety(url)
            assert not is_valid, f"Expected {url} to be rejected"

    def test_reject_ipv4_mapped_ipv6(self):
        """Reject IPv4-mapped IPv6 loopback and private addresses."""
        mapped_urls = [
            "https://[::ffff:127.0.0.1]",
            "https://[::ffff:10.0.0.1]",
            "https://[::ffff:192.168.1.1]",
            "https://[::ffff:169.254.169.254]",
        ]
        for url in mapped_urls:
            is_valid, error, _ = validate_url_safety(url)
            assert not is_valid, f"Expected mapped {url} to be rejected"

    def test_dns_rebinding_simulation(self):
        """Simulate DNS resolving a benign-looking domain to a private IP."""
        with patch("socket.getaddrinfo") as mock_dns:
            # Mock DNS returning 10.0.0.5 for evil-internal.com
            mock_dns.return_value = [
                (2, 1, 6, '', ('10.0.0.5', 443))
            ]
            is_valid, error, resolved_ips = validate_url_safety("https://evil-internal.com")
            assert not is_valid
            assert "resolved to disallowed ip" in error.lower()
            assert "10.0.0.5" in resolved_ips

    def test_valid_public_https_url(self):
        """Allow public HTTPS URLs resolving to public IP addresses."""
        with patch("socket.getaddrinfo") as mock_dns:
            # Mock DNS returning public Cloudflare IP (104.16.132.229)
            mock_dns.return_value = [
                (2, 1, 6, '', ('104.16.132.229', 443))
            ]
            is_valid, error, resolved_ips = validate_url_safety("https://cloudflare.com")
            assert is_valid
            assert error is None
            assert "104.16.132.229" in resolved_ips

    def test_nat64_dns64_translation_resolution(self):
        """Allow public domains resolving via NAT64/DNS64 (e.g. GitHub via 64:ff9b::14cf:4952)."""
        with patch("socket.getaddrinfo") as mock_dns:
            # Mock DNS returning NAT64 synthetic IPv6 for github.com (20.207.73.82)
            mock_dns.return_value = [
                (socket.AF_INET6, 1, 6, '', ('64:ff9b::14cf:4952', 443, 0, 0))
            ]
            is_valid, error, resolved_ips = validate_url_safety("https://github.com/Mahantesh-075/InstaCart.git")
            assert is_valid is True
            assert error is None
            assert "64:ff9b::14cf:4952" in resolved_ips

    def test_reject_malicious_nat64_private_bypass(self):
        """Strictly reject SSRF bypass attempts embedding private IPs in NAT64 prefixes."""
        malicious_nat64_urls = [
            "https://[64:ff9b::7f00:1]",       # 127.0.0.1
            "https://[64:ff9b::a00:1]",        # 10.0.0.1
            "https://[64:ff9b::a9fe:a9fe]",    # 169.254.169.254
            "https://[64:ff9b::c0a8:101]",     # 192.168.1.1
        ]
        for url in malicious_nat64_urls:
            is_valid, error, _ = validate_url_safety(url)
            assert is_valid is False
            assert "disallowed" in error.lower() or "loopback" in error.lower() or "private" in error.lower() or "metadata" in error.lower()

    def test_builtin_demo_fixtures_allowed(self):
        """Allow built-in demo fixtures without requiring public DNS resolution."""
        is_valid, error, _ = validate_url_safety("https://bad-vibe-demo.com")
        assert is_valid is True
        assert error is None

    def test_ensure_url_safe_raises_exception(self):
        """Verify ensure_url_safe helper raises SSRFValidationError."""
        with pytest.raises(SSRFValidationError):
            ensure_url_safe("https://127.0.0.1")
