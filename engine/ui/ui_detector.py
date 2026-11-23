import re
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import List, Optional, Tuple, Dict


@dataclass
class UIFinding:
    rule_id: str
    title: str
    severity: str
    points: int
    location: str
    evidence: str
    suggested_fix: str
    why_it_matters: str
    fix_example: str
    fix_effort: str
    fix_template_id: str


class _LightweightHTMLParser(HTMLParser):
    """Zero-dependency HTML parser extracting navigation text, images, and meta tags."""

    def __init__(self):
        super().__init__()
        self.nav_texts: List[str] = []
        self.images: List[Tuple[str, Optional[str]]] = []  # (src, alt)
        self.viewport_content: Optional[str] = None
        self._in_nav = False
        self._current_nav_chunks: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]):
        attr_dict: Dict[str, str] = {k.lower(): (v or "") for k, v in attrs}
        tag_lower = tag.lower()

        if tag_lower in ("nav", "header"):
            self._in_nav = True
            self._current_nav_chunks = []
        elif tag_lower == "img":
            src = attr_dict.get("src", "image")
            # If alt key is present in attributes, store its value; else None
            alt = attr_dict.get("alt") if any(k.lower() == "alt" for k, _ in attrs) else None
            self.images.append((src, alt))
        elif tag_lower == "meta" and attr_dict.get("name", "").lower() == "viewport":
            self.viewport_content = attr_dict.get("content", "")

    def handle_endtag(self, tag: str):
        if tag.lower() in ("nav", "header"):
            self._in_nav = False
            if self._current_nav_chunks:
                self.nav_texts.append(" ".join(self._current_nav_chunks))
                self._current_nav_chunks = []

    def handle_data(self, data: str):
        if self._in_nav:
            self._current_nav_chunks.append(data)


