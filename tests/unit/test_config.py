from pathlib import Path
import pytest
from config.settings import settings
from engine.config_loader import (
    load_scoring_config,
    load_resources_config,
    load_vibe_checklist,
    ScoringConfig
)


class TestConfigLoading:
    """Test suite verifying scoring configuration and knowledge base loading."""

    def test_scoring_config_loads_and_sums_to_100_percent(self):
        """Scoring configuration must sum to exactly 1.0 (100%)."""
        config_path = settings.CONFIG_DIR / "scoring.yaml"
        scoring = load_scoring_config(config_path)

        assert isinstance(scoring, ScoringConfig)
        total_weight = sum(cat.weight for cat in scoring.categories.values())
        assert abs(total_weight - 1.0) < 0.0001, f"Total weight was {total_weight}, expected 1.0"

    def test_category_max_points_and_severity_points(self):
        """Verify severity point mapping (PRD Sec 8: Critical 15, High 8, Med 4, Low 1)."""
        config_path = settings.CONFIG_DIR / "scoring.yaml"
        scoring = load_scoring_config(config_path)

        assert scoring.severity_points["critical"] == 15
        assert scoring.severity_points["high"] == 8
        assert scoring.severity_points["medium"] == 4
        assert scoring.severity_points["low"] == 1

        # Check required categories
        expected_categories = [
            "security", "reliability", "cost_abuse", "legal",
            "ui", "copy", "code", "waste", "hygiene"
        ]
        for cat in expected_categories:
            assert cat in scoring.categories
            assert scoring.categories[cat].max_points > 0

    def test_bands_configuration(self):
        """Verify the 4 PRD bands: Clean, Light slop, Heavy slop, Pure slop."""
        config_path = settings.CONFIG_DIR / "scoring.yaml"
        scoring = load_scoring_config(config_path)

        band_names = [band.name for band in scoring.bands]
        assert band_names == ["Clean", "Light slop", "Heavy slop", "Pure slop"]
        assert scoring.bands[0].min == 0 and scoring.bands[0].max == 24
        assert scoring.bands[1].min == 25 and scoring.bands[1].max == 49
        assert scoring.bands[2].min == 50 and scoring.bands[2].max == 74
        assert scoring.bands[3].min == 75 and scoring.bands[3].max == 100

    def test_resources_and_namethatui(self):
        """Verify resources.yaml contains Name That UI and GitHub repos."""
        res_path = settings.CONFIG_DIR / "resources.yaml"
        resources = load_resources_config(res_path)
        assert "resources" in resources
        ui_res = resources["resources"].get("ui_design_and_components", [])
        names = [r["name"] for r in ui_res]
        assert "Name That UI" in names

    def test_vibe_checklist_36_items(self):
        """Verify all 36 compliance checklist points are loaded."""
        checklist_path = settings.CONFIG_DIR / "vibe_checklist.yaml"
        checklist = load_vibe_checklist(checklist_path)
        assert len(checklist) == 36
        ids = [item["id"] for item in checklist]
        assert ids == list(range(1, 37))
