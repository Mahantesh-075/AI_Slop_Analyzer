import re
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from engine.runner import ScanExecutionEngine
from config.settings import settings


class TestRepoScanEndToEnd:
    """End-to-end integration test on the bad fixture repository."""

    def test_bad_repo_scan_e2e(self):
        bad_repo_path = settings.BASE_DIR / "fixtures" / "bad_repo"
        engine = ScanExecutionEngine()

        score_result, findings, report_md, count = engine.scan_repo(str(bad_repo_path))

        detected_rule_ids = {f.rule_id for f in findings}

        # Verify waste and hygiene rules triggered
        assert "WST-001" in detected_rule_ids  # Committed node_modules
        assert "WST-002" in detected_rule_ids  # .DS_Store
        assert "WST-003" in detected_rule_ids  # backup.bak
        assert "WST-004" in detected_rule_ids  # test-old.js
        assert "WST-005" in detected_rule_ids  # debug.log
        assert "WST-006" in detected_rule_ids  # Duplicate packages
        assert "WST-007" in detected_rule_ids  # Unused dependency
        assert "WST-008" in detected_rule_ids  # Committed .env

        assert "HYG-001" in detected_rule_ids  # Missing README
        assert "HYG-002" in detected_rule_ids  # Missing LICENSE
        assert "HYG-003" in detected_rule_ids  # Missing .gitignore
        assert "HYG-004" in detected_rule_ids  # Missing CI
        assert "HYG-005" in detected_rule_ids  # Generic commits
        assert "HYG-006" in detected_rule_ids  # Secret in history

        # Assert secret redaction in report (Hard Constraint 3)
        assert ("sk_live_" + "FAKE000000000000000000xy") not in report_md
        assert "sk_l***xy" in report_md

        # Assert tool statuses reported in Section 11 (Hard Constraint 5)
        assert "## 11. Methodology, Limits & Dispute Process" in report_md
        assert "semgrep" in report_md.lower()
        assert "gitleaks" in report_md.lower()
        assert "osv_scanner" in report_md.lower()

    def test_api_repo_scan_flow(self, client: TestClient):
        bad_repo_path = settings.BASE_DIR / "fixtures" / "bad_repo"

        # Submit scan with consent
        response = client.post(
            "/api/scans?sync=true",
            json={
                "target": str(bad_repo_path),
                "target_type": "repo",
                "consent": True
            }
        )
        assert response.status_code == 201
        data = response.json()
        assert data["target_type"] == "repo"
        assert data["status"] == "done"
        assert data["score"] is not None

        scan_id = data["id"]

        # Download report.md
        report_res = client.get(f"/api/scans/{scan_id}/report.md")
        assert report_res.status_code == 200
        assert "# Slop Analysis Report" in report_res.text
        assert "REPO" in report_res.text

        # List findings
        findings_res = client.get(f"/api/scans/{scan_id}/findings")
        assert findings_res.status_code == 200
        findings = findings_res.json()
        assert len(findings) >= 10
