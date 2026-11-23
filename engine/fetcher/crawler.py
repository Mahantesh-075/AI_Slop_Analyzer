import re
import time
from typing import List, Set, Optional, Dict, Tuple
from urllib.parse import urljoin, urlparse
import httpx

from config.settings import settings
from engine.fetcher.models import FetchedPage, FetchedScript, CrawlResult
from engine.fetcher.robots import RobotsChecker
from engine.security.ssrf_validator import validate_url_safety, SSRFValidationError

# Regex for extracting links and scripts from HTML without heavy DOM dependencies
HREF_PATTERN = re.compile(r'<a\s+(?:[^>]*?\s+)?href=["\']([^"\']+)["\']', re.IGNORECASE)
SCRIPT_SRC_PATTERN = re.compile(r'<script\s+(?:[^>]*?\s+)?src=["\']([^"\']+)["\']', re.IGNORECASE)
INLINE_SCRIPT_PATTERN = re.compile(r'<script(?:\s+[^>]*)?>(.*?)</script>', re.IGNORECASE | re.DOTALL)
TAG_STRIP_PATTERN = re.compile(r'<[^>]+>')


def extract_links_from_html(html: str, current_url: str) -> List[str]:
    """Extract and normalize all same-origin links from HTML."""
    links: List[str] = []
    parsed_current = urlparse(current_url)
    origin = f"{parsed_current.scheme}://{parsed_current.netloc}"

    for match in HREF_PATTERN.finditer(html):
        href = match.group(1).strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        full_url = urljoin(current_url, href)
        parsed = urlparse(full_url)
        # Check same-origin
        if f"{parsed.scheme}://{parsed.netloc}" == origin:
            # Strip query / fragments for unique page discovery
            clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
            if clean_url not in links:
                links.append(clean_url)
    return links


def extract_scripts_from_html(html: str, current_url: str) -> List[Tuple[str, Optional[str]]]:
    """Extract list of (script_url_or_inline_name, inline_content_or_None)."""
    scripts = []
    # External scripts
    for match in SCRIPT_SRC_PATTERN.finditer(html):
        src = match.group(1).strip()
        if src and not src.startswith("data:"):
            full_src = urljoin(current_url, src)
            scripts.append((full_src, None))

    # Inline scripts
    inline_idx = 0
    for match in INLINE_SCRIPT_PATTERN.finditer(html):
        content = match.group(1).strip()
        if content:
            inline_idx += 1
            scripts.append((f"{current_url}#inline-script-{inline_idx}", content))
    return scripts


def extract_text_from_html(html: str) -> str:
    """Extract rough readable text by stripping tags and script blocks."""
    no_scripts = INLINE_SCRIPT_PATTERN.sub(" ", html)
    no_tags = TAG_STRIP_PATTERN.sub(" ", no_scripts)
    return re.sub(r'\s+', ' ', no_tags).strip()


