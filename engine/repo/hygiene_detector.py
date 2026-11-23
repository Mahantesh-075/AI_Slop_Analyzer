import os
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from git import Repo
from engine.security.redactor import SECRET_PATTERNS, redact_secret_value


GENERIC_COMMIT_MESSAGES = {
    "fix", "fixes", "update", "updates", "asdf", "test", "wip", "commit", "changes",
    "more fixes", "work", "temp", "quick fix", "patch", "misc", "minor"
}


class HygieneDetector:
    """Analyzes repository hygiene: missing standard files, CI configuration, and commit quality."""

    def __init__(self, repo_path: Path, git_repo: Optional[Repo] = None):
        self.repo_path = repo_path
        self.repo = git_repo or (Repo(str(repo_path)) if (repo_path / ".git").exists() else None)

    def scan_hygiene(self) -> Dict[str, Any]:
        """Audit standard repo hygiene files and practices."""
        results = {
            "missing_readme": not any((self.repo_path / name).exists() for name in ["README.md", "README", "readme.md"]),
            "missing_license": not any((self.repo_path / name).exists() for name in ["LICENSE", "LICENSE.md", "LICENSE.txt", "license"]),
            "missing_gitignore": not (self.repo_path / ".gitignore").exists(),
            "missing_ci": not self._has_ci_config(),
            "generic_commits": [],
            "secrets_in_history": [],
            "empty_agent_config": self._check_empty_agent_config()
        }

        # Analyze commit log if git repo available
        if self.repo:
            try:
                commits = list(self.repo.iter_commits(max_count=20))
                generic_count = 0
                for c in commits:
                    msg = c.message.strip().lower()
                    if msg in GENERIC_COMMIT_MESSAGES or len(msg) < 4:
                        generic_count += 1
                        results["generic_commits"].append({
                            "hash": c.hexsha[:8],
                            "message": c.message.strip()
                        })

                    # Secret scanning in commit messages and commit diffs
                    for pat in SECRET_PATTERNS:
                        match = pat.search(c.message)
                        if match:
                            results["secrets_in_history"].append({
                                "hash": c.hexsha[:8],
                                "type": "commit_message",
                                "evidence": redact_secret_value(match.group(0))
                            })
            except Exception:
                pass

        return results

    def _has_ci_config(self) -> bool:
        """Check for presence of popular CI configuration files."""
        ci_paths = [
            self.repo_path / ".github" / "workflows",
            self.repo_path / ".gitlab-ci.yml",
            self.repo_path / ".circleci",
            self.repo_path / "bitbucket-pipelines.yml",
            self.repo_path / ".travis.yml"
        ]
        return any(p.exists() for p in ci_paths)

    def _check_empty_agent_config(self) -> Optional[str]:
        """Check for placeholder/empty CLAUDE.md or AGENTS.md."""
        for name in ["CLAUDE.md", "AGENTS.md", "agents.md"]:
            fp = self.repo_path / name
            if fp.exists():
                try:
                    content = fp.read_text(encoding="utf-8").strip()
                    if len(content) < 50:
                        return f"Found '{name}' with only placeholder or trivial content ({len(content)} chars)."
                except Exception:
                    pass
        return None
