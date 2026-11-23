import os
import re
from pathlib import Path
from typing import List, Dict, Set


STRAY_FILE_PATTERNS = [
    re.compile(r'^\.DS_Store$', re.IGNORECASE),
    re.compile(r'^thumbs\.db$', re.IGNORECASE),
    re.compile(r'.*\.bak$', re.IGNORECASE),
    re.compile(r'.*\.tmp$', re.IGNORECASE),
    re.compile(r'.*\.swp$', re.IGNORECASE),
    re.compile(r'.*\.log$', re.IGNORECASE),
    re.compile(r'^(test-old|old-test|app-copy|copy-of-).*', re.IGNORECASE),
    re.compile(r'^\.env(\.local|\.dev|\.prod)?$', re.IGNORECASE),
]


class WasteDetector:
    """Detects waste files, stray artifacts, and unused dependencies."""

    def __init__(self, repo_path: Path):
        self.repo_path = repo_path

    def scan_waste_files(self) -> List[Dict[str, str]]:
        """Walks repository tree and identifies stray and obsolete files."""
        waste_items: List[Dict[str, str]] = []

        # Check committed node_modules
        node_modules_dir = self.repo_path / "node_modules"
        if node_modules_dir.exists() and node_modules_dir.is_dir():
            waste_items.append({
                "type": "committed_node_modules",
                "path": "node_modules/",
                "reason": "Committed node_modules directory bloats repository size and slows down clone/build pipelines."
            })

        for root, dirs, files in os.walk(self.repo_path):
            # Ignore .git internals
            if ".git" in root.split(os.sep):
                continue
            # Also don't recurse deep into node_modules if already flagged
            if "node_modules" in root.split(os.sep):
                continue

            for f in files:
                rel_path = os.path.relpath(os.path.join(root, f), self.repo_path).replace("\\", "/")
                for pat in STRAY_FILE_PATTERNS:
                    if pat.match(f):
                        waste_items.append({
                            "type": "stray_file",
                            "path": rel_path,
                            "reason": f"Stray file '{f}' should be removed and added to .gitignore."
                        })
                        break

        return waste_items

    def scan_unused_dependencies(self, dependencies: Dict[str, str]) -> List[str]:
        """Scans code files to detect declared dependencies that are never imported."""
        if not dependencies:
            return []

        # Collect all import/require statements across codebase
        source_exts = {".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".py"}
        imported_tokens: Set[str] = set()

        import_regex = re.compile(r'(?:import\s+(?:.*?from\s+)?[\'"]([^\'"]+)[\'"]|require\([\'"]([^\'"]+)[\'"]\))')

        for root, dirs, files in os.walk(self.repo_path):
            if any(p in root.split(os.sep) for p in [".git", "node_modules", "dist", "build"]):
                continue

            for f in files:
                ext = Path(f).suffix.lower()
                if ext in source_exts:
                    fp = os.path.join(root, f)
                    try:
                        with open(fp, "r", encoding="utf-8", errors="ignore") as src_f:
                            content = src_f.read()
                            for m in import_regex.finditer(content):
                                target = m.group(1) or m.group(2)
                                if target:
                                    # Normalize scoped or submodule packages: e.g. @chakra-ui/react -> @chakra-ui/react, lodash/get -> lodash
                                    parts = target.split("/")
                                    pkg = parts[0] if not target.startswith("@") else f"{parts[0]}/{parts[1]}" if len(parts) > 1 else parts[0]
                                    imported_tokens.add(pkg.lower())
                    except Exception:
                        pass

        unused = []
        for dep in dependencies.keys():
            # Skip build tooling and types that aren't imported in code
            if dep.startswith(("@types/", "typescript", "eslint", "prettier", "nodemon", "tailwindcss", "postcss")):
                continue
            if dep.lower() not in imported_tokens:
                unused.append(dep)

        return unused
