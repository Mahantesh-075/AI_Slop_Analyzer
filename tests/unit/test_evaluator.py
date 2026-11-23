import pytest
from engine.fetcher.models import CrawlResult, FetchedPage, FetchedScript
from engine.evaluator import RuleEvaluator


class TestRuleEvaluator:
    """Test suite verifying detection and secret redaction across security rules."""

    def test_evaluate_exposed_env_and_git(self):
        evaluator = RuleEvaluator()

        crawl = CrawlResult(
            base_url="https://bad-site.com",
            pages=[
                FetchedPage(
                    url="https://bad-site.com",
                    status_code=200,
                    headers={"content-type": "text/html"}
                )
            ],
            sensitive_probes=[
                FetchedPage(
                    url="https://bad-site.com/.env",
                    status_code=200,
                    html="DATABASE_URL=postgres://user:pass@db:5432/app\nSECRET_KEY=123"
                ),
                FetchedPage(
                    url="https://bad-site.com/.git/config",
                    status_code=200,
                    html="[core]\nrepositoryformatversion = 0"
                )
            ]
        )

        findings = evaluator.evaluate_crawl(crawl)
        rule_ids = [f.rule_id for f in findings]
        assert "SEC-001" in rule_ids
        assert "SEC-002" in rule_ids

    def test_evaluate_missing_security_headers_and_cors(self):
        evaluator = RuleEvaluator()

        crawl = CrawlResult(
            base_url="https://insecure-site.com",
            pages=[
                FetchedPage(
                    url="https://insecure-site.com",
                    status_code=200,
                    headers={
                        "content-type": "text/html",
                        "access-control-allow-origin": "*"  # Wildcard CORS defect
                        # Missing: CSP, HSTS, X-Frame-Options, X-Content-Type-Options
                    }
                )
            ]
        )

        findings = evaluator.evaluate_crawl(crawl)
        rule_ids = [f.rule_id for f in findings]
        assert "SEC-003" in rule_ids  # Missing CSP
        assert "SEC-004" in rule_ids  # Missing HSTS
        assert "SEC-005" in rule_ids  # Missing X-Frame-Options
        assert "SEC-006" in rule_ids  # Missing X-Content-Type-Options
        assert "SEC-011" in rule_ids  # Wildcard CORS

    def test_evaluate_client_secrets_redaction(self):
        evaluator = RuleEvaluator()

        fake_stripe = "sk_live_" + "FAKE000000000000000000xy"
        raw_script = f"""
        const stripe = "{fake_stripe}";
        const aws = "AKIAIOSFODNN7EXAMPLE";
        const pat = "ghp_1234567890abcdefghijklmnopqrstuvwxyz";
        //# sourceMappingURL=app.js.map
        """

        crawl = CrawlResult(
            base_url="https://leaky-app.com",
            pages=[
                FetchedPage(
                    url="https://leaky-app.com",
                    status_code=200,
                    headers={"content-type": "text/html"},
                    scripts=[
                        FetchedScript(
                            url_or_name="https://leaky-app.com/bundle.js",
                            content=raw_script,
                            is_external=True
                        )
                    ]
                )
            ]
        )

        findings = evaluator.evaluate_crawl(crawl)
        rule_ids = [f.rule_id for f in findings]
        assert "SEC-007" in rule_ids  # Stripe key
        assert "SEC-009" in rule_ids  # AWS key
        assert "SEC-010" in rule_ids  # GitHub PAT
        assert "SEC-012" in rule_ids  # Source map

        # Assert no unredacted secret is present in any finding
        for f in findings:
            assert fake_stripe not in f.evidence
            assert "IOSFODNN" not in f.evidence
            assert "1234567890abcdef" not in f.evidence
