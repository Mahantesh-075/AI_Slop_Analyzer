import os
import time
import tempfile
import pytest
from pathlib import Path

from engine.ui.ui_detector import UIDetector
from engine.copy.text_stats import compute_text_stats
from engine.copy.copy_detector import CopyDetector
from engine.security.redactor import redact_evidence_text, redact_secret_value
from engine.repo.analyzer import RepoAnalyzer
from engine.repo.waste_detector import WasteDetector


class TestPayloadStress:
    """Stress tests on parser scalability, memory limits, and catastrophic backtracking resilience."""

    def test_deeply_nested_html_stress(self):
        """Verify UIDetector gracefully handles 2,000 levels of nested tags without recursion errors."""
        open_tags = "<div><section><span>" * 600
        content = "<h1>Title</h1><p>Welcome to our platform</p>"
        close_tags = "</span></section></div>" * 600
        deep_html = f"<!DOCTYPE html><html><body>{open_tags}{content}{close_tags}</body></html>"

        detector = UIDetector()
        start = time.perf_counter()
        findings = detector.scan_html("https://example.com/deep", deep_html)
        duration = time.perf_counter() - start

        # Must execute swiftly (under 1 second) and without recursion depth failure
        assert duration < 1.0
        assert isinstance(findings, list)

    def test_massive_prose_copy_stress(self):
        """Verify CopyDetector and TextStats process 30,000+ words without ReDoS lockup."""
        base_paragraph = (
            "We are thrilled to delve into this revolutionary journey! "
            "In this fast-paced world, it is crucial to leverage seamless synergies — "
            "empowering visionary teams to redefine tomorrow. "
            "Furthermore, our robust paradigm shifts unlock unparalleled efficiencies. "
        )
        # Repeat 1,000 times = ~34,000 words
        massive_text = base_paragraph * 1000

        start = time.perf_counter()
        stats = compute_text_stats(massive_text)
        stats_duration = time.perf_counter() - start

        assert stats_duration < 3.0
        assert stats.word_count > 30000
        assert stats.em_dash_count == 1000

        copy_detector = CopyDetector()
        start = time.perf_counter()
        findings = copy_detector.scan_text(massive_text, location="terms.md")
        copy_duration = time.perf_counter() - start

        assert copy_duration < 3.0
        assert any(f.rule_id == "CPY-001" for f in findings)

    def test_secret_redactor_throughput_stress(self):
        """Verify redact_evidence_text handles a 20,000-line log with 500 embedded secrets swiftly and cleanly."""
        lines = []
        for i in range(500):
            lines.append(f"INFO 2026-11-23 Request id={i} processed normally.")
            lines.append(f"DEBUG Initializing Stripe sk_live_{'A'*24}{i%100:02d} for billing.")
            lines.append(f"DEBUG GitHub token ghp_{'B'*30}{i%100:02d} verified.")
            lines.append("INFO Completed batch sync.")

        giant_log = "\n".join(lines)
        start = time.perf_counter()
        redacted_text = redact_evidence_text(giant_log)
        duration = time.perf_counter() - start

        assert duration < 3.0
        # Zero unredacted live keys
        assert f"sk_live_{'A'*24}" not in redacted_text
        assert f"ghp_{'B'*30}" not in redacted_text
        assert "***" in redacted_text

    def test_massive_repo_filesystem_stress(self):
        """Verify RepoAnalyzer handles 1,000 files, deep hierarchies, and corrupted UTF-8 bytes."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create 10 subdirectories with 100 files each = 1,000 files
            for d_idx in range(10):
                subdir = tmppath / f"dir_{d_idx}" / f"sub_{d_idx}"
                subdir.mkdir(parents=True, exist_ok=True)
                for f_idx in range(100):
                    filepath = subdir / f"file_{f_idx}.js"
                    # Include some code patterns, empty catches, console logs
                    filepath.write_text(
                        "function handleData(x) { console.log(x); try { doProcess(); } catch (e) {} }\n",
                        encoding="utf-8"
                    )

            # Add corrupted binary files with non-UTF-8 bytes and null bytes
            corrupt_file = tmppath / "corrupt_data.bin"
            corrupt_file.write_bytes(b"\x00\xff\xfe\xca\xfe\xba\xbe\x80\x81\x82")

            # Add stray waste files
            (tmppath / ".DS_Store").write_bytes(b"\x00\x00\x00\x01Bud1\x00")
            (tmppath / "app_backup.bak").write_text("backup code", encoding="utf-8")
            (tmppath / "debug.log").write_text("error log", encoding="utf-8")

            # Run analysis
            start = time.perf_counter()
            analyzer = RepoAnalyzer()
            result = analyzer.analyze(tmppath)
            duration = time.perf_counter() - start

            assert duration < 10.0
            assert result.total_files >= 1000
            assert len(result.findings) > 0
            # Ensure stray files were identified
            rule_ids = {f.rule_id for f in result.findings}
            assert "WST-002" in rule_ids or "WST-003" in rule_ids
