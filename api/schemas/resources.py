from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class ResourceItem(BaseModel):
    name: str
    url: str
    category: str
    description: str


class VibeChecklistItem(BaseModel):
    id: int
    category: str
    title: str
    description: str


class ResourcesResponse(BaseModel):
    resources: Dict[str, List[ResourceItem]]
    checklist: List[VibeChecklistItem]
    name_that_ui: ResourceItem
