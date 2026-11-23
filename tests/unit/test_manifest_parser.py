import pytest
from pathlib import Path
from engine.repo.manifest_parser import ManifestParser
from config.settings import settings


class TestManifestParser:
    """Test suite for dependency manifest parsing and duplicate detection."""

    def test_detect_duplicate_packages(self):
        bad_repo_path = settings.BASE_DIR / "fixtures" / "bad_repo"
        parser = ManifestParser(bad_repo_path)
        deps, warnings = parser.inspect_dependencies()

        assert "moment" in deps
        assert "date-fns" in deps
        assert "axios" in deps
        assert "got" in deps

        groups = [w["group"] for w in warnings]
        assert "date_libraries" in groups
        assert "http_clients" in groups

    def test_clean_repo_no_duplicates(self, tmp_path):
        clean_package_json = tmp_path / "package.json"
        clean_package_json.write_text("""{
          "dependencies": {
            "date-fns": "^3.0.0",
            "axios": "^1.6.0"
          }
        }""")
        parser = ManifestParser(tmp_path)
        deps, warnings = parser.inspect_dependencies()
        assert len(warnings) == 0
