import pytest
import httpx
from unittest.mock import patch

from engine.fetcher.crawler import (
    extract_links_from_html,
    extract_scripts_from_html,
    extract_text_from_html,
    PageCrawler
)
from engine.fetcher.models import CrawlResult


class TestCrawler:
    """Test suite for URL crawling and page analysis."""

    def test_extract_links_same_origin(self):
        html = """
        <html>
          <body>
            <a href="/about">About Us</a>
            <a href="https://example.com/contact">Contact</a>
            <a href="https://external.com/blog">External</a>
            <a href="#section">Fragment</a>
            <a href="mailto:test@example.com">Email</a>
          </body>
        </html>
        """
        links = extract_links_from_html(html, "https://example.com/home")
        assert "https://example.com/about" in links
        assert "https://example.com/contact" in links
        assert "https://external.com/blog" not in links
        assert len(links) == 2

    def test_extract_scripts(self):
        html = """
        <html>
          <head>
            <script src="/static/bundle.js"></script>
            <script src="https://cdn.example.com/lib.js"></script>
            <script>
              const inlineSecret = "test";
            </script>
          </head>
        </html>
        """
        scripts = extract_scripts_from_html(html, "https://example.com")
        assert len(scripts) == 3
        # First script is external
        assert scripts[0][0] == "https://example.com/static/bundle.js"
        assert scripts[0][1] is None
        # Third script is inline
        assert "inline-script-1" in scripts[2][0]
        assert "const inlineSecret" in scripts[2][1]

    def test_extract_text(self):
        html = """
        <html>
          <body>
            <h1>Main Title</h1>
            <script>const x = 10;</script>
            <p>Welcome to our <strong>clean</strong> site.</p>
          </body>
        </html>
        """
        text = extract_text_from_html(html)
        assert "Main Title" in text
        assert "Welcome to our clean site." in text
        assert "const x = 10;" not in text

    def test_crawler_respects_max_pages_limit(self):
        """Crawler stops queueing after max_pages limit is reached."""
        # Create a mock transport returning pages that link to each other
        def mock_handler(request: httpx.Request):
            return httpx.Response(
                200,
                text="""
                <html><body>
                  <a href="/page1">P1</a>
                  <a href="/page2">P2</a>
                  <a href="/page3">P3</a>
                  <a href="/page4">P4</a>
                  <a href="/page5">P5</a>
                </body></html>
                """,
                headers={"content-type": "text/html"}
            )

        mock_client = httpx.Client(transport=httpx.MockTransport(mock_handler))
        crawler = PageCrawler(max_pages=3, delay_seconds=0, http_client=mock_client)

        with patch("engine.fetcher.crawler.validate_url_safety", return_value=(True, None, ["104.16.132.229"])):
            result = crawler.crawl("https://example.com")
            assert len(result.pages) == 3
