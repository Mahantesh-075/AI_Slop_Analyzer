import yaml
from pathlib import Path
from typing import Dict, Any, List
from pydantic import BaseModel, Field


class CategoryConfig(BaseModel):
    name: str
    weight: float
    max_points: int
    description: str


class BandConfig(BaseModel):
    min: int
    max: int
    name: str
    meaning: str


class ConfidenceConfig(BaseModel):
    high_threshold: float = 0.80
    medium_threshold: float = 0.50


class ScoringConfig(BaseModel):
    severity_points: Dict[str, int]
    categories: Dict[str, CategoryConfig]
    bands: List[BandConfig]
    confidence: ConfidenceConfig

    def validate_weights(self) -> bool:
        total_weight = sum(cat.weight for cat in self.categories.values())
        return abs(total_weight - 1.0) < 0.001


def load_scoring_config(path: Path) -> ScoringConfig:
    """Load and validate scoring configuration from YAML."""
    if not path.exists():
        raise FileNotFoundError(f"Scoring config file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    config = ScoringConfig(**data)
    if not config.validate_weights():
        raise ValueError("Category weights in scoring.yaml must sum up to 1.0 (100%)")
    return config


def load_resources_config(path: Path) -> Dict[str, Any]:
    """Load curated GitHub repositories and tools reference."""
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_vibe_checklist(path: Path) -> List[Dict[str, Any]]:
    """Load 36-point compliance checklist."""
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
        return data.get("checklist_items", [])
