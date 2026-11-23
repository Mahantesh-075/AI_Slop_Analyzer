import pytest
from engine.ui.ui_detector import UIDetector


class TestUIRules:
    """Verifies that each UI rule has at least one positive and one negative test."""

    @pytest.fixture
    def detector(self):
        return UIDetector()

    # --- UI-001: Purple/Pink Gradient ---
    def test_ui_001_positive(self, detector):
        html = '<h1 class="text-transparent bg-clip-text bg-gradient-to-r from-purple-600 to-blue-500">Super AI App</h1>'
        findings = detector.scan_html(html, "hero.tsx")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-001" in rule_ids

    def test_ui_001_negative(self, detector):
        html = '<h1 class="text-3xl font-bold text-gray-900">PostgreSQL Schema Diff Tool</h1>'
        findings = detector.scan_html(html, "hero.tsx")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-001" not in rule_ids

    # --- UI-002: Emoji Navigation ---
    def test_ui_002_positive(self, detector):
        html = '<nav><a href="/">🏠 Home</a><a href="/launch">🚀 Products</a><a href="/stats">📊 Analytics</a></nav>'
        findings = detector.scan_html(html, "nav.tsx")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-002" in rule_ids

    def test_ui_002_negative(self, detector):
        html = '<nav><a href="/">Home</a><a href="/docs">Documentation</a><a href="/pricing">Pricing</a></nav>'
        findings = detector.scan_html(html, "nav.tsx")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-002" not in rule_ids

    # --- UI-003: Missing Image Alt Text ---
    def test_ui_003_positive(self, detector):
        html = '<div><img src="/dashboard.png" /><img src="/graph.png" alt="image" /></div>'
        findings = detector.scan_html(html, "features.html")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-003" in rule_ids

    def test_ui_003_negative(self, detector):
        html = '<div><img src="/dashboard.png" alt="Schema difference preview highlighting altered columns" /></div>'
        findings = detector.scan_html(html, "features.html")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-003" not in rule_ids

    # --- UI-004: Missing Safe-Area Inset ---
    def test_ui_004_positive(self, detector):
        html = '''
        <html>
        <head><meta name="viewport" content="width=device-width, initial-scale=1"></head>
        <body class="fixed top-0 left-0 w-full h-screen">
          <header class="fixed top-0 w-full">Navigation</header>
        </body>
        </html>
        '''
        findings = detector.scan_html(html, "index.html")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-004" in rule_ids

    def test_ui_004_negative(self, detector):
        html = '''
        <html>
        <head><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"></head>
        <body class="fixed top-0 left-0 w-full h-screen">
          <header class="fixed top-0 w-full">Navigation</header>
        </body>
        </html>
        '''
        findings = detector.scan_html(html, "index.html")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-004" not in rule_ids

    # --- UI-005: Glowing Background Blobs ---
    def test_ui_005_positive(self, detector):
        html = '<div class="absolute -top-40 -left-40 w-96 h-96 rounded-full filter blur-3xl opacity-20 bg-purple-500"></div>'
        findings = detector.scan_html(html, "hero.html")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-005" in rule_ids

    def test_ui_005_negative(self, detector):
        html = '<div class="border border-gray-200 rounded-lg p-6 bg-white">Standard Card Content</div>'
        findings = detector.scan_html(html, "hero.html")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-005" not in rule_ids

    # --- UI-006: Unsubstantiated Stat Banner ---
    def test_ui_006_positive(self, detector):
        html = '<div class="stat-banner"><h2>10,000+ Happy Customers</h2><p>Trusted by engineering teams worldwide</p></div>'
        findings = detector.scan_html(html, "stats.html")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-006" in rule_ids

    def test_ui_006_negative(self, detector):
        html = '<div class="release-info"><h2>Version 2.4.0 Released</h2><p>Published on November 2026</p></div>'
        findings = detector.scan_html(html, "stats.html")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-006" not in rule_ids

    # --- UI-007: Low Color Contrast ---
    def test_ui_007_positive(self, detector):
        html = '<p class="text-gray-300 bg-white">Light unreadable text</p>'
        findings = detector.scan_html(html, "card.tsx")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-007" in rule_ids

    def test_ui_007_negative(self, detector):
        html = '<p class="text-gray-900 bg-white">High contrast readable text</p>'
        findings = detector.scan_html(html, "card.tsx")
        rule_ids = [f.rule_id for f in findings]
        assert "UI-007" not in rule_ids
