import pytest
from db.models.scan import Scan, ScanPage
from db.models.finding import Finding
from db.models.rule import RuleModel, FixTemplateModel


class TestDatabaseModels:
    """Test suite verifying SQLAlchemy models and persistence."""

    def test_create_scan_with_cascade(self, db_session):
        """Create a scan with associated pages and findings."""
        scan = Scan(
            target="https://example.com",
            target_type="url",
            status="queued",
            has_consent=True,
            pages_analyzed=0,
            total_pages=5
        )
        db_session.add(scan)
        db_session.commit()
        db_session.refresh(scan)

        assert scan.id is not None
        assert scan.has_consent is True

        # Add a finding
        finding = Finding(
            scan_id=scan.id,
            rule_id="SEC-001",
            category="security",
            severity="critical",
            location="https://example.com/bundle.js:42",
            evidence="sk_l***12",
            fix_template_id="FIX-SEC-001",
            why_it_matters="API key exposure allows unauthorized access."
        )
        # Add a page
        page = ScanPage(
            scan_id=scan.id,
            url="https://example.com",
            status_code=200,
            analyzed=True
        )

        db_session.add_all([finding, page])
        db_session.commit()

        # Query and assert relations
        db_session.refresh(scan)
        assert len(scan.findings) == 1
        assert len(scan.pages) == 1
        assert scan.findings[0].rule_id == "SEC-001"
        assert scan.pages[0].status_code == 200

    def test_rule_and_fix_template_models(self, db_session):
        """Persist rules and fix templates."""
        rule = RuleModel(
            id="SEC-001",
            title="Secret in client bundle",
            category="security",
            severity="critical",
            points=15,
            detector="secret_regex",
            version="1.0.0",
            enabled=True
        )
        fix = FixTemplateModel(
            id="FIX-SEC-001",
            title="Move secret to server environment",
            what="Relocate client-side API keys to backend server functions.",
            why="Prevents credential exfiltration and unauthorized account abuse.",
            example="process.env.OPENAI_API_KEY",
            effort="S"
        )
        db_session.add_all([rule, fix])
        db_session.commit()

        saved_rule = db_session.get(RuleModel, "SEC-001")
        assert saved_rule is not None
        assert saved_rule.points == 15

        saved_fix = db_session.get(FixTemplateModel, "FIX-SEC-001")
        assert saved_fix is not None
        assert saved_fix.effort == "S"
