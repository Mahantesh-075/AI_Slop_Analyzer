import pytest
from pathlib import Path
from engine.repo.hygiene_detector import HygieneDetector
from config.settings import settings


class TestHygieneDetector:
    """Test suite for repository hygiene and commit analysis."""

    def test_hygiene_flags_missing_files_and_secrets(self):
        bad_repo_path = settings.BASE_DIR / "fixtures" / "bad_repo"
        detector = HygieneDetector(bad_repo_path)
        res = detector.scan_hygiene()

        assert res["missing_readme"] is True
        assert res["missing_license"] is True
        assert res["missing_gitignore"] is True
        assert res["missing_ci"] is True

        assert len(res["generic_commits"]) >= 2
        assert len(res["secrets_in_history"]) >= 1

        # Check secret redaction in history
        for sec in res["secrets_in_history"]:
            assert "sk_l***xy" in sec["evidence"]
            assert "FAKE00000000" not in sec["evidence"]
