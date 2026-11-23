import logging
from typing import Tuple, List, Optional
import httpx

from engine.fetcher.crawler import PageCrawler
from engine.evaluator import RuleEvaluator, EvaluatedFinding
from engine.scorer import Scorer, ScoreResult
from engine.report_generator import ReportGenerator
from engine.repo.cloner import ClonedRepository
from engine.repo.analyzer import RepoAnalyzer

logger = logging.getLogger(__name__)


class ScanExecutionEngine:
    """Orchestrates end-to-end scanning: crawling, repo analysis, rule evaluation, scoring, and report generation."""

    def __init__(self, http_client: Optional[httpx.Client] = None):
        self.crawler = PageCrawler(http_client=http_client)
        self.evaluator = RuleEvaluator()
        self.scorer = Scorer()
        self.report_generator = ReportGenerator()
        self.repo_analyzer = RepoAnalyzer(evaluator=self.evaluator)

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

    def scan_repo(self, repo_target: str) -> Tuple[ScoreResult, List[EvaluatedFinding], str, int]:
        """
        Execute repository scan on a cloned repository.
        Returns (score_result, findings, report_markdown, files_analyzed).
        """
        logger.info(f"Starting repository clone & analysis for target: {repo_target}")
        with ClonedRepository(repo_target) as cloned_repo:
            repo_res = self.repo_analyzer.analyze(cloned_repo.path)

            score_result = self.scorer.score(
                findings=repo_res.findings,
                pages_analyzed=repo_res.files_analyzed,
                total_pages_planned=max(1, repo_res.total_files)
            )

            report_md = self.report_generator.generate_report(
                target=repo_target,
                target_type="REPO",
                score_result=score_result,
                findings=repo_res.findings,
                pages_analyzed=repo_res.files_analyzed,
                total_pages=max(1, repo_res.total_files),
                tool_statuses=repo_res.tool_statuses
            )

            return score_result, repo_res.findings, report_md, repo_res.files_analyzed
