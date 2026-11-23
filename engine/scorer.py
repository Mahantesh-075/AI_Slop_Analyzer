from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

from config.settings import settings
from engine.config_loader import ScoringConfig, load_scoring_config
from engine.evaluator import EvaluatedFinding


class CategoryScore(BaseModel):
    category: str
    name: str
    weight: float
    max_points: int
    raw_points: int
    sub_score: float  # 0 to 100
    weighted_score: float
    finding_count: int


class ScoreResult(BaseModel):
    overall_score: float  # 0 to 100
    band: str             # Clean, Light slop, Heavy slop, Pure slop
    band_meaning: str
    confidence: str       # High, Medium, Low
    confidence_percentage: float
    category_scores: Dict[str, CategoryScore]
    top_issues: List[str]
    total_findings: int
    findings_by_severity: Dict[str, int]


class Scorer:
    """Computes AI Slop Score and category breakdowns adhering strictly to PRD Section 8."""

    def __init__(self, scoring_config: Optional[ScoringConfig] = None):
        self.config = scoring_config or load_scoring_config(settings.CONFIG_DIR / "scoring.yaml")

    def score(
        self,
        findings: List[EvaluatedFinding],
        pages_analyzed: int,
        total_pages_planned: int = 1
    ) -> ScoreResult:
        # Group findings by category
        cat_findings: Dict[str, List[EvaluatedFinding]] = {cat: [] for cat in self.config.categories}
        findings_by_sev = {"critical": 0, "high": 0, "medium": 0, "low": 0}

        for f in findings:
            cat_key = f.category.lower()
            if cat_key in cat_findings:
                cat_findings[cat_key].append(f)
            sev_key = f.severity.lower()
            if sev_key in findings_by_sev:
                findings_by_sev[sev_key] += 1

        category_scores: Dict[str, CategoryScore] = {}
        total_weighted_score = 0.0

        for cat_key, cat_cfg in self.config.categories.items():
            cat_list = cat_findings.get(cat_key, [])
            raw_points = sum(f.points for f in cat_list)

            # Sub-score formula from PRD Sec 8.1:
            # Sub-score = min(100, (raw_points / max_points) * 100)
            sub_score = min(100.0, (raw_points / cat_cfg.max_points) * 100.0) if cat_cfg.max_points > 0 else 0.0
            weighted_score = sub_score * cat_cfg.weight
            total_weighted_score += weighted_score

            category_scores[cat_key] = CategoryScore(
                category=cat_key,
                name=cat_cfg.name,
                weight=cat_cfg.weight,
                max_points=cat_cfg.max_points,
                raw_points=raw_points,
                sub_score=round(sub_score, 1),
                weighted_score=round(weighted_score, 1),
                finding_count=len(cat_list)
            )

        overall_score = round(min(100.0, max(0.0, total_weighted_score)), 1)

        # Band Assignment (PRD Sec 8.2)
        band_name = "Clean"
        band_meaning = "Mostly human-crafted and production-ready."
        for band in self.config.bands:
            if band.min <= overall_score <= band.max:
                band_name = band.name
                band_meaning = band.meaning
                break

        # Confidence Calculation (PRD Sec 8.3 & Prompt)
        # High >= 80%, Medium 50-79%, Low < 50%
        analyzed_ratio = (pages_analyzed / total_pages_planned) if total_pages_planned > 0 else 1.0
        analyzed_ratio = min(1.0, max(0.0, analyzed_ratio))
        conf_pct = round(analyzed_ratio * 100, 1)

        if analyzed_ratio >= self.config.confidence.high_threshold:
            confidence = "High"
        elif analyzed_ratio >= self.config.confidence.medium_threshold:
            confidence = "Medium"
        else:
            confidence = "Low"

        # Top 3 issues (highest severity first)
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        sorted_findings = sorted(findings, key=lambda f: severity_order.get(f.severity.lower(), 4))
        top_issues = [f.title for f in sorted_findings[:3]]
        if not top_issues:
            top_issues = ["No critical or high slop defects detected across analyzed scope."]

        return ScoreResult(
            overall_score=overall_score,
            band=band_name,
            band_meaning=band_meaning,
            confidence=confidence,
            confidence_percentage=conf_pct,
            category_scores=category_scores,
            top_issues=top_issues,
            total_findings=len(findings),
            findings_by_severity=findings_by_sev
        )
