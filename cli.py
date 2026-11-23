#!/usr/bin/env python3
"""
AI Slop Analyzer CLI & GitHub Action Runner
Traceable to PRD Section 11 (FR-11).
Fails CI builds when the overall AI Slop Score exceeds a configured threshold.
"""

import sys
import os
import argparse
import json
from pathlib import Path

# Ensure root directory is on pythonpath
sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine.runner import ScanExecutionEngine
from engine.sarif import generate_sarif_report


def main():
    parser = argparse.ArgumentParser(
        description="AI Slop Analyzer - Audit repositories and sites for AI slop, security leaks, and crash risks."
    )
    parser.add_argument(
        "--target",
        "-t",
        default=".",
        help="Target URL (https://...) or repository directory/path (default: current directory '.')"
    )
    parser.add_argument(
        "--target-type",
        choices=["url", "repo"],
        default=None,
        help="Target type: 'url' or 'repo'. If omitted, auto-detected from target string."
    )
    parser.add_argument(
        "--max-score",
        "--threshold",
        type=float,
        default=25.0,
        help="Maximum allowable AI Slop Score before failing build (default: 25.0 [Clean band])"
    )
    parser.add_argument(
        "--sarif-file",
        default="slop-report.sarif",
        help="Path where SARIF 2.1.0 report should be written (default: slop-report.sarif)"
    )
    parser.add_argument(
        "--report-file",
        default="slop-report.md",
        help="Path where Markdown report should be written (default: slop-report.md)"
    )
    parser.add_argument(
        "--fail-on-threshold",
        action="store_true",
        default=True,
        help="Exit with non-zero status code if score exceeds max-score (default: True)"
    )
    parser.add_argument(
        "--no-fail",
        dest="fail_on_threshold",
        action="store_false",
        help="Do not exit with failure even if score exceeds threshold"
    )
    parser.add_argument(
        "--consent",
        action="store_true",
        default=True,
        help="Confirm ownership or authorized permission to scan target"
    )

    args = parser.parse_args()

    # Determine target type
    target_type = args.target_type
    if not target_type:
        if args.target.startswith("https://") and not args.target.endswith(".git"):
            target_type = "url"
        else:
            target_type = "repo"

    print("=" * 60)
    print("  AI Slop Analyzer - CI Quality Gate")
    print(f"  Target: {args.target} ({target_type.upper()})")
    print(f"  Maximum Allowable Slop Score: {args.max_score}")
    print("=" * 60)

    engine = ScanExecutionEngine()

    try:
        if target_type == "url":
            score_res, findings, report_md, analyzed_count = engine.scan_url(args.target)
        else:
            score_res, findings, report_md, analyzed_count = engine.scan_repo(args.target)
    except Exception as exc:
        print(f"\n[ERROR] Scan execution failed: {exc}", file=sys.stderr)
        sys.exit(2)

    # 1. Output Markdown Report
    report_path = Path(args.report_file)
    report_path.write_text(report_md, encoding="utf-8")
    print(f"\n[OK] Markdown report written to: {report_path.resolve()}")

    # 2. Output SARIF 2.1.0 Report
    sarif_doc = generate_sarif_report(findings, args.target)
    sarif_path = Path(args.sarif_file)
    sarif_path.write_text(json.dumps(sarif_doc, indent=2), encoding="utf-8")
    print(f"[OK] SARIF 2.1.0 report written to: {sarif_path.resolve()}")

    # 3. Print Summary
    print("\n" + "-" * 60)
    print(f"  Overall AI Slop Score: {score_res.overall_score} / 100")
    print(f"  Classification Band:   {score_res.band}")
    print(f"  Audit Confidence:      {score_res.confidence}")
    print(f"  Total Findings:        {score_res.total_findings}")
    print("-" * 60)

    for i, issue in enumerate(score_res.top_issues, 1):
        print(f"  {i}. {issue}")

    # Set GitHub Actions output if running in GHA environment
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output and Path(github_output).exists():
        with open(github_output, "a", encoding="utf-8") as f:
            f.write(f"score={score_res.overall_score}\n")
            f.write(f"band={score_res.band}\n")
            f.write(f"confidence={score_res.confidence}\n")
            f.write(f"findings_count={score_res.total_findings}\n")
            f.write(f"sarif_file={sarif_path.resolve()}\n")
            f.write(f"report_file={report_path.resolve()}\n")

    # 4. Check Threshold Failure Gate
    if args.fail_on_threshold and score_res.overall_score > args.max_score:
        print(
            f"\n[FAIL] CI Gate Failure: Slop Score {score_res.overall_score} exceeds "
            f"configured threshold of {args.max_score} ({score_res.band}).",
            file=sys.stderr
        )
        sys.exit(1)
    else:
        print(
            f"\n[PASS] CI Gate Succeeded: Slop Score {score_res.overall_score} is within "
            f"acceptable threshold of {args.max_score}."
        )
        sys.exit(0)


if __name__ == "__main__":
    main()
