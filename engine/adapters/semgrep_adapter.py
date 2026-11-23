import json
import logging
import subprocess
from pathlib import Path
from typing import List
from engine.adapters.base import BaseToolAdapter
from engine.evaluator import EvaluatedFinding
from engine.security.redactor import redact_evidence_text

logger = logging.getLogger(__name__)


class SemgrepAdapter(BaseToolAdapter):
    """Runs Semgrep static analysis as a subprocess and parses JSON output."""

    def __init__(self, binary_name: str = "semgrep"):
        super().__init__(binary_name)

    def run(self, repo_path: Path) -> List[EvaluatedFinding]:
        if not self.is_available():
            logger.warning(f"Semgrep is not available. Skipping Semgrep scan.")
            return []

        findings: List[EvaluatedFinding] = []
        try:
            cmd = [
                self.tool_binary,
                "scan",
                "--json",
                "--quiet",
                "--config", "auto",
                str(repo_path)
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60,
                check=False
            )
            if result.stdout:
                data = json.loads(result.stdout)
                for item in data.get("results", []):
                    check_id = item.get("check_id", "semgrep-finding")
                    path = item.get("path", "")
                    start_line = item.get("start", {}).get("line", 1)
                    message = item.get("extra", {}).get("message", "Semgrep security finding")
                    severity_raw = item.get("extra", {}).get("severity", "WARNING").lower()

                    severity_map = {"error": "critical", "warning": "high", "info": "low"}
                    severity = severity_map.get(severity_raw, "medium")
                    points = 15 if severity == "critical" else (8 if severity == "high" else 4)

                    lines_snippet = item.get("extra", {}).get("lines", "")
                    evidence = redact_evidence_text(lines_snippet[:200])

                    findings.append(EvaluatedFinding(
                        rule_id=f"SEMGREP-{check_id.split('.')[-1][:20]}",
                        title=f"Semgrep: {message[:80]}",
                        category="security",
                        severity=severity,
                        points=points,
                        location=f"{path}:{start_line}",
                        evidence=evidence or "Detected by Semgrep rule",
                        why_it_matters=message,
                        suggested_fix="Remediate code pattern identified by Semgrep static analysis.",
                        fix_example="",
                        fix_effort="M"
                    ))
        except Exception as e:
            logger.error(f"Semgrep scan failed with error: {e}")

        return findings
