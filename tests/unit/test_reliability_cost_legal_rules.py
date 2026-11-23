import pytest
from engine.evaluator import RuleEvaluator
from engine.fetcher.models import CrawlResult, FetchedPage


class TestReliabilityCostLegalRules:
    """Verifies that Reliability, Cost & Abuse, and Legal rules trigger and do not trigger appropriately."""

    @pytest.fixture
    def evaluator(self):
        return RuleEvaluator()

    # --- LEG-001 & LEG-002: Missing Privacy Policy & Terms of Service ---
    def test_legal_missing_policies_positive(self, evaluator):
        crawl = CrawlResult(
            base_url="https://example.com",
            pages=[
                FetchedPage(
                    url="https://example.com",
                    status_code=200,
                    html="<html><body><h1>No policies here</h1></body></html>",
                    links=["https://example.com/about"]
                )
            ]
        )
        findings = evaluator.evaluate_crawl(crawl)
        rule_ids = {f.rule_id for f in findings}
        assert "LEG-001" in rule_ids
        assert "LEG-002" in rule_ids

    def test_legal_policies_present_negative(self, evaluator):
        crawl = CrawlResult(
            base_url="https://example.com",
            pages=[
                FetchedPage(
                    url="https://example.com",
                    status_code=200,
                    html="<html><body><footer><a href='/privacy'>Privacy Policy</a><a href='/terms'>Terms of Service</a></footer></body></html>",
                    links=["https://example.com/privacy", "https://example.com/terms"]
                )
            ]
        )
        findings = evaluator.evaluate_crawl(crawl)
        rule_ids = {f.rule_id for f in findings}
        assert "LEG-001" not in rule_ids
        assert "LEG-002" not in rule_ids

    # --- LEG-003: Cookie Banner with Trackers ---
    def test_legal_cookie_banner_missing_positive(self, evaluator):
        crawl = CrawlResult(
            base_url="https://example.com",
            pages=[
                FetchedPage(
                    url="https://example.com",
                    status_code=200,
                    html='<html><head><script src="https://www.googletagmanager.com/gtag/js"></script></head><body>Privacy Policy Terms</body></html>',
                    links=["https://example.com/privacy", "https://example.com/terms"]
                )
            ]
        )
        findings = evaluator.evaluate_crawl(crawl)
        rule_ids = {f.rule_id for f in findings}
        assert "LEG-003" in rule_ids

    def test_legal_cookie_banner_present_negative(self, evaluator):
        crawl = CrawlResult(
            base_url="https://example.com",
            pages=[
                FetchedPage(
                    url="https://example.com",
                    status_code=200,
                    html='<html><head><script src="https://www.googletagmanager.com/gtag/js"></script></head><body><div id="cookie-banner">Accept Cookies</div><a href="/privacy">Privacy</a><a href="/terms">Terms</a></body></html>',
                    links=["https://example.com/privacy", "https://example.com/terms"]
                )
            ]
        )
        findings = evaluator.evaluate_crawl(crawl)
        rule_ids = {f.rule_id for f in findings}
        assert "LEG-003" not in rule_ids

    # --- LEG-004: Manipulative Urgency / Fake Countdown Timer ---
    def test_legal_fake_timer_positive(self, evaluator):
        crawl = CrawlResult(
            base_url="https://example.com",
            pages=[
                FetchedPage(
                    url="https://example.com",
                    status_code=200,
                    html='<html><body><div class="banner">Sale ends in: 00:14:59! Buy now!</div><a href="/privacy">Privacy</a><a href="/terms">Terms</a></body></html>',
                    links=["https://example.com/privacy", "https://example.com/terms"]
                )
            ]
        )
        findings = evaluator.evaluate_crawl(crawl)
        rule_ids = {f.rule_id for f in findings}
        assert "LEG-004" in rule_ids

    def test_legal_fake_timer_negative(self, evaluator):
        crawl = CrawlResult(
            base_url="https://example.com",
            pages=[
                FetchedPage(
                    url="https://example.com",
                    status_code=200,
                    html='<html><body><div>Standard pricing plans.</div><a href="/privacy">Privacy</a><a href="/terms">Terms</a></body></html>',
                    links=["https://example.com/privacy", "https://example.com/terms"]
                )
            ]
        )
        findings = evaluator.evaluate_crawl(crawl)
        rule_ids = {f.rule_id for f in findings}
        assert "LEG-004" not in rule_ids
