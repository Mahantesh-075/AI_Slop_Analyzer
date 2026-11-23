import json
import logging
import subprocess
from pathlib import Path
from typing import List
from engine.adapters.base import BaseToolAdapter
from engine.evaluator import EvaluatedFinding

logger = logging.getLogger(__name__)


class OSVScannerAdapter(BaseToolAdapter):
    """Runs OSV-Scanner as a subprocess and parses JSON vulnerability output."""

    def __init__(self, binary_name: str = "osv-scanner"):
        super().__init__(binary_name)

    def run(self, repo_path: Path) -> List[EvaluatedFinding]:
        if not self.is_available():
            logger.warning("OSV-Scanner is not available. Skipping OSV scan.")
            return []

        findings: List[EvaluatedFinding] = []
        try:
            cmd = [
                self.tool_binary,
                "--format", "json",
                "--source", str(repo_path)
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
                results_list = data.get("results", [])
                for res in results_list:
                    package_source = res.get("source", {}).get("path", "")
                    for pkg in res.get("packages", []):
                        pkg_info = pkg.get("package", {})
                        pkg_name = pkg_info.get("name", "")
                        pkg_ver = pkg_info.get("version", "")
                        for vuln in pkg.get("vulnerabilities", []):
                            vuln_id = vuln.get("id", "CVE-UNKNOWN")
                            summary = vuln.get("summary", "Known dependency vulnerability")

                            findings.append(EvaluatedFinding(
                                rule_id=f"OSV-{vuln_id}",
                                title=f"Vulnerable Dependency: {pkg_name}@{pkg_ver} ({vuln_id})",
                                category="security",
                                severity="high",
                                points=8,
                                location=f"{package_source} -> {pkg_name}@{pkg_ver}",
                                evidence=f"Package {pkg_name} has known vulnerability {vuln_id}: {summary[:120]}",
                                why_it_matters=summary or "Dependency contains publicly known security flaw.",
                                suggested_fix=f"Upgrade {pkg_name} to a patched secure release.",
                                fix_example=f"npm install {pkg_name}@latest",
                                fix_effort="S"
                            ))
        except Exception as e:
            logger.error(f"OSV-Scanner execution failed with error: {e}")

        return findings
