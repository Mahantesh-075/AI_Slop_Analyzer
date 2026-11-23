import pytest
from fastapi.testclient import TestClient


class TestHealthEndpoint:
    """Test suite verifying /health and /api/health endpoints."""

    def test_health_check_success(self, client: TestClient):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["database"] == "healthy"
        assert data["app_name"] == "AI Slop Analyzer"
        assert data["services"]["ssrf_validator"] == "active"

    def test_api_health_check_alias(self, client: TestClient):
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
