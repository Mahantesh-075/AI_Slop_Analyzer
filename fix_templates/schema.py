from typing import Literal
from pydantic import BaseModel, Field


class FixTemplateDefinition(BaseModel):
    id: str = Field(..., description="Unique fix template identifier")
    title: str = Field(..., description="Concise title of the fix")
    what: str = Field(..., description="What to change in one sentence")
    why: str = Field(..., description="Why senior engineers do it in one sentence")
    example: str = Field(..., description="Code, config, or copy example demonstrating the senior fix")
    effort: Literal["XS", "S", "M", "L"] = Field(..., description="Estimated effort to remediate")
