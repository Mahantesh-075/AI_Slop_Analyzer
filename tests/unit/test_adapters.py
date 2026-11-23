import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path
from engine.adapters.semgrep_adapter import SemgrepAdapter
from engine.adapters.gitleaks_adapter import GitleaksAdapter
from engine.adapters.osv_adapter import OSVScannerAdapter


class TestSecurityAdapters:
    """Test suite verifying tool adapters, subprocess execution, and graceful fallbacks."""

    def test_semgrep_adapter_unavailable_handling(self):
        with patch("shutil.which", return_value=None):
            adapter = SemgrepAdapter()
            assert not adapter.is_available()
            assert adapter.status == "not available"
            findings = adapter.run(Path("."))
            assert findings == []

    def test_semgrep_adapter_parses_json(self):
        mock_output = """{
            "results": [
                {
                    "check_id": "rules.security.xss",
                    "path": "server.js",
                    "start": {"line": 15},
                    "extra": {
                        "message": "Potential XSS vulnerability",
                        "severity": "WARNING",
                        "lines": "res.send(req.query.userInput);"
                    }
                }
            ]
        }"""
        with patch("shutil.which", return_value="/usr/bin/semgrep"):
            adapter = SemgrepAdapter()
            assert adapter.is_available()

            mock_res = MagicMock()
            mock_res.stdout = mock_output
            with patch("subprocess.run", return_value=mock_res):
                findings = adapter.run(Path("."))
                assert len(findings) == 1
                assert findings[0].rule_id == "SEMGREP-xss"
                assert findings[0].severity == "high"
                assert "res.send" in findings[0].evidence

    def test_gitleaks_adapter_unavailable_handling(self):
        with patch("shutil.which", return_value=None):
            adapter = GitleaksAdapter()
            assert not adapter.is_available()
            assert adapter.status == "not available"
            assert adapter.run(Path(".")) == []

    def test_osv_adapter_unavailable_handling(self):
        with patch("shutil.which", return_value=None):
            adapter = OSVScannerAdapter()
            assert not adapter.is_available()
            assert adapter.status == "not available"
            assert adapter.run(Path(".")) == []

    def test_osv_adapter_parses_vulnerabilities(self):
        mock_json = """{
            "results": [
                {
                    "source": {"path": "package-lock.json"},
                    "packages": [
                        {
                            "package": {"name": "axios", "version": "0.21.1"},
                            "vulnerabilities": [
                                {
                                    "id": "GHSA-cph5-m8f7-6c5x",
                                    "summary": "Server-Side Request Forgery in axios"
                                }
                            ]
                        }
                    ]
                }
            ]
        }"""
        with patch("shutil.which", return_value="/usr/bin/osv-scanner"):
            adapter = OSVScannerAdapter()
            assert adapter.is_available()

            mock_res = MagicMock()
            mock_res.stdout = mock_json
            with patch("subprocess.run", return_value=mock_res):
                findings = adapter.run(Path("."))
                assert len(findings) == 1
                assert "OSV-GHSA-cph5-m8f7-6c5x" in findings[0].rule_id
                assert "axios" in findings[0].title
