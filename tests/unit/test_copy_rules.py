import pytest
from engine.copy.copy_detector import CopyDetector
from engine.copy.text_stats import compute_text_stats


class TestCopyRules:
    """Verifies that each copy rule has at least one positive and one negative test."""

    @pytest.fixture
    def detector(self):
        return CopyDetector()

    # --- CPY-001: AI-Favored Vocabulary ---
    def test_cpy_001_positive(self, detector):
        text = "Let us delve into this tapestry to unlock the power of seamless workflow automation."
        findings = detector.scan_text(text, "hero.tsx")
        rule_ids = [f.rule_id for f in findings]
        assert "CPY-001" in rule_ids
        finding = next(f for f in findings if f.rule_id == "CPY-001")
        assert "delve" in finding.evidence or "tapestry" in finding.evidence

    def test_cpy_001_negative(self, detector):
        text = "SyncPipe compares database schemas and prints deterministic SQL migration scripts."
        findings = detector.scan_text(text, "docs.md")
        rule_ids = [f.rule_id for f in findings]
        assert "CPY-001" not in rule_ids

    # --- CPY-002: Chatbot Leftovers ---
    def test_cpy_002_positive(self, detector):
        text = "Certainly! Here is a breakdown of how the authentication middleware operates. I hope this helps!"
        findings = detector.scan_text(text, "api-docs.md")
        rule_ids = [f.rule_id for f in findings]
        assert "CPY-002" in rule_ids
        finding = next(f for f in findings if f.rule_id == "CPY-002")
        assert "Certainly!" in finding.evidence or "breakdown" in finding.evidence

    def test_cpy_002_negative(self, detector):
        text = "The authentication middleware validates incoming bearer tokens against the public key."
        findings = detector.scan_text(text, "api-docs.md")
        rule_ids = [f.rule_id for f in findings]
        assert "CPY-002" not in rule_ids

    # --- CPY-003: Placeholder Content ---
    def test_cpy_003_positive(self, detector):
        text = "Welcome to our platform. Lorem ipsum dolor sit amet, your text here. Contact John Doe at example.com."
        findings = detector.scan_text(text, "landing.html")
        rule_ids = [f.rule_id for f in findings]
        assert "CPY-003" in rule_ids
        finding = next(f for f in findings if f.rule_id == "CPY-003")
        assert "Lorem ipsum" in finding.evidence or "John Doe" in finding.evidence

    def test_cpy_003_negative(self, detector):
        text = "Contact our engineering support team at support@syncpipe.dev for enterprise inquiries."
        findings = detector.scan_text(text, "contact.html")
        rule_ids = [f.rule_id for f in findings]
        assert "CPY-003" not in rule_ids

    # --- CPY-004: Em Dash Density ---
    def test_cpy_004_positive(self, detector):
        # High density of em dashes across sentences
        text = (
            "Our data platform — designed for speed — handles ingest — reliably and securely — "
            "while processing events — at enterprise scale — without lock contention."
        )
        findings = detector.scan_text(text, "about.md")
        rule_ids = [f.rule_id for f in findings]
        assert "CPY-004" in rule_ids

    def test_cpy_004_negative(self, detector):
        text = (
            "Our data platform handles ingest reliably. It processes events at scale without lock contention. "
            "You can configure buffer sizes in the TOML settings file."
        )
        findings = detector.scan_text(text, "about.md")
        rule_ids = [f.rule_id for f in findings]
        assert "CPY-004" not in rule_ids

    # --- CPY-005: Low Burstiness (Monotonous Sentence Rhythm) ---
    def test_cpy_005_positive(self, detector):
        # 6 sentences with almost identical length (10 words each), causing low CV
        text = (
            "The system reads input records from the designated source queue. "
            "The system validates schema fields against the expected type definition. "
            "The system writes clean payloads into the persistent storage bucket. "
            "The system notifies connected clients using the standard websocket channel. "
            "The system logs summary metrics into the centralized monitoring cluster. "
            "The system updates cluster state across all active worker nodes."
        )
        stats = compute_text_stats(text)
        assert stats.burstiness < 0.20
        findings = detector.scan_text(text, "overview.md")
        rule_ids = [f.rule_id for f in findings]
        assert "CPY-005" in rule_ids

    def test_cpy_005_negative(self, detector):
        # Varied sentence lengths: punchy mixed with long descriptive
        text = (
            "Build faster. "
            "SyncPipe inspects table foreign keys, indexes, and unique constraints across multiple PostgreSQL clusters without downtime. "
            "No migrations required. "
            "Simply pass connection strings to generate a dry-run SQL diff in milliseconds. "
            "It works."
        )
        stats = compute_text_stats(text)
        assert stats.burstiness > 0.40
        findings = detector.scan_text(text, "overview.md")
        rule_ids = [f.rule_id for f in findings]
        assert "CPY-005" not in rule_ids

    # --- CPY-006: Significance Inflation ---
    def test_cpy_006_positive(self, detector):
        text = "This is a pivotal moment revolutionizing data engineering into an unprecedented transformation."
        findings = detector.scan_text(text, "hero.html")
        rule_ids = [f.rule_id for f in findings]
        assert "CPY-006" in rule_ids

    def test_cpy_006_negative(self, detector):
        text = "SyncPipe checks foreign key constraints before applying ALTER TABLE statements."
        findings = detector.scan_text(text, "hero.html")
        rule_ids = [f.rule_id for f in findings]
        assert "CPY-006" not in rule_ids
