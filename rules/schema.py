from typing import Optional, Dict, Any, Literal
from pydantic import BaseModel, Field


class RuleDefinition(BaseModel):
    id: str = Field(..., description="Unique rule identifier (e.g. SEC-001, REL-002)")
    title: str = Field(..., description="Short descriptive title of the defect")
    category: Literal[
        "security",
        "reliability",
        "cost_abuse",
        "legal",
        "ui",
        "copy",
        "code",
        "waste",
        "hygiene"
    ] = Field(..., description="Category mapping to PRD Section 7 & 8")
    severity: Literal["critical", "high", "medium", "low"] = Field(...)
    detector: Literal[
        "header_check",
        "secret_regex",
        "dom_selector",
        "text_pattern",
        "ast_check",
        "dependency_check",
        "file_presence",
        "subprocess"
    ] = Field(...)
    points: int = Field(..., description="Points assigned based on severity (Critical:15, High:8, Med:4, Low:1)")
    pattern: Optional[str] = None
    config: Optional[Dict[str, Any]] = Field(default_factory=dict)
    evidence_template: str = Field(..., description="Template describing where and what evidence was found")
    fix_template_id: str = Field(..., description="References a template in fix_templates/")
    version: str = Field(default="1.0.0")
    enabled: bool = Field(default=True)
    prd_section: Optional[str] = Field(None, description="Traceability link to PRD section")
