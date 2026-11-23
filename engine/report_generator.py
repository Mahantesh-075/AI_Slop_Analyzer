from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import jinja2

from config.settings import settings
from engine.config_loader import load_vibe_checklist
from engine.evaluator import EvaluatedFinding
from engine.scorer import ScoreResult


class ReportGenerator:
    """Renders comprehensive Markdown reports strictly matching PRD Section 9."""

    def __init__(self, template_dir: Optional[Path] = None):
        self.template_dir = template_dir or (Path(__file__).parent / "templates")
        self.env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(str(self.template_dir)),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True
        )

    def generate_report(
        self,
        target: str,
        target_type: str,
        score_result: ScoreResult,
        findings: List[EvaluatedFinding],
        pages_analyzed: int,
        total_pages: int,
        tool_statuses: Optional[Dict[str, str]] = None
    ) -> str:
        template = self.env.get_template("report.md.j2")
        checklist = load_vibe_checklist(settings.CONFIG_DIR / "vibe_checklist.yaml")

        # Partition findings by severity and category for PRD Sec 9 section order
        critical_and_high = [f for f in findings if f.severity.lower() in ("critical", "high")]
        medium_and_low = [f for f in findings if f.severity.lower() in ("medium", "low")]

        waste_findings = [f for f in findings if f.category.lower() in ("waste", "hygiene") or "sourcemap" in f.rule_id.lower()]
        code_findings = [f for f in findings if f.category.lower() == "code"]
        ui_copy_findings = [f for f in findings if f.category.lower() in ("ui", "copy")]

        # Group into 3-tier improvement plan
        plan_today = [f for f in critical_and_high if f.severity.lower() == "critical"]
        plan_this_week = [f for f in critical_and_high if f.severity.lower() == "high"]
        plan_polish = medium_and_low

        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        rendered = template.render(
            target=target,
            target_type=target_type.upper(),
            date_str=date_str,
            version=settings.APP_VERSION,
            pages_analyzed=pages_analyzed,
            total_pages=total_pages,
            score_result=score_result,
            critical_and_high_findings=critical_and_high,
            medium_and_low_findings=medium_and_low,
            waste_findings=waste_findings,
            code_findings=code_findings,
            ui_copy_findings=ui_copy_findings,
            plan_today=plan_today,
            plan_this_week=plan_this_week,
            plan_polish=plan_polish,
            checklist=checklist,
            tool_statuses=tool_statuses or {}
        )
        return rendered
