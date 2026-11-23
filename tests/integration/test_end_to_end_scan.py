import re
from pathlib import Path
from unittest.mock import patch
import httpx
import pytest
from fastapi.testclient import TestClient

from engine.runner import ScanExecutionEngine
from config.settings import settings


def create_bad_site_mock_transport() -> httpx.MockTransport:
    """Mock HTTP transport serving the intentionally vulnerable bad fixture site."""
    bad_site_dir = settings.BASE_DIR / "fixtures" / "bad_site"

    index_html = (bad_site_dir / "index.html").read_text(encoding="utf-8")
    app_js = (bad_site_dir / "app.js").read_text(encoding="utf-8").replace("__FAKE_STRIPE_TEST_KEY__", "sk_live_" + "FAKE000000000000000000xy")
    env_content = (bad_site_dir / ".env").read_text(encoding="utf-8")
    git_config = (bad_site_dir / ".git" / "config").read_text(encoding="utf-8")

    def handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        path = request.url.path

        if path in ("/", "/index.html"):
            return httpx.Response(
                200,
                text=index_html,
                headers={
                    "content-type": "text/html",
                    "access-control-allow-origin": "*",  # CORS flaw
                    # Deliberately missing CSP, HSTS, X-Frame-Options, X-Content-Type-Options
                }
            )
        elif path == "/app.js":
            return httpx.Response(
                200,
                text=app_js,
                headers={"content-type": "application/javascript"}
            )
        elif path == "/.env":
            return httpx.Response(
                200,
                text=env_content,
                headers={"content-type": "text/plain"}
            )
        elif path == "/.git/config":
            return httpx.Response(
                200,
                text=git_config,
                headers={"content-type": "text/plain"}
            )
        elif path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(404, text="Not Found")

    return httpx.MockTransport(handler)


class TestEndToEndScanAndGoldenFile:
    """End-to-end integration and golden file test on the intentionally bad fixture site."""

    def test_bad_site_end_to_end_scan(self):
        transport = create_bad_site_mock_transport()
        mock_client = httpx.Client(transport=transport)
        engine = ScanExecutionEngine(http_client=mock_client)

        with patch("engine.fetcher.crawler.validate_url_safety", return_value=(True, None, ["104.16.132.229"])):
            score_result, findings, report_md, pages_count = engine.scan_url("https://bad-vibe-demo.com")

        # Verify findings
        detected_rule_ids = {f.rule_id for f in findings}
        expected_rule_ids = {
            "SEC-001",  # Exposed .env
            "SEC-002",  # Exposed .git
            "SEC-003",  # Missing CSP
            "SEC-004",  # Missing HSTS
            "SEC-005",  # Missing X-Frame-Options
            "SEC-006",  # Missing X-Content-Type-Options
            "SEC-007",  # Stripe key
            "SEC-009",  # AWS key
            "SEC-010",  # GitHub PAT
            "SEC-011",  # Wildcard CORS
            "SEC-012",  # Source maps
        }
        assert expected_rule_ids.issubset(detected_rule_ids), f"Missing expected rules: {expected_rule_ids - detected_rule_ids}"

        # Assert score reflects critical defects (must be at least 25 points, security sub-score 100)
        assert score_result.category_scores["security"].sub_score == 100.0
        assert score_result.overall_score >= 25.0

        # Assert ALL secret values in output are redacted (Hard constraint 3)
        raw_secrets = [
            "sk_live_" + "FAKE000000000000000000xy",
            "AKIAIOSFODNN7EXAMPLE",
            "ghp_1234567890abcdefghijklmnopqrstuvwxyz"
        ]
        for secret in raw_secrets:
            assert secret not in report_md, f"Leaked unredacted secret in report: {secret}"
            for f in findings:
                assert secret not in f.evidence, f"Leaked unredacted secret in finding evidence: {secret}"

        # Golden-file comparison:
        golden_path = settings.BASE_DIR / "tests" / "golden" / "bad_site_expected_report.md"
        golden_path.parent.mkdir(parents=True, exist_ok=True)

        # Normalize volatile dates and timings for golden comparison
        normalized_report = re.sub(r'Date:\*\* \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}', 'Date:** YYYY-MM-DD HH:MM:SS', report_md)

        if not golden_path.exists():
            # First run: establish golden file
            golden_path.write_text(normalized_report, encoding="utf-8")

        expected_golden = golden_path.read_text(encoding="utf-8")
        assert normalized_report == expected_golden, "Generated report diverged from golden-file specification!"

    def test_api_download_report_and_findings(self, client: TestClient):
        """Verify API endpoints for downloading report.md and listing findings."""
        transport = create_bad_site_mock_transport()
        mock_client = httpx.Client(transport=transport)

        with patch("api.routers.scans.scan_engine", ScanExecutionEngine(http_client=mock_client)):
            with patch("socket.getaddrinfo", return_value=[(2, 1, 6, '', ('104.16.132.229', 443))]):
                create_res = client.post(
                    "/api/scans?sync=true",
                    json={"target": "https://bad-vibe-demo.com", "target_type": "url", "consent": True}
                )
                assert create_res.status_code == 201
                scan_data = create_res.json()
                scan_id = scan_data["id"]
                assert scan_data["status"] == "done"

                # Download report.md
                report_res = client.get(f"/api/scans/{scan_id}/report.md")
                assert report_res.status_code == 200
                assert report_res.headers["content-type"].startswith("text/markdown")
                assert "# Slop Analysis Report" in report_res.text
                assert "not authorship" in report_res.text.lower()

                # Get structured findings
                findings_res = client.get(f"/api/scans/{scan_id}/findings")
                assert findings_res.status_code == 200
                findings_list = findings_res.json()
                assert len(findings_list) >= 10
                rule_ids = [f["rule_id"] for f in findings_list]
                assert "SEC-001" in rule_ids
                assert "SEC-007" in rule_ids

                # Dispute a finding
                first_finding_id = findings_list[0]["id"]
                dispute_res = client.post(
                    f"/api/findings/{first_finding_id}/dispute",
                    json={"reason": "Testing false positive dispute functionality."}
                )
                assert dispute_res.status_code == 200
                assert dispute_res.json()["status"] == "disputed"
