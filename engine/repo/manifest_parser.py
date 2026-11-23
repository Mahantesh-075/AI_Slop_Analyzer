import json
from pathlib import Path
from typing import Dict, List, Set, Tuple


# Known duplicate/competing package classifications (PRD Section 7.8)
DUPLICATE_ECOSYSTEM_MAP = {
    "date_libraries": {
        "moment", "date-fns", "dayjs", "luxon"
    },
    "http_clients": {
        "axios", "got", "node-fetch", "superagent", "request"
    },
    "state_management": {
        "redux", "zustand", "mobx", "recoil", "jotai"
    },
    "python_http": {
        "requests", "httpx", "urllib3", "aiohttp"
    },
    "python_frameworks": {
        "flask", "fastapi", "django"
    }
}


class ManifestParser:
    """Parses dependency manifests to detect duplicate packages and outdated versions."""

    def __init__(self, repo_path: Path):
        self.repo_path = repo_path

    def inspect_dependencies(self) -> Tuple[Dict[str, str], List[Dict[str, str]]]:
        """
        Inspect dependencies across package.json and requirements.txt.
        Returns (all_dependencies_dict, list_of_duplicate_warnings).
        """
        all_deps: Dict[str, str] = {}
        duplicate_warnings: List[Dict[str, str]] = []

        # 1. Parse package.json
        package_json_path = self.repo_path / "package.json"
        if package_json_path.exists():
            try:
                with open(package_json_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                deps = data.get("dependencies", {})
                dev_deps = data.get("devDependencies", {})
                for k, v in {**deps, **dev_deps}.items():
                    all_deps[k.lower()] = v

                # Check duplicate groups
                found_names = set(all_deps.keys())
                for group_name, members in DUPLICATE_ECOSYSTEM_MAP.items():
                    matched = members.intersection(found_names)
                    if len(matched) > 1:
                        duplicate_warnings.append({
                            "group": group_name,
                            "packages": ", ".join(sorted(matched)),
                            "file": "package.json",
                            "message": f"Multiple packages installed for the same purpose ({group_name}): {', '.join(sorted(matched))}"
                        })
            except Exception:
                pass

        # 2. Parse requirements.txt
        req_path = self.repo_path / "requirements.txt"
        if req_path.exists():
            try:
                with open(req_path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                py_deps: Set[str] = set()
                for line in lines:
                    line = line.strip().split("#")[0]
                    if not line:
                        continue
                    # package==version or package>=version
                    pkg_name = line.split("==")[0].split(">=")[0].split("<=")[0].split("~=")[0].strip().lower()
                    if pkg_name:
                        py_deps.add(pkg_name)
                        all_deps[pkg_name] = line

                for group_name, members in DUPLICATE_ECOSYSTEM_MAP.items():
                    matched = members.intersection(py_deps)
                    if len(matched) > 1:
                        duplicate_warnings.append({
                            "group": group_name,
                            "packages": ", ".join(sorted(matched)),
                            "file": "requirements.txt",
                            "message": f"Multiple packages installed for the same purpose ({group_name}): {', '.join(sorted(matched))}"
                        })
            except Exception:
                pass

        return all_deps, duplicate_warnings
