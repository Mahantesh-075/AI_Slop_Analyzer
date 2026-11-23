import json
import pytest
from fastapi.testclient import TestClient
from engine.evaluator import EvaluatedFinding
from engine.sarif import generate_sarif_report


class TestSarifExport:
    """Verifies SARIF 2.1.0 generation and API endpoint."""

    def test_generate_sarif_report_structure(self):
        findings = [
            EvaluatedFinding(
                rule_id="SEC-001",
                title="Committed .env File",
                category="security",
                severity="critical",
                points=15,
                location=".env:1",
                evidence="DATABASE_URL=postgres://...",
                why_it_matters="Exposes production credentials",
                suggested_fix="Delete .env and add to .gitignore",
                fix_example=".env in .gitignore",
                fix_effort="XS",
                fix_template_id="FIX-SEC-001"
            ),
            EvaluatedFinding(
                rule_id="UI-001",
                title="Purple Gradient Hero",
                category="ui",
                severity="medium",
                points=4,
                location="app/hero.tsx",
                evidence="bg-gradient-to-r from-purple-600 to-blue-500",
                why_it_matters="Aesthetic marker of AI templates",
                suggested_fix="Use solid brand color",
                fix_example="text-slate-900",
                fix_effort="XS",
                fix_template_id="FIX-UI-GRADIENT"
            ),
        ]

        sarif = generate_sarif_report(findings, "https://example.com")

        assert sarif["version"] == "2.1.0"
        assert "$schema" in sarif
        assert len(sarif["runs"]) == 1

        run = sarif["runs"][0]
        assert run["tool"]["driver"]["name"] == "AI Slop Analyzer"
        assert len(run["results"]) == 2

        # Check critical -> error mapping
        res_sec = next(r for r in run["results"] if r["ruleId"] == "SEC-001")
        assert res_sec["level"] == "error"
        assert res_sec["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] == ".env"
        assert res_sec["locations"][0]["physicalLocation"]["region"]["startLine"] == 1

        # Check medium -> warning mapping
        res_ui = next(r for r in run["results"] if r["ruleId"] == "UI-001")
        assert res_ui["level"] == "warning"

    def test_api_sarif_endpoint(self, client: TestClient):
        # Create a scan
        create_res = client.post(
            "/api/scans?sync=true",
            json={
                "target": "fixtures/human_sample",
                "target_type": "repo",
                "consent": True
            }
        )
        assert create_res.status_code == 201
        scan_id = create_res.json()["id"]

        # Request SARIF export
        sarif_res = client.get(f"/api/scans/{scan_id}/sarif")
        assert sarif_res.status_code == 200
        sarif_data = sarif_res.json()

        assert sarif_data["version"] == "2.1.0"
        assert "runs" in sarif_data
        assert sarif_data["runs"][0]["tool"]["driver"]["name"] == "AI Slop Analyzer"
