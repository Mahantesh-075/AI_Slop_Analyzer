import pytest
from engine.scorer import Scorer, ScoreResult
from engine.evaluator import EvaluatedFinding


class TestScorer:
    """Test suite verifying PRD Section 8 scoring formulas, bands, and confidence."""

    def test_scorer_clean_project(self):
        scorer = Scorer()
        result = scorer.score(findings=[], pages_analyzed=10, total_pages_planned=10)

        assert result.overall_score == 0.0
        assert result.band == "Clean"
        assert result.confidence == "High"
        assert result.confidence_percentage == 100.0

    def test_scorer_band_boundaries(self):
        scorer = Scorer()

        # Test Band boundaries:
        # Clean: 0 - 24
        # Light slop: 25 - 49
        # Heavy slop: 50 - 74
        # Pure slop: 75 - 100

        def create_dummy_finding(points: int, category: str = "security"):
            return EvaluatedFinding(
                rule_id=f"TEST-{points}",
                title="Test defect",
                category=category,
                severity="critical" if points >= 15 else ("high" if points >= 8 else "medium"),
                points=points,
                location="file.js",
                evidence="redacted",
                why_it_matters="matters",
                suggested_fix="fix",
                fix_example="",
                fix_effort="S"
            )

        # Security max_points = 60, weight = 0.25
        # If security gets 60 pts -> sub_score = 100 -> weighted = 25.0
        res_25 = scorer.score([create_dummy_finding(60, "security")], pages_analyzed=10, total_pages_planned=10)
        assert res_25.overall_score == 25.0
        assert res_25.band == "Light slop"

        # Reliability max_points = 50, weight = 0.20
        # If security (60pts -> 25.0) + reliability (50pts -> 20.0) -> total = 45.0 (Light slop)
        res_45 = scorer.score([
            create_dummy_finding(60, "security"),
            create_dummy_finding(50, "reliability")
        ], pages_analyzed=10, total_pages_planned=10)
        assert res_45.overall_score == 45.0
        assert res_45.band == "Light slop"

        # Add cost_abuse (30pts -> 10.0) -> total = 55.0 (Heavy slop)
        res_55 = scorer.score([
            create_dummy_finding(60, "security"),
            create_dummy_finding(50, "reliability"),
            create_dummy_finding(30, "cost_abuse")
        ], pages_analyzed=10, total_pages_planned=10)
        assert res_55.overall_score == 55.0
        assert res_55.band == "Heavy slop"

        # Max out all categories -> 100.0 (Pure slop)
        all_max_findings = []
        for cat_key, cat_cfg in scorer.config.categories.items():
            all_max_findings.append(create_dummy_finding(cat_cfg.max_points, cat_key))
        res_100 = scorer.score(all_max_findings, pages_analyzed=10, total_pages_planned=10)
        assert res_100.overall_score == 100.0
        assert res_100.band == "Pure slop"

    def test_scorer_confidence_levels(self):
        scorer = Scorer()
        # High: >= 80%
        res_high = scorer.score([], pages_analyzed=8, total_pages_planned=10)
        assert res_high.confidence == "High"

        # Medium: 50% - 79%
        res_med = scorer.score([], pages_analyzed=6, total_pages_planned=10)
        assert res_med.confidence == "Medium"

        # Low: < 50%
        res_low = scorer.score([], pages_analyzed=4, total_pages_planned=10)
        assert res_low.confidence == "Low"
