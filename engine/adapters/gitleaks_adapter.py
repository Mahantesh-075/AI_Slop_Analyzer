import json
import logging
import subprocess
import tempfile
import os
from pathlib import Path
from typing import List
from engine.adapters.base import BaseToolAdapter
from engine.evaluator import EvaluatedFinding
from engine.security.redactor import redact_secret_value

logger = logging.getLogger(__name__)


class GitleaksAdapter(BaseToolAdapter):
    """Runs Gitleaks secret scanner as a subprocess and parses JSON output."""

    def __init__(self, binary_name: str = "gitleaks"):
        super().__init__(binary_name)

    def run(self, repo_path: Path) -> List[EvaluatedFinding]:
        if not self.is_available():
            logger.warning("Gitleaks is not available. Skipping Gitleaks scan.")
            return []

        findings: List[EvaluatedFinding] = []
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp_file:
            report_path = tmp_file.name

        try:
            cmd = [
                self.tool_binary,
                "detect",
                "--source", str(repo_path),
                "--report-format", "json",
                "--report-path", report_path,
                "--no-banner"
            ]
            subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60,
                check=False
            )

            if os.path.exists(report_path) and os.path.getsize(report_path) > 0:
                with open(report_path, "r", encoding="utf-8") as f:
                    leak_items = json.load(f)

                for item in leak_items:
                    desc = item.get("Description", "Detected Secret")
                    file_path = item.get("File", "")
                    line_num = item.get("StartLine", 1)
                    raw_secret = item.get("Secret", "")
                    commit_sha = item.get("Commit", "")

                    redacted = redact_secret_value(raw_secret)
                    loc = f"{file_path}:{line_num}"
                    if commit_sha:
                        loc = f"{loc} (commit {commit_sha[:8]})"

                    findings.append(EvaluatedFinding(
                        rule_id="GITLEAKS-SECRET",
                        title=f"Leaked Secret: {desc}",
                        category="security",
                        severity="critical",
                        points=15,
                        location=loc,
                        evidence=f"Secret token: {redacted}",
                        why_it_matters="Committed secrets can be permanently extracted from git history.",
                        suggested_fix="Immediately rotate this secret and scrub it from git history with git-filter-repo.",
                        fix_example="git filter-repo --invert-paths --path <file>",
                        fix_effort="S"
                    ))
        except Exception as e:
            logger.error(f"Gitleaks scan failed with error: {e}")
        finally:
            if os.path.exists(report_path):
                os.remove(report_path)

        return findings
