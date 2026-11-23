import sys
import subprocess
from pathlib import Path
import pytest
from config.settings import settings


class TestCLIAndGitHubActionGate:
    """Verifies that the CLI runner executes correctly and enforces score thresholds."""

    def test_cli_human_sample_clean_passes_threshold(self, tmp_path):
        sarif_out = tmp_path / "test.sarif"
        report_out = tmp_path / "test.md"

        cmd = [
            sys.executable,
            "cli.py",
            "--target", "fixtures/human_sample",
            "--target-type", "repo",
            "--max-score", "25.0",
            "--sarif-file", str(sarif_out),
            "--report-file", str(report_out)
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(settings.BASE_DIR))

        assert result.returncode == 0, f"CLI should succeed on human sample! Output:\n{result.stdout}\n{result.stderr}"
        assert "[PASS]" in result.stdout
        assert sarif_out.exists(), "SARIF output file should be written"
        assert report_out.exists(), "Markdown report file should be written"

    def test_cli_fails_when_threshold_exceeded(self, tmp_path):
        # Set max-score to 0 so any findings trigger failure
        cmd = [
            sys.executable,
            "cli.py",
            "--target", "fixtures/bad_repo",
            "--target-type", "repo",
            "--max-score", "0.0",
            "--sarif-file", str(tmp_path / "bad.sarif"),
            "--report-file", str(tmp_path / "bad.md")
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(settings.BASE_DIR))

        assert result.returncode == 1, "CLI should return exit code 1 when threshold is exceeded"
        assert "[FAIL]" in result.stderr or "[FAIL]" in result.stdout

    def test_cli_no_fail_flag(self, tmp_path):
        cmd = [
            sys.executable,
            "cli.py",
            "--target", "fixtures/bad_repo",
            "--target-type", "repo",
            "--max-score", "0.0",
            "--no-fail",
            "--sarif-file", str(tmp_path / "bad.sarif"),
            "--report-file", str(tmp_path / "bad.md")
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(settings.BASE_DIR))
        assert result.returncode == 0, "CLI with --no-fail should exit with code 0 even if threshold exceeded"
