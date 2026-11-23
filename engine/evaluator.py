import re
import yaml
from pathlib import Path
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from config.settings import settings
from engine.fetcher.models import CrawlResult, FetchedPage
from engine.security.redactor import redact_secret_value, redact_evidence_text
from rules.schema import RuleDefinition
from fix_templates.schema import FixTemplateDefinition
from engine.copy.copy_detector import CopyDetector
from engine.ui.ui_detector import UIDetector


class EvaluatedFinding(BaseModel):
    rule_id: str
    title: str
    category: str
    severity: str
    points: int
    location: str
    evidence: str
    why_it_matters: str
    suggested_fix: str
    fix_example: str
    fix_effort: str
    fix_template_id: Optional[str] = None


class RuleEvaluator:
    """Evaluates YAML rules, UI patterns, and copy stats against crawl results, producing findings."""

    def __init__(self, rules_dir: Path = settings.RULES_DIR, fix_templates_dir: Path = settings.FIX_TEMPLATES_DIR):
        self.rules_dir = rules_dir
        self.fix_templates_dir = fix_templates_dir
        self.rules: List[RuleDefinition] = []
        self.fix_templates: Dict[str, FixTemplateDefinition] = {}
        self.copy_detector = CopyDetector()
        self.ui_detector = UIDetector()
        self.load_rules_and_templates()

    def load_rules_and_templates(self):
        """Load and validate all YAML rules and fix templates."""
        self.rules.clear()
        self.fix_templates.clear()

        # Load fix templates
        if self.fix_templates_dir.exists():
            for t_file in self.fix_templates_dir.glob("*.yaml"):
                with open(t_file, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
                    for item in data.get("templates", []):
                        template = FixTemplateDefinition(**item)
                        self.fix_templates[template.id] = template

        # Load rules
        if self.rules_dir.exists():
            for r_file in self.rules_dir.glob("*.yaml"):
                with open(r_file, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
                    for item in data.get("rules", []):
                        rule = RuleDefinition(**item)
                        if rule.enabled:
                            self.rules.append(rule)

    def evaluate_crawl(self, crawl: CrawlResult) -> List[EvaluatedFinding]:
        """Run all active rules against the crawled pages and sensitive probes."""
        findings: List[EvaluatedFinding] = []
        seen_findings = set()

        def add_finding(finding: EvaluatedFinding):
            key = (finding.rule_id, finding.location, finding.evidence[:40])
            if key not in seen_findings:
                seen_findings.add(key)
                findings.append(finding)

        # 1. Run YAML rules (file_presence, header_check, secret_regex, text_pattern)
        for rule in self.rules:
            # 1a. file_presence detector (for /.env, /.git/config, etc.)
            if rule.detector == "file_presence":
                target_path = rule.config.get("path") if rule.config else None
                indicators = rule.config.get("indicators", []) if rule.config else []
                for probe in crawl.sensitive_probes:
                    if target_path and probe.url.endswith(target_path) and probe.status_code == 200:
                        matched = any(ind in probe.html for ind in indicators) if indicators else True
                        if matched:
                            snippet = probe.html[:150].strip()
                            add_finding(self._create_finding(rule, probe.url, snippet))

            # 1b. header_check detector (CSP, HSTS, X-Frame-Options, CORS, etc.)
            elif rule.detector == "header_check":
                header_name = rule.config.get("header", "").lower() if rule.config else ""
                disallowed_val = rule.config.get("disallowed_value") if rule.config else None

                checked_origins: set = set()
                for page in crawl.pages:
                    if page.status_code != 200 or page.url in checked_origins:
                        continue
                    checked_origins.add(page.url)

                    headers = {k.lower(): v for k, v in page.headers.items()}
                    if disallowed_val is not None:
                        actual_val = headers.get(header_name, "")
                        if actual_val.strip() == disallowed_val:
                            add_finding(self._create_finding(
                                rule,
                                page.url,
                                f"{header_name}: {actual_val}"
                            ))
                    else:
                        if header_name not in headers:
                            add_finding(self._create_finding(
                                rule,
                                page.url,
                                f"Missing '{header_name}' header in HTTP response"
                            ))

            # 1c. secret_regex & script text_pattern detectors
            elif rule.detector in ("secret_regex", "text_pattern") and rule.category == "security":
                pattern_str = rule.pattern
                if not pattern_str:
                    continue
                regex = re.compile(pattern_str)

                inspected_scripts: set = set()
                for page in crawl.pages:
                    for script in page.scripts:
                        if script.url_or_name in inspected_scripts or not script.content:
                            continue
                        inspected_scripts.add(script.url_or_name)

                        claim_indicator = rule.config.get("claim_indicator") if rule.config else None
                        for match in regex.finditer(script.content):
                            matched_text = match.group(0)
                            if claim_indicator and claim_indicator not in matched_text:
                                continue

                            start = max(0, match.start() - 20)
                            end = min(len(script.content), match.end() + 20)
                            snippet = script.content[start:end]
                            redacted_snippet = redact_evidence_text(snippet)

                            add_finding(self._create_finding(
                                rule,
                                script.url_or_name,
                                redacted_snippet
                            ))
                            break

        # 2. UI and Visual Slop checks on crawled pages
        for page in crawl.pages:
            if page.html:
                ui_results = self.ui_detector.scan_html(page.html, page.url)
                for u in ui_results:
                    template = self.fix_templates.get(u.fix_template_id)
                    add_finding(EvaluatedFinding(
                        rule_id=u.rule_id,
                        title=u.title,
                        category="ui",
                        severity=u.severity,
                        points=u.points,
                        location=u.location,
                        evidence=u.evidence,
                        why_it_matters=template.why if template else u.why_it_matters,
                        suggested_fix=template.what if template else u.suggested_fix,
                        fix_example=template.example if template else u.fix_example,
                        fix_effort=template.effort if template else u.fix_effort,
                        fix_template_id=u.fix_template_id
                    ))

        # 3. Copy and Writing Slop checks on crawled pages
        for page in crawl.pages:
            text_to_scan = page.text or ""
            if text_to_scan:
                copy_results = self.copy_detector.scan_text(text_to_scan, page.url)
                for c in copy_results:
                    template = self.fix_templates.get(c.fix_template_id)
                    add_finding(EvaluatedFinding(
                        rule_id=c.rule_id,
                        title=c.title,
                        category="copy",
                        severity=c.severity,
                        points=c.points,
                        location=c.location,
                        evidence=c.evidence,
                        why_it_matters=template.why if template else c.why_it_matters,
                        suggested_fix=template.what if template else c.suggested_fix,
                        fix_example=template.example if template else c.fix_example,
                        fix_effort=template.effort if template else c.fix_effort,
                        fix_template_id=c.fix_template_id
                    ))

        # 4. Legal & Store Readiness Checks across crawl
        if crawl.pages:
            all_html = " ".join(p.html for p in crawl.pages).lower()
            all_links = " ".join(l.lower() for p in crawl.pages for l in p.links)

            # 4a. Privacy Policy (LEG-001)
            has_privacy = any(k in all_links or k in all_html for k in ["/privacy", "privacy-policy", "privacy policy"])
            if not has_privacy:
                template = self.fix_templates.get("FIX-LEG-PRIVACY")
                add_finding(EvaluatedFinding(
                    rule_id="LEG-001",
                    title="Missing Privacy Policy",
                    category="legal",
                    severity="high",
                    points=8,
                    location=crawl.base_url,
                    evidence="No link to Privacy Policy found across crawled navigation or footer.",
                    why_it_matters=template.why if template else "Operating without a privacy policy violates GDPR, CCPA, and App Store review requirements.",
                    suggested_fix=template.what if template else "Draft a clear Privacy Policy detailing data collection, sub-processors, and user rights, and link it in the footer.",
                    fix_example=template.example if template else "Create /privacy page linking data processing, retention periods, and contact details.",
                    fix_effort=template.effort if template else "S",
                    fix_template_id="FIX-LEG-PRIVACY"
                ))

            # 4b. Terms of Service (LEG-002)
            has_terms = any(k in all_links or k in all_html for k in ["/terms", "terms-of-service", "terms of service", "terms & conditions"])
            if not has_terms:
                template = self.fix_templates.get("FIX-LEG-TERMS")
                add_finding(EvaluatedFinding(
                    rule_id="LEG-002",
                    title="Missing Terms of Service",
                    category="legal",
                    severity="high",
                    points=8,
                    location=crawl.base_url,
                    evidence="No link to Terms of Service found across crawled navigation or footer.",
                    why_it_matters=template.why if template else "Clear terms protect your project from liability and are required by payment processors like Stripe.",
                    suggested_fix=template.what if template else "Add a Terms of Service page establishing acceptable use, billing rules, and dispute resolution.",
                    fix_example=template.example if template else "Link Terms of Service in signup flow with mandatory acceptance checkbox.",
                    fix_effort=template.effort if template else "S",
                    fix_template_id="FIX-LEG-TERMS"
                ))

            # 4c. Cookie banner check (LEG-003)
            has_trackers = any(t in all_html for t in ["google-analytics.com", "googletagmanager.com", "posthog", "segment.com", "fbevents.js"])
            has_cookie_banner = any(cb in all_html for cb in ["cookie-banner", "cookie-consent", "klaro", "cookieyes", "cookie_consent", "accept cookies"])
            if has_trackers and not has_cookie_banner:
                template = self.fix_templates.get("FIX-LEG-COOKIE-BANNER")
                add_finding(EvaluatedFinding(
                    rule_id="LEG-003",
                    title="Missing Cookie Consent Banner with Active Tracking",
                    category="legal",
                    severity="medium",
                    points=4,
                    location=crawl.base_url,
                    evidence="Analytics tracking scripts loaded without active cookie consent banner mechanism.",
                    why_it_matters=template.why if template else "Loading analytics trackers without consent violates EU ePrivacy and GDPR rules.",
                    suggested_fix=template.what if template else "Block non-essential tracking cookies until explicit user consent is granted.",
                    fix_example=template.example if template else "Install a consent manager (e.g. Klaro, CookieYes) that gates gtag() / posthog.init().",
                    fix_effort=template.effort if template else "S",
                    fix_template_id="FIX-LEG-COOKIE-BANNER"
                ))

            # 4d. Fake countdown timer (LEG-004)
            if re.search(r"sale ends in:\s*00:\d{2}:\d{2}|data-countdown", all_html, re.IGNORECASE):
                template = self.fix_templates.get("FIX-LEG-FAKE-TIMER")
                add_finding(EvaluatedFinding(
                    rule_id="LEG-004",
                    title="Manipulative Urgency / Fake Countdown Timer",
                    category="legal",
                    severity="medium",
                    points=4,
                    location=crawl.base_url,
                    evidence="Artificial urgency countdown pattern detected in markup.",
                    why_it_matters=template.why if template else "Fake timers that reset on page reload violate FTC and EU consumer protection dark pattern regulations.",
                    suggested_fix=template.what if template else "Remove artificial urgency countdowns and replace with transparent pricing terms.",
                    fix_example=template.example if template else "State actual promotion end dates or remove false urgency countdown tickers.",
                    fix_effort=template.effort if template else "XS",
                    fix_template_id="FIX-LEG-FAKE-TIMER"
                ))

        return findings

    def _create_finding(self, rule: RuleDefinition, location: str, raw_evidence: str) -> EvaluatedFinding:
        """Create finding with redacted evidence and attached fix template."""
        redacted_evidence = redact_evidence_text(raw_evidence)
        template = self.fix_templates.get(rule.fix_template_id)

        what = template.what if template else "Remediate this issue according to secure coding standards."
        why = template.why if template else "Unresolved security defects expose applications to exploit and abuse."
        example = template.example if template else ""
        effort = template.effort if template else "S"

        return EvaluatedFinding(
            rule_id=rule.id,
            title=rule.title,
            category=rule.category,
            severity=rule.severity,
            points=rule.points,
            location=location,
            evidence=redacted_evidence,
            why_it_matters=why,
            suggested_fix=what,
            fix_example=example,
            fix_effort=effort,
            fix_template_id=rule.fix_template_id
        )
