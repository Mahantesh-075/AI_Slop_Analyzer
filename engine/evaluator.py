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
    """Evaluates YAML rules against crawl results, producing findings."""

    def __init__(self, rules_dir: Path = settings.RULES_DIR, fix_templates_dir: Path = settings.FIX_TEMPLATES_DIR):
        self.rules_dir = rules_dir
        self.fix_templates_dir = fix_templates_dir
        self.rules: List[RuleDefinition] = []
        self.fix_templates: Dict[str, FixTemplateDefinition] = {}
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

        for rule in self.rules:
            # 1. file_presence detector (for /.env, /.git/config, etc.)
            if rule.detector == "file_presence":
                target_path = rule.config.get("path") if rule.config else None
                indicators = rule.config.get("indicators", []) if rule.config else []
                for probe in crawl.sensitive_probes:
                    if target_path and probe.url.endswith(target_path) and probe.status_code == 200:
                        # Check if response actually matches sensitive indicators (avoiding 200 soft-404s)
                        matched = any(ind in probe.html for ind in indicators) if indicators else True
                        if matched:
                            snippet = probe.html[:150].strip()
                            findings.append(self._create_finding(rule, probe.url, snippet))

            # 2. header_check detector (CSP, HSTS, X-Frame-Options, CORS, etc.)
            elif rule.detector == "header_check":
                header_name = rule.config.get("header", "").lower() if rule.config else ""
                disallowed_val = rule.config.get("disallowed_value") if rule.config else None

                # Check on main landing pages
                checked_origins: set = set()
                for page in crawl.pages:
                    if page.status_code != 200 or page.url in checked_origins:
                        continue
                    checked_origins.add(page.url)

                    headers = {k.lower(): v for k, v in page.headers.items()}
                    if disallowed_val is not None:
                        # Value check (e.g. CORS wildcard)
                        actual_val = headers.get(header_name, "")
                        if actual_val.strip() == disallowed_val:
                            findings.append(self._create_finding(
                                rule,
                                page.url,
                                f"{header_name}: {actual_val}"
                            ))
                    else:
                        # Missing header check
                        if header_name not in headers:
                            findings.append(self._create_finding(
                                rule,
                                page.url,
                                f"Missing '{header_name}' header in HTTP response"
                            ))

            # 3. secret_regex & text_pattern detectors
            elif rule.detector in ("secret_regex", "text_pattern"):
                pattern_str = rule.pattern
                if not pattern_str:
                    continue
                regex = re.compile(pattern_str)

                # Inspect all scripts in crawled pages
                inspected_scripts: set = set()
                for page in crawl.pages:
                    for script in page.scripts:
                        if script.url_or_name in inspected_scripts or not script.content:
                            continue
                        inspected_scripts.add(script.url_or_name)

                        # For Supabase JWT check claim_indicator if specified
                        claim_indicator = rule.config.get("claim_indicator") if rule.config else None
                        for match in regex.finditer(script.content):
                            matched_text = match.group(0)
                            if claim_indicator and claim_indicator not in matched_text:
                                continue

                            # Extract short snippet around secret
                            start = max(0, match.start() - 20)
                            end = min(len(script.content), match.end() + 20)
                            snippet = script.content[start:end]
                            redacted_snippet = redact_evidence_text(snippet)

                            findings.append(self._create_finding(
                                rule,
                                script.url_or_name,
                                redacted_snippet
                            ))
                            break  # Report once per script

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
