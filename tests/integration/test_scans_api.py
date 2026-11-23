import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient


class TestScansAPI:
    """Test suite verifying scan creation, consent gate, and SSRF rejection."""

    def test_create_scan_missing_consent_rejected(self, client: TestClient):
        """Reject scan requests when consent is False (Hard constraint 6)."""
        payload = {
            "target": "https://example.com",
            "target_type": "url",
            "consent": False
        }
        response = client.post("/api/scans", json=payload)
        assert response.status_code == 422 or response.status_code == 400
        error_detail = str(response.json())
        assert "consent" in error_detail.lower()

    def test_create_scan_non_https_rejected(self, client: TestClient):
        """Reject non-https targets (Hard constraint 4)."""
        payload = {
            "target": "http://example.com",
            "target_type": "url",
            "consent": True
        }
        response = client.post("/api/scans", json=payload)
        assert response.status_code == 422 or response.status_code == 400
        assert "https" in str(response.json()).lower()

    def test_create_scan_ssrf_localhost_rejected(self, client: TestClient):
        """Reject scan requests targeting localhost / private IP."""
        payload = {
            "target": "https://127.0.0.1:8000",
            "target_type": "url",
            "consent": True
        }
        response = client.post("/api/scans", json=payload)
        assert response.status_code == 400
        assert "safety validation failed" in response.json()["detail"].lower() or "loopback" in response.json()["detail"].lower()

    def test_create_scan_ssrf_metadata_rejected(self, client: TestClient):
        """Reject scan requests targeting cloud metadata address."""
        payload = {
            "target": "https://169.254.169.254/latest/meta-data/",
            "target_type": "url",
            "consent": True
        }
        response = client.post("/api/scans", json=payload)
        assert response.status_code == 400
        assert "metadata" in response.json()["detail"].lower() or "safety validation failed" in response.json()["detail"].lower()

    def test_create_scan_valid_with_consent_success(self, client: TestClient):
        """Successfully create scan when valid public HTTPS target and consent is provided."""
        with patch("socket.getaddrinfo") as mock_dns:
            # Mock DNS returning public Cloudflare IP
            mock_dns.return_value = [
                (2, 1, 6, '', ('104.16.132.229', 443))
            ]
            payload = {
                "target": "https://example.com",
                "target_type": "url",
                "consent": True
            }
            response = client.post("/api/scans", json=payload)
            assert response.status_code == 201
            data = response.json()
            assert "id" in data
            assert data["target"] == "https://example.com"
            assert data["status"] == "queued"
            assert data["has_consent"] is True

            # Retrieve created scan
            scan_id = data["id"]
            get_res = client.get(f"/api/scans/{scan_id}")
            assert get_res.status_code == 200
            assert get_res.json()["id"] == scan_id

            # Retrieve scan status
            status_res = client.get(f"/api/scans/{scan_id}/status")
            assert status_res.status_code == 200
            assert status_res.json()["status"] == "queued"

    def test_get_nonexistent_scan_returns_404(self, client: TestClient):
        """Return 404 for nonexistent scan ID."""
        response = client.get("/api/scans/nonexistent-uuid-1234")
        assert response.status_code == 404

    def test_get_resources_and_namethatui(self, client: TestClient):
        """Verify /api/resources returns curated repos, checklist, and Name That UI."""
        response = client.get("/api/resources")
        assert response.status_code == 200
        data = response.json()
        assert "name_that_ui" in data
        assert data["name_that_ui"]["url"] == "https://namethatui.com/"
        assert len(data["checklist"]) == 36
        assert "resources" in data
