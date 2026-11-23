import pytest
from engine.report_generator import ReportGenerator
from engine.scorer import Scorer, ScoreResult
from engine.evaluator import EvaluatedFinding


class TestReportGenerator:
    """Test suite ensuring report adheres to PRD Section 9 section ordering and constraints."""

    def test_report_sections_in_exact_order(self):
        generator = ReportGenerator()
        scorer = Scorer()

        finding = EvaluatedFinding(
            rule_id="SEC-007",
            title="Stripe Secret Key Exposed",
            category="security",
            severity="critical",
            points=15,
            location="https://demo.com/app.js:10",
            evidence="sk_l***xy",
            why_it_matters="Direct account compromise",
            suggested_fix="Relocate key to server",
            fix_example="process.env.STRIPE_KEY",
            fix_effort="S"
        )

        score_res = scorer.score([finding], pages_analyzed=5, total_pages_planned=5)
        report = generator.generate_report(
            target="https://demo.com",
            target_type="URL",
            score_result=score_res,
            findings=[finding],
            pages_analyzed=5,
            total_pages=5
        )

        # PRD Section 9 required sections in exact order:
        expected_section_headers = [
            "## 1. Executive Summary",
            "## 2. Category Score Breakdown",
            "## 3. Critical & High Findings",
            "## 4. Medium & Low Findings",
            "## 5. Waste Files & Bloat",
            "## 6. Code & Hallucination Findings",
            "## 7. Copy & UI Slop Examples",
            "## 8. Senior-Level Improvement Plan",
            "## 9. Pre-Launch Checklist (36-Point Vibe-Coding Survival Guide)",
            "## 10. Developer Learning & Standard UI Reference",
            "## 11. Methodology, Limits & Dispute Process",
        ]

        last_pos = -1
        for header in expected_section_headers:
            pos = report.find(header)
            assert pos != -1, f"Missing required section header: {header}"
            assert pos > last_pos, f"Section '{header}' is out of order in generated report!"
            last_pos = pos

        # Assert mandatory disclaimer (Hard Constraint 7)
        assert "not authorship" in report.lower()

        # Assert NameThatUI link is present
        assert "https://namethatui.com/" in report

        # Assert 36 checklist items are present
        assert "Item 36:" in report
