import urllib.robotparser
from urllib.parse import urlparse
from typing import Dict, Optional
import httpx


class RobotsChecker:
    """Checks robots.txt rules for an identifiable User-Agent."""

    def __init__(self, user_agent: str, client: Optional[httpx.Client] = None):
        self.user_agent = user_agent
        self._parsers: Dict[str, urllib.robotparser.RobotFileParser] = {}
        self._client = client

    def can_fetch(self, url: str) -> bool:
        """Return True if robots.txt permits crawling this URL, False otherwise."""
        try:
            parsed = urlparse(url)
            origin = f"{parsed.scheme}://{parsed.netloc}"

            if origin not in self._parsers:
                rp = urllib.robotparser.RobotFileParser()
                robots_url = f"{origin}/robots.txt"
                try:
                    if self._client:
                        resp = self._client.get(robots_url, timeout=5.0)
                        if resp.status_code == 200:
                            rp.parse(resp.text.splitlines())
                        else:
                            rp.allow_all = True
                    else:
                        rp.set_url(robots_url)
                        rp.read()
                except Exception:
                    # In passive security auditing, if robots.txt is unreachable, assume permitted
                    rp.allow_all = True
                self._parsers[origin] = rp

            parser = self._parsers[origin]
            return parser.can_fetch(self.user_agent, url)
        except Exception:
            return True
