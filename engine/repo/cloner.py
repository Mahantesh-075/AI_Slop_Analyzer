import os
import shutil
import tempfile
import logging
from pathlib import Path
from typing import Optional
from git import Repo
from config.settings import settings

logger = logging.getLogger(__name__)


class RepoSizeLimitError(Exception):
    """Raised when a repository exceeds the maximum permitted size limit."""
    pass


class ClonedRepository:
    """
    Safely clones a public Git repository into an isolated temporary directory.
    Enforces Hard Constraint 2: Never executes code from the target.
    Enforces size limits (<= 500 MB).
    Provides context manager cleanup.
    """

    def __init__(self, repo_target: str, max_mb: int = settings.REPO_MAX_MB):
        self.repo_target = repo_target.strip()
        self.max_mb = max_mb
        self.temp_dir: Optional[str] = None
        self.path: Optional[Path] = None
        self.is_local = False
        self.repo: Optional[Repo] = None

    def __enter__(self) -> "ClonedRepository":
        target_path = Path(self.repo_target)

        # Support local paths for testing, fixtures, and local directory analysis
        if target_path.exists() and target_path.is_dir():
            self.is_local = True
            self.path = target_path
            if (target_path / ".git").exists():
                self.repo = Repo(str(target_path))
            else:
                self.repo = None
            self._verify_size(self.path)
            return self

        # Remote git clone
        self.temp_dir = tempfile.mkdtemp(prefix="slop_repo_")
        self.path = Path(self.temp_dir)

        logger.info(f"Cloning remote repository {self.repo_target} into {self.temp_dir}...")
        try:
            # Clone with shallow history (depth=20) for speed, safety, and log analysis
            self.repo = Repo.clone_from(
                self.repo_target,
                self.temp_dir,
                depth=20,
                multi_options=["--single-branch"]
            )
            self._verify_size(self.path)
        except Exception as e:
            self.cleanup()
            raise e

        return self

    def _verify_size(self, repo_dir: Path):
        """Verify repository size on disk does not exceed maximum MB limit."""
        total_bytes = 0
        for root, dirs, files in os.walk(repo_dir):
            for f in files:
                fp = os.path.join(root, f)
                try:
                    total_bytes += os.path.getsize(fp)
                except OSError:
                    pass

        size_mb = total_bytes / (1024 * 1024)
        if size_mb > self.max_mb:
            raise RepoSizeLimitError(
                f"Repository size ({size_mb:.1f} MB) exceeds maximum allowed limit of {self.max_mb} MB."
            )

    def cleanup(self):
        """Safely remove the cloned temporary directory."""
        if not self.is_local and self.temp_dir and os.path.exists(self.temp_dir):
            # On Windows, git object files can be read-only; handle errors gracefully
            def handle_remove_readonly(func, path, exc):
                import stat
                os.chmod(path, stat.S_IWRITE)
                func(path)

            shutil.rmtree(self.temp_dir, onerror=handle_remove_readonly)
            self.temp_dir = None
            self.path = None

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
