import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

from engine.evaluator import EvaluatedFinding, RuleEvaluator
from engine.repo.manifest_parser import ManifestParser
from engine.repo.waste_detector import WasteDetector
from engine.repo.hygiene_detector import HygieneDetector
from engine.adapters import SemgrepAdapter, GitleaksAdapter, OSVScannerAdapter


class RepoAnalysisResult(BaseModel):
    findings: List[EvaluatedFinding]
    files_analyzed: int
    total_files: int
    tool_statuses: Dict[str, str] = Field(default_factory=dict)


class RepoAnalyzer:
    """Orchestrates comprehensive analysis of a cloned Git repository."""

    def __init__(self, evaluator: Optional[RuleEvaluator] = None):
        self.evaluator = evaluator or RuleEvaluator()
        self.semgrep = SemgrepAdapter()
        self.gitleaks = GitleaksAdapter()
        self.osv = OSVScannerAdapter()

    def analyze(self, repo_path: Path) -> RepoAnalysisResult:
        findings: List[EvaluatedFinding] = []

        # Count total files
        all_files: List[str] = []
        for root, dirs, files in os.walk(repo_path):
            if ".git" in root.split(os.sep) or "node_modules" in root.split(os.sep):
                continue
            for f in files:
                all_files.append(os.path.join(root, f))

        total_files = len(all_files)

        # 1. Manifest & Dependency Analysis
        manifest_parser = ManifestParser(repo_path)
        deps, duplicate_warnings = manifest_parser.inspect_dependencies()

        for dup in duplicate_warnings:
            template = self.evaluator.fix_templates.get("FIX-WST-DUPLICATE-PKG")
            findings.append(EvaluatedFinding(
                rule_id="WST-006",
                title=f"Duplicate Libraries Installed: {dup['group']}",
                category="waste",
                severity="medium",
                points=4,
                location=f"{dup['file']} -> {dup['packages']}",
                evidence=dup["message"],
                why_it_matters=template.why if template else "Reduces bundle bloat and divergent library behavior.",
                suggested_fix=template.what if template else "Standardize on a single library and uninstall duplicates.",
                fix_example=template.example if template else "",
                fix_effort=template.effort if template else "S",
                fix_template_id="FIX-WST-DUPLICATE-PKG"
            ))

        # 2. Waste & Stray Artifact Detection
        waste_detector = WasteDetector(repo_path)
        waste_items = waste_detector.scan_waste_files()

        type_to_rule = {
            "committed_node_modules": ("WST-001", "Committed node_modules Directory in Git", "high", 8, "FIX-WST-NODEMODULES"),
            "stray_file": ("WST-002", "Stray OS Artifact File", "low", 1, "FIX-WST-STRAY")
        }

        for item in waste_items:
            path_val = item["path"]
            if path_val.startswith(".env"):
                rule_id = "WST-008"
                title = "Committed .env Environment File"
                severity = "critical"
                points = 15
                fix_id = "FIX-WST-ENV-COMMITTED"
            elif path_val.endswith(".log"):
                rule_id = "WST-005"
                title = "Debug Log File Committed to Repository"
                severity = "low"
                points = 1
                fix_id = "FIX-WST-LOG"
            elif any(path_val.endswith(ext) for ext in [".bak", ".tmp", ".swp"]):
                rule_id = "WST-003"
                title = "Backup or Temporary File Left in Repository"
                severity = "low"
                points = 1
                fix_id = "FIX-WST-BACKUP"
            elif any(k in path_val.lower() for k in ["test-old", "old-test", "app-copy", "copy-of-"]):
                rule_id = "WST-004"
                title = "Obsolete Copy or Dead Test File"
                severity = "medium"
                points = 4
                fix_id = "FIX-WST-OBSOLETE"
            elif item["type"] == "committed_node_modules":
                rule_id = "WST-001"
                title = "Committed node_modules Directory in Git"
                severity = "high"
                points = 8
                fix_id = "FIX-WST-NODEMODULES"
            else:
                rule_id = "WST-002"
                title = "Stray OS Artifact File"
                severity = "low"
                points = 1
                fix_id = "FIX-WST-STRAY"

            template = self.evaluator.fix_templates.get(fix_id)
            findings.append(EvaluatedFinding(
                rule_id=rule_id,
                title=title,
                category="waste",
                severity=severity,
                points=points,
                location=path_val,
                evidence=item["reason"],
                why_it_matters=template.why if template else "Stray files pollute git repositories.",
                suggested_fix=template.what if template else "Remove file and ignore in .gitignore.",
                fix_example=template.example if template else "",
                fix_effort=template.effort if template else "XS",
                fix_template_id=fix_id
            ))

        # Check unused dependencies
        unused_deps = waste_detector.scan_unused_dependencies(deps)
        for u in unused_deps:
            template = self.evaluator.fix_templates.get("FIX-WST-UNUSED-DEP")
            findings.append(EvaluatedFinding(
                rule_id="WST-007",
                title=f"Unused Dependency in Manifest: {u}",
                category="waste",
                severity="low",
                points=1,
                location=f"package.json: {u}",
                evidence=f"Package '{u}' is declared in dependencies but never imported in source files.",
                why_it_matters=template.why if template else "Unused packages slow down installation and expand attack surface.",
                suggested_fix=template.what if template else f"Run npm uninstall {u}",
                fix_example=template.example if template else "",
                fix_effort=template.effort if template else "XS",
                fix_template_id="FIX-WST-UNUSED-DEP"
            ))

        # 3. Repo Hygiene Detection
        hygiene_detector = HygieneDetector(repo_path)
        hygiene_res = hygiene_detector.scan_hygiene()

        if hygiene_res["missing_readme"]:
            template = self.evaluator.fix_templates.get("FIX-HYG-README")
            findings.append(EvaluatedFinding(
                rule_id="HYG-001",
                title="Missing README.md Documentation",
                category="hygiene",
                severity="medium",
                points=4,
                location="README.md",
                evidence="No README file was found in the repository root.",
                why_it_matters=template.why if template else "Missing documentation impedes onboarding.",
                suggested_fix=template.what if template else "Create README.md with overview and usage instructions.",
                fix_example=template.example if template else "",
                fix_effort="XS",
                fix_template_id="FIX-HYG-README"
            ))

        if hygiene_res["missing_license"]:
            template = self.evaluator.fix_templates.get("FIX-HYG-LICENSE")
            findings.append(EvaluatedFinding(
                rule_id="HYG-002",
                title="Missing LICENSE File",
                category="hygiene",
                severity="medium",
                points=4,
                location="LICENSE",
                evidence="No LICENSE file found in the repository root.",
                why_it_matters=template.why if template else "Unlicensed repositories carry legal ambiguities.",
                suggested_fix=template.what if template else "Add standard LICENSE file (e.g., MIT, Apache 2.0).",
                fix_example=template.example if template else "",
                fix_effort="XS",
                fix_template_id="FIX-HYG-LICENSE"
            ))

        if hygiene_res["missing_gitignore"]:
            template = self.evaluator.fix_templates.get("FIX-HYG-GITIGNORE")
            findings.append(EvaluatedFinding(
                rule_id="HYG-003",
                title="Missing .gitignore File",
                category="hygiene",
                severity="medium",
                points=4,
                location=".gitignore",
                evidence="No .gitignore configuration found in repository.",
                why_it_matters=template.why if template else "Risks committing secrets, node_modules, and cache files.",
                suggested_fix=template.what if template else "Create a .gitignore template.",
                fix_example=template.example if template else "",
                fix_effort="XS",
                fix_template_id="FIX-HYG-GITIGNORE"
            ))

        if hygiene_res["missing_ci"]:
            template = self.evaluator.fix_templates.get("FIX-HYG-CI")
            findings.append(EvaluatedFinding(
                rule_id="HYG-004",
                title="Missing Automated CI/CD Pipeline",
                category="hygiene",
                severity="medium",
                points=4,
                location=".github/workflows/",
                evidence="No continuous integration configuration (.github/workflows, .gitlab-ci) detected.",
                why_it_matters=template.why if template else "Without CI, code quality regressions go unnoticed.",
                suggested_fix=template.what if template else "Add automated CI test workflow.",
                fix_example=template.example if template else "",
                fix_effort="S",
                fix_template_id="FIX-HYG-CI"
            ))

        if len(hygiene_res["generic_commits"]) >= 2:
            template = self.evaluator.fix_templates.get("FIX-HYG-COMMITS")
            sample_msgs = [f"'{c['message']}' ({c['hash']})" for c in hygiene_res["generic_commits"][:3]]
            findings.append(EvaluatedFinding(
                rule_id="HYG-005",
                title="Bulk Generic Commit Messages in Git History",
                category="hygiene",
                severity="low",
                points=1,
                location="git-log",
                evidence=f"Recent commits include generic messages: {', '.join(sample_msgs)}",
                why_it_matters=template.why if template else "Vague commits obscure git bisect and release notes.",
                suggested_fix=template.what if template else "Adopt conventional commits.",
                fix_example=template.example if template else "",
                fix_effort="XS",
                fix_template_id="FIX-HYG-COMMITS"
            ))

        for sec in hygiene_res["secrets_in_history"]:
            template = self.evaluator.fix_templates.get("FIX-HYG-GITSECRET")
            findings.append(EvaluatedFinding(
                rule_id="HYG-006",
                title="Exposed Secret in Git Commit History",
                category="hygiene",
                severity="critical",
                points=15,
                location=f"commit {sec['hash']}",
                evidence=f"Found credential pattern in commit: {sec['evidence']}",
                why_it_matters=template.why if template else "Committed secrets persist permanently in git history.",
                suggested_fix=template.what if template else "Rotate secret and rewrite git history.",
                fix_example=template.example if template else "",
                fix_effort="M",
                fix_template_id="FIX-HYG-GITSECRET"
            ))

        if hygiene_res["empty_agent_config"]:
            template = self.evaluator.fix_templates.get("FIX-HYG-AGENTCFG")
            findings.append(EvaluatedFinding(
                rule_id="HYG-007",
                title="Empty or Placeholder AI Agent Configuration",
                category="hygiene",
                severity="low",
                points=1,
                location="CLAUDE.md / AGENTS.md",
                evidence=hygiene_res["empty_agent_config"],
                why_it_matters=template.why if template else "Empty agent configs waste prompt space without adding value.",
                suggested_fix=template.what if template else "Add actionable architecture guidance to agent config.",
                fix_example=template.example if template else "",
                fix_effort="XS",
                fix_template_id="FIX-HYG-AGENTCFG"
            ))

        # 4. External Security Tool Subprocesses
        tool_statuses = {
            "semgrep": self.semgrep.status,
            "gitleaks": self.gitleaks.status,
            "osv_scanner": self.osv.status
        }

        # Run Semgrep if available
        if self.semgrep.is_available():
            findings.extend(self.semgrep.run(repo_path))

        # Run Gitleaks if available
        if self.gitleaks.is_available():
            findings.extend(self.gitleaks.run(repo_path))

        # Run OSV-Scanner if available
        if self.osv.is_available():
            findings.extend(self.osv.run(repo_path))

        return RepoAnalysisResult(
            findings=findings,
            files_analyzed=total_files,
            total_files=total_files,
            tool_statuses=tool_statuses
        )
