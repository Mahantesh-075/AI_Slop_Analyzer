from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class FetchedScript:
    url_or_name: str
    content: str
    is_external: bool = False


@dataclass
class FetchedPage:
    url: str
    status_code: int
    headers: Dict[str, str] = field(default_factory=dict)
    html: str = ""
    text: str = ""
    links: List[str] = field(default_factory=list)
    scripts: List[FetchedScript] = field(default_factory=list)
    is_spa: bool = False
    elapsed_ms: float = 0.0
    error: Optional[str] = None


@dataclass
class CrawlResult:
    base_url: str
    pages: List[FetchedPage] = field(default_factory=list)
    sensitive_probes: List[FetchedPage] = field(default_factory=list)
    total_discovered: int = 0
    crawl_time_ms: float = 0.0