class UIDetector:
    """
    Detects UI and visual slop patterns across HTML DOM, Tailwind classes, and CSS stylesheets.
    Traceable to PRD Section 7.5.
    """

    # Emoji Unicode range pattern
    EMOJI_REGEX = re.compile(
        r"[\U0001F300-\U0001F6FF\U0001F900-\U0001F9FF\U00002702-\U000027B0\U0001F680-\U0001F6C0]"
    )

    # Purple/pink gradient patterns (Tailwind and raw CSS)
    GRADIENT_PATTERNS = [
        re.compile(r"from-purple-[3-7]00\s+to-blue-[4-7]00", re.IGNORECASE),
        re.compile(r"from-indigo-[3-7]00\s+to-purple-[4-7]00", re.IGNORECASE),
        re.compile(r"from-pink-[4-7]00\s+to-purple-[4-7]00", re.IGNORECASE),
        re.compile(r"linear-gradient\([^)]*(?:#8b5cf6|#a855f7|#7c3aed|#c084fc)[^)]*(?:#3b82f6|#60a5fa|#ec4899)[^)]*\)", re.IGNORECASE),
        re.compile(r"text-transparent\s+bg-clip-text\s+bg-gradient-to-[a-z]+", re.IGNORECASE),
    ]

    # Inaccessible low-contrast Tailwind combinations
    LOW_CONTRAST_PATTERNS = [
        re.compile(r"(?:text-gray-[23]00|text-zinc-[23]00|text-slate-[23]00)\s+bg-white", re.IGNORECASE),
        re.compile(r"(?:text-gray-400|text-zinc-400|text-slate-400)\s+bg-gray-100", re.IGNORECASE),
        re.compile(r"color:\s*#(?:ccc|ddd|eee);\s*background(?:-color)?:\s*#(?:fff|fafafa)", re.IGNORECASE),
    ]

    # Glowing background blur blob patterns
    BLOB_PATTERNS = [
        re.compile(r"class=[\"'][^\"']*blur-(?:2|3)xl[^\"']*rounded-full[^\"']*[\"']", re.IGNORECASE),
        re.compile(r"class=[\"'][^\"']*rounded-full[^\"']*blur-(?:2|3)xl[^\"']*[\"']", re.IGNORECASE),
        re.compile(r"filter\s+blur-\[(?:100|120|150)px\]", re.IGNORECASE),
    ]

    # Unsubstantiated round number claims
    STAT_BANNER_PATTERNS = [
        re.compile(r"\b(?:10,000\+|100k\+|500\+|99\.9%|1m\+|1,000,000\+)\s+(?:happy\s+customers|users|active\s+users|companies|developers|teams)\b", re.IGNORECASE),
    ]

    def scan_html(self, html_content: str, location: str) -> List[UIFinding]:
        """
        Inspects HTML document or JSX/template markup for visual slop patterns.
        """
        if not html_content or len(html_content.strip()) < 20:
            return []

        findings: List[UIFinding] = []
        parser = _LightweightHTMLParser()
        try:
            parser.feed(html_content)
        except Exception:
            pass  # Fallback gracefully if malformed HTML

        # 1. Purple/Pink Gradient Hero and Text (UI-001)
        for pattern in self.GRADIENT_PATTERNS:
            match = pattern.search(html_content)
            if match:
                findings.append(UIFinding(
                    rule_id="UI-001",
                    title="Purple-to-Blue / Pink Gradient Hero and Text",
                    severity="medium",
                    points=4,
                    location=location,
                    evidence=f"Gradient style detected: '{match.group(0)}'",
                    suggested_fix="Define a cohesive 2-color brand palette from design tokens with solid, high-contrast headings.",
                    why_it_matters="Generic purple-to-blue or pink gradient text is the most prominent aesthetic marker of uncustomized AI templates.",
                    fix_example="Replace 'bg-gradient-to-r from-purple-600 to-blue-500 bg-clip-text text-transparent' with solid 'text-gray-900 dark:text-white'.",
                    fix_effort="XS",
                    fix_template_id="FIX-UI-GRADIENT"
                ))
                break

        # 2. Emoji Used as Primary Navigation Icons (UI-002)
        for nav_text in parser.nav_texts:
            emoji_matches = self.EMOJI_REGEX.findall(nav_text)
            if len(emoji_matches) >= 2:
                findings.append(UIFinding(
                    rule_id="UI-002",
                    title="Emoji Used as Primary Navigation Icons",
                    severity="low",
                    points=1,
                    location=f"{location} (<nav>)",
                    evidence=f"Found emoji navigation icons: {' '.join(emoji_matches[:5])}",
                    suggested_fix="Replace emoji icons with consistent, accessible SVG icon sets (e.g. Lucide, Heroicons) with appropriate aria-labels.",
                    why_it_matters="Emoji render inconsistently across operating systems and lack professional visual polish.",
                    fix_example="Replace '<a href=\"/settings\">⚙️ Settings</a>' with Lucide icon '<Settings aria-hidden=\"true\" /> <span>Settings</span>'.",
                    fix_effort="XS",
                    fix_template_id="FIX-UI-EMOJI-NAV"
                ))
                break

        # 3. Missing Image Alt Text (UI-003)
        unlabeled_imgs = []
        for src, alt in parser.images:
            if alt is None:
                unlabeled_imgs.append(src)
            elif alt.strip().lower() in ("", "image", "photo", "placeholder", "pic"):
                unlabeled_imgs.append(f"{src} (alt='{alt}')")

        if unlabeled_imgs:
            findings.append(UIFinding(
                rule_id="UI-003",
                title="Missing or Generic Image Alt Text",
                severity="medium",
                points=4,
                location=location,
                evidence=f"{len(unlabeled_imgs)} image(s) missing descriptive alt text: {', '.join(unlabeled_imgs[:3])}",
                suggested_fix="Add concise, descriptive alt text to all informational images; mark decorative images with alt=\"\".",
                why_it_matters="Missing alt attributes break accessibility for screen readers and violate WCAG 2.1 Success Criterion 1.1.1.",
                fix_example="<img src=\"/dashboard.png\" alt=\"Analytics dashboard showing monthly recurring revenue graph\" />",
                fix_effort="S",
                fix_template_id="FIX-UI-ALT-TEXT"
            ))

        # 4. Missing Mobile Safe-Area Inset Handling (UI-004)
        if parser.viewport_content:
            if "viewport-fit=cover" not in parser.viewport_content and ("fixed" in html_content or "h-screen" in html_content):
                findings.append(UIFinding(
                    rule_id="UI-004",
                    title="Missing Mobile Safe-Area Inset Handling",
                    severity="low",
                    points=1,
                    location=location,
                    evidence=f"Viewport meta lacks 'viewport-fit=cover': '{parser.viewport_content}'",
                    suggested_fix="Include viewport-fit=cover and apply padding: env(safe-area-inset-top|bottom) to avoid notched screen clipping.",
                    why_it_matters="Modern mobile devices with home bars and sensor notches clip full-bleed fixed headers and bottom navigation bars.",
                    fix_example="<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\" />",
                    fix_effort="XS",
                    fix_template_id="FIX-UI-SAFE-AREA"
                ))

        # 5. Glowing Background Blobs and Pill Badges (UI-005)
        for pattern in self.BLOB_PATTERNS:
            match = pattern.search(html_content)
            if match:
                findings.append(UIFinding(
                    rule_id="UI-005",
                    title="Glowing Background Blobs and Unanchored Pill Badges",
                    severity="low",
                    points=1,
                    location=location,
                    evidence=f"Glowing blur element detected: '{match.group(0)}'",
                    suggested_fix="Replace diffuse blur blobs with structured layout dividers, clear white space, or subtle 1px border cards.",
                    why_it_matters="Overused ambient blur blobs are a clichéd design trope that causes GPU rendering lag on mobile devices.",
                    fix_example="Remove 'rounded-full filter blur-3xl opacity-20' background layers.",
                    fix_effort="XS",
                    fix_template_id="FIX-UI-GLOWING-BLOBS"
                ))
                break

        # 6. Unsubstantiated Round-Number Stat Banner (UI-006)
        for pattern in self.STAT_BANNER_PATTERNS:
            match = pattern.search(html_content)
            if match:
                findings.append(UIFinding(
                    rule_id="UI-006",
                    title="Unsubstantiated Round-Number Stat Banner",
                    severity="medium",
                    points=4,
                    location=location,
                    evidence=f"Unverified stat claim: '{match.group(0)}'",
                    suggested_fix="Replace round claims with verified metrics, customer quotes, or remove the unverified banner.",
                    why_it_matters="Generic round-number vanity metrics ('10,000+ Happy Customers') appear fabricated and undermine credibility.",
                    fix_example="Replace '10,000+ Customers' with real testimonials or case study links.",
                    fix_effort="S",
                    fix_template_id="FIX-UI-STAT-BANNER"
                ))
                break

        # 7. Low Color Contrast (UI-007)
        for pattern in self.LOW_CONTRAST_PATTERNS:
            match = pattern.search(html_content)
            if match:
                findings.append(UIFinding(
                    rule_id="UI-007",
                    title="Low Color Contrast / Inaccessible Text",
                    severity="medium",
                    points=4,
                    location=location,
                    evidence=f"Low contrast style detected: '{match.group(0)}'",
                    suggested_fix="Ensure text meets WCAG AA contrast ratio of at least 4.5:1 against its background (3:1 for large text).",
                    why_it_matters="Faint gray text on white backgrounds fails basic readability and WCAG AA accessibility standards.",
                    fix_example="Change 'text-gray-300 bg-white' to 'text-gray-700 bg-white'.",
                    fix_effort="XS",
                    fix_template_id="FIX-UI-CONTRAST"
                ))
                break

        return findings
