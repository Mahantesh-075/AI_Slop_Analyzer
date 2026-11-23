import pytest
from pathlib import Path
from engine.repo.waste_detector import WasteDetector
from config.settings import settings


class TestWasteDetector:
    """Test suite for detecting waste files and unused dependencies."""

    def test_detect_stray_and_obsolete_files(self):
        bad_repo_path = settings.BASE_DIR / "fixtures" / "bad_repo"
        detector = WasteDetector(bad_repo_path)
        waste = detector.scan_waste_files()

        paths = [w["path"] for w in waste]
        types = [w["type"] for w in waste]

        assert "node_modules/" in paths
        assert "committed_node_modules" in types
        assert ".DS_Store" in paths
        assert "debug.log" in paths
        assert "backup.bak" in paths
        assert "test-old.js" in paths
        assert ".env" in paths

    def test_detect_unused_dependencies(self):
        bad_repo_path = settings.BASE_DIR / "fixtures" / "bad_repo"
        detector = WasteDetector(bad_repo_path)
        dependencies = {
            "lodash": "^4.17.21",
            "axios": "^1.6.0",
            "left-pad": "^1.3.0",
            "got": "^13.0.0"
        }
        unused = detector.scan_unused_dependencies(dependencies)
        assert "left-pad" in unused
        assert "got" in unused
        assert "lodash" not in unused
        assert "axios" not in unused
