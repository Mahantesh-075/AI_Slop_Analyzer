import pytest
from pathlib import Path
from engine.repo.cloner import ClonedRepository, RepoSizeLimitError
from config.settings import settings


class TestRepoCloner:
    """Test suite for repository cloner and size limits."""

    def test_open_local_repo(self):
        bad_repo_path = settings.BASE_DIR / "fixtures" / "bad_repo"
        with ClonedRepository(str(bad_repo_path)) as repo:
            assert repo.path == bad_repo_path
            assert repo.is_local is True
            assert repo.repo is not None

    def test_size_limit_rejection(self):
        bad_repo_path = settings.BASE_DIR / "fixtures" / "bad_repo"
        # Set max_mb to 0.00001 to trigger limit
        with pytest.raises(RepoSizeLimitError):
            with ClonedRepository(str(bad_repo_path), max_mb=0.000001):
                pass
