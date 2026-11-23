from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field, field_validator


class ScanCreate(BaseModel):
    target: str = Field(
        ...,
        description="Public website HTTPS URL or public Git repository URL",
        examples=["https://example.com"]
    )
    target_type: Literal["url", "repo"] = Field(
        default="url",
        description="Type of target being analyzed ('url' for website, 'repo' for git repository)"
    )
    consent: bool = Field(
        ...,
        description="Consent requirement: 'I own this project or have permission to scan it'"
    )

    @field_validator("consent")
    @classmethod
    def require_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Consent required: You must confirm that you own this project or have authorization to scan it.")
        return v

    @field_validator("target")
    @classmethod
    def validate_target_format(cls, v: str) -> str:
        v = v.strip()
        from pathlib import Path
        if not v.startswith("https://") and not (Path(v).exists() and (Path(v) / ".git").exists()):
            raise ValueError("Target URL must start with 'https://' (Hard Constraint: Reject non-https URLs)")
        return v


class ScanRead(BaseModel):
    id: str
    target: str
    target_type: str
    status: str
    score: Optional[float] = None
    band: Optional[str] = None
    confidence: Optional[str] = None
    has_consent: bool
    pages_analyzed: int = 0
    total_pages: int = 0
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True
    }


class ScanStatus(BaseModel):
    id: str
    status: str
    pages_analyzed: int
    total_pages: int
    score: Optional[float] = None
    band: Optional[str] = None
    confidence: Optional[str] = None
    error_message: Optional[str] = None

    model_config = {
        "from_attributes": True
    }
