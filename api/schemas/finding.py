from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class FindingRead(BaseModel):
    id: str
    scan_id: str
    rule_id: str
    category: str
    severity: str
    location: str
    evidence: str
    fix_template_id: Optional[str] = None
    why_it_matters: Optional[str] = None
    suggested_fix: Optional[str] = None
    disputed: bool = False
    dispute_reason: Optional[str] = None
    created_at: datetime

    model_config = {
        "from_attributes": True
    }


class FindingDispute(BaseModel):
    reason: str = Field(..., min_length=5, description="Explanation why this finding is a false positive")
