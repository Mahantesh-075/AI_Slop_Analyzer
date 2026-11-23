from pathlib import Path
import pytest
from engine.repo.analyzer import RepoAnalyzer
from engine.scorer import Scorer
from config.settings import settings


class TestHumanSampleFairness:
    """
    Mandatory Phase 4 constraint:
    At least one human-written sample project that MUST NOT be flagged as Heavy slop
    (must score in Clean or Light slop, score < 50).
    """

    def test_human_sample_not_flagged_as_heavy_slop(self):
        human_sample_path = settings.BASE_DIR / "fixtures" / "human_sample"
        assert human_sample_path.exists(), "human_sample fixture directory must exist"

        analyzer = RepoAnalyzer()
        result = analyzer.analyze(human_sample_path)

        scorer = Scorer()
        score_res = scorer.score(
            findings=result.findings,
            pages_analyzed=result.files_analyzed,
            total_pages_planned=result.total_files
        )

        # Assert score is firmly in Clean or Light slop (score < 50)
        # Never Heavy slop (50-74) or Pure slop (75-100)
        assert score_res.overall_score < 50.0, (
            f"Human sample falsely flagged as slop! Score was {score_res.overall_score} ({score_res.band})"
        )
        assert score_res.band in ("Clean", "Light slop"), (
            f"Expected Clean or Light slop band, got: {score_res.band}"
        )

        # In fact, the human sample has clean code, hygiene, license, privacy, terms
        # Its copy and UI should have 0 slop findings
        copy_findings = [f for f in result.findings if f.category == "copy"]
        ui_findings = [f for f in result.findings if f.category == "ui"]
        assert len(copy_findings) == 0, f"False positive copy findings on human sample: {copy_findings}"
        assert len(ui_findings) == 0, f"False positive UI findings on human sample: {ui_findings}"
