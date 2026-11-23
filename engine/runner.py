import logging
from typing import Tuple, List, Optional
import httpx

from engine.fetcher.crawler import PageCrawler
from engine.evaluator import RuleEvaluator, EvaluatedFinding
from engine.scorer import Scorer, ScoreResult
from engine.report_generator import ReportGenerator

logger = logging.getLogger(__name__)


class ScanExecutionEngine:
    """Orchestrates end-to-end scanning: crawling, rule evaluation, scoring, and report generation."""

    def __init__(self, http_client: Optional[httpx.Client] = None):
        self.crawler = PageCrawler(http_client=http_client)
        self.evaluator = RuleEvaluator()
        self.scorer = Scorer()
        self.report_generator = ReportGenerator()

    def scan_url(self, target_url: str) -> Tuple[ScoreResult, List[EvaluatedFinding], str, int]:
        """
        Execute passive website scan.
        Returns (score_result, findings, report_markdown, pages_analyzed).
        """
        logger.info(f"Starting passive crawl for target: {target_url}")
        crawl_result = self.crawler.crawl(target_url)

        logger.info(f"Crawl completed. {len(crawl_result.pages)} pages fetched. Running rule evaluation...")
        findings = self.evaluator.evaluate_crawl(crawl_result)

        logger.info(f"Rule evaluation produced {len(findings)} findings. Computing score...")
        score_result = self.scorer.score(
            findings=findings,
            pages_analyzed=len(crawl_result.pages),
            total_pages_planned=max(1, len(crawl_result.pages))
        )

        logger.info(f"Score computed: {score_result.overall_score} ({score_result.band}). Generating report...")
        report_md = self.report_generator.generate_report(
            target=target_url,
            target_type="URL",
            score_result=score_result,
            findings=findings,
            pages_analyzed=len(crawl_result.pages),
            total_pages=max(1, len(crawl_result.pages))
        )

        return score_result, findings, report_md, len(crawl_result.pages)
