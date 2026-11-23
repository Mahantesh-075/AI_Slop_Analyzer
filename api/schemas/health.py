from typing import Optional, Dict
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(default="ok", examples=["ok"])
    app_name: str
    version: str
    environment: str
    database: str = Field(default="healthy", examples=["healthy"])
    services: Dict[str, str] = Field(default_factory=dict)