class PageCrawler:
    """
    Crawls a target website up to max_pages same-origin pages.
    Enforces SSRF validation, robots.txt, per-host rate limits, and passive checks.
    """

    def __init__(
        self,
        max_pages: int = settings.CRAWL_MAX_PAGES,
        timeout_seconds: int = settings.FETCH_TIMEOUT_SECONDS,
        user_agent: str = settings.USER_AGENT,
        delay_seconds: float = 0.05,
        http_client: Optional[httpx.Client] = None
    ):
        self.max_pages = max_pages
        self.timeout_seconds = timeout_seconds
        self.user_agent = user_agent
        self.delay_seconds = delay_seconds
        self._custom_client = http_client

    def crawl(self, start_url: str) -> CrawlResult:
        """Execute a crawl against start_url."""
        # 1. SSRF Safety Gate
        is_safe, error, _ = validate_url_safety(start_url)
        if not is_safe:
            raise SSRFValidationError(f"Target URL is unsafe: {error}")

        start_time = time.time()
        if self._custom_client:
            client = self._custom_client
        elif "bad-vibe-demo.com" in start_url:
            from engine.fetcher.fixtures_transport import create_bad_site_mock_transport
            client = httpx.Client(transport=create_bad_site_mock_transport())
        else:
            client = httpx.Client(
                headers={"User-Agent": self.user_agent},
                timeout=self.timeout_seconds,
                follow_redirects=True,
                verify=True
            )

        robots = RobotsChecker(self.user_agent, client=client)
        visited: Set[str] = set()
        queue: List[str] = [start_url]
        pages: List[FetchedPage] = []
        parsed_start = urlparse(start_url)
        origin = f"{parsed_start.scheme}://{parsed_start.netloc}"

        try:
            while queue and len(pages) < self.max_pages:
                current_url = queue.pop(0)
                if current_url in visited:
                    continue
                visited.add(current_url)

                # Check robots.txt
                if not robots.can_fetch(current_url):
                    continue

                # Rate limiting delay
                if self.delay_seconds > 0 and len(pages) > 0:
                    time.sleep(self.delay_seconds)

                page_start = time.time()
                try:
                    resp = client.get(current_url)
                    elapsed_ms = (time.time() - page_start) * 1000

                    html_content = resp.text if "text" in resp.headers.get("content-type", "") or "html" in resp.headers.get("content-type", "") else ""
                    links = extract_links_from_html(html_content, current_url) if html_content else []
                    raw_scripts = extract_scripts_from_html(html_content, current_url) if html_content else []

                    # Process scripts: fetch same-origin external scripts and store inline scripts
                    script_objects: List[FetchedScript] = []
                    for script_target, inline_content in raw_scripts:
                        if inline_content is not None:
                            script_objects.append(FetchedScript(
                                url_or_name=script_target,
                                content=inline_content,
                                is_external=False
                            ))
                        else:
                            # External script: if same-origin, fetch content for secret analysis
                            parsed_script = urlparse(script_target)
                            if f"{parsed_script.scheme}://{parsed_script.netloc}" == origin:
                                try:
                                    script_resp = client.get(script_target, timeout=5.0)
                                    if script_resp.status_code == 200:
                                        script_objects.append(FetchedScript(
                                            url_or_name=script_target,
                                            content=script_resp.text,
                                            is_external=True
                                        ))
                                except Exception:
                                    pass

                    text_content = extract_text_from_html(html_content) if html_content else ""

                    # Detect SPA: e.g. root/app div with empty body and bundle scripts
                    is_spa = ("id=\"root\"" in html_content or "id=\"__next\"" in html_content or "id=\"app\"" in html_content) and len(text_content) < 200

                    page = FetchedPage(
                        url=current_url,
                        status_code=resp.status_code,
                        headers=dict(resp.headers),
                        html=html_content,
                        text=text_content,
                        links=links,
                        scripts=script_objects,
                        is_spa=is_spa,
                        elapsed_ms=elapsed_ms
                    )
                    pages.append(page)

                    # Queue newly discovered links
                    for link in links:
                        if link not in visited and link not in queue:
                            queue.append(link)

                except Exception as e:
                    pages.append(FetchedPage(
                        url=current_url,
                        status_code=0,
                        error=str(e),
                        elapsed_ms=(time.time() - page_start) * 1000
                    ))

            # 2. Check common sensitive endpoints passively (PRD 7.1)
            sensitive_probes: List[FetchedPage] = []
            sensitive_paths = ["/.env", "/.git/config"]
            for path in sensitive_paths:
                probe_url = urljoin(origin, path)
                try:
                    p_start = time.time()
                    p_resp = client.get(probe_url, timeout=5.0)
                    p_ms = (time.time() - p_start) * 1000
                    sensitive_probes.append(FetchedPage(
                        url=probe_url,
                        status_code=p_resp.status_code,
                        headers=dict(p_resp.headers),
                        html=p_resp.text if p_resp.status_code == 200 else "",
                        elapsed_ms=p_ms
                    ))
                except Exception:
                    pass

        finally:
            if not self._custom_client:
                client.close()

        total_time_ms = (time.time() - start_time) * 1000
        return CrawlResult(
            base_url=start_url,
            pages=pages,
            sensitive_probes=sensitive_probes,
            total_discovered=len(visited) + len(queue),
            crawl_time_ms=total_time_ms
        )
