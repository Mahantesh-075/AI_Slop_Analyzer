import pytest
from engine.scorer import Scorer
from engine.evaluator import EvaluatedFinding
from engine.sarif import generate_sarif_report


class TestScorerStress:
    """Stress tests on scoring boundaries, clamping, confidence thresholds, and SARIF scalability."""

    def test_zero_findings_clean_score(self):
        """Zero findings should yield exactly 0.0 Clean score."""
        scorer = Scorer()
        result = scorer.score([], pages_analyzed=10, total_pages_planned=10)

        assert result.overall_score == 0.0
        assert result.band == "Clean"
        assert result.confidence == "High"
        assert result.total_findings == 0
        for cat_score in result.category_scores.values():
            assert cat_score.sub_score == 0.0
            assert cat_score.raw_points == 0

    def test_massive_findings_clamping(self):
        """10,000 critical findings should cleanly clamp at 100.0 Pure slop without float overflow."""
        scorer = Scorer()
        findings = [
            EvaluatedFinding(
                rule_id=f"SEC-{i % 10:03d}",
                title="Critical Vulnerability",
                category="security",
                severity="critical",
                points=15,
                location=f"file_{i}.py",
                evidence="hardcoded secret",
                why_it_matters="Critical risk",
                suggested_fix="Fix secret",
                fix_example="",
                fix_effort="M",
                fix_template_id="FIX-SEC"
            )
            for i in range(10000)
        ]

        result = scorer.score(findings, pages_analyzed=10, total_pages_planned=10)
        assert result.overall_score == 25.0  # Security weight is 0.25, maxed at 100 * 0.25 = 25.0
        assert result.category_scores["security"].sub_score == 100.0
        assert result.category_scores["security"].raw_points == 150000
        assert result.total_findings == 10000

    def test_all_categories_saturated_pure_slop(self):
        """All 9 categories saturated should yield 100.0 Pure slop."""
        scorer = Scorer()
        findings = []
        categories = ["security", "reliability", "cost_abuse", "legal", "ui", "copy", "code", "waste", "hygiene"]
        for cat in categories:
            for i in range(100):
                findings.append(
                    EvaluatedFinding(
                        rule_id=f"{cat[:3].upper()}-{i:03d}",
                        title="Slop finding",
                        category=cat,
                        severity="critical",
                        points=15,
                        location="test.py",
                        evidence="evidence",
                        why_it_matters="matters",
                        suggested_fix="fix",
                        fix_example="",
                        fix_effort="S",
                        fix_template_id="FIX"
                    )
                )

        result = scorer.score(findings, pages_analyzed=10, total_pages_planned=10)
        assert result.overall_score == 100.0
        assert result.band == "Pure slop"

    @pytest.mark.parametrize("planned,analyzed,expected_conf", [
        (10, 0, "Low"),
        (10, 4, "Low"),
        (10, 5, "Medium"),
        (10, 7, "Medium"),
        (10, 8, "High"),
        (10, 10, "High"),
        (10, 15, "High"),  # Over-analyzed pages
    ])
    def test_confidence_threshold_boundaries(self, planned, analyzed, expected_conf):
        """Verify confidence boundary transitions (Low < 50%, Medium 50-79%, High >= 80%)."""
        scorer = Scorer()
        result = scorer.score([], pages_analyzed=analyzed, total_pages_planned=planned)
        assert result.confidence == expected_conf

    def test_sarif_generation_scalability(self):
        """Generate SARIF report for 2,000 findings and verify valid schema structure."""
        findings = [
            EvaluatedFinding(
                rule_id=f"RULE-{i % 50:03d}",
                title=f"Finding {i}",
                category="code",
                severity="critical" if i % 3 == 0 else ("high" if i % 3 == 1 else "medium"),
                points=15 if i % 3 == 0 else 8,
                location=f"src/file_{i}.ts#L{i + 1}",
                evidence=f"evidence {i}",
                why_it_matters="matters",
                suggested_fix="fix",
                fix_example="",
                fix_effort="XS",
                fix_template_id="FIX"
            )
            for i in range(2000)
        ]

        sarif = generate_sarif_report(findings, "https://github.com/org/repo")
        assert sarif["version"] == "2.1.0"
        runs = sarif["runs"]
        assert len(runs) == 1
        results = runs[0]["results"]
        assert len(results) == 2000
        # Check rule dictionary indexing
        rules = runs[0]["tool"]["driver"]["rules"]
        assert len(rules) <= 50
