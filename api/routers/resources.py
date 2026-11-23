from fastapi import APIRouter
from config.settings import settings
from engine.config_loader import load_resources_config, load_vibe_checklist
from api.schemas.resources import ResourcesResponse, ResourceItem, VibeChecklistItem

router = APIRouter(prefix="/api/resources", tags=["resources"])


@router.get("", response_model=ResourcesResponse)
def get_resources():
    """
    Exposes curated high-value developer resources, essential GitHub repositories,
    the 'Name That UI' element directory, and the comprehensive 36-point compliance checklist.
    """
    raw_resources = load_resources_config(settings.CONFIG_DIR / "resources.yaml")
    checklist_data = load_vibe_checklist(settings.CONFIG_DIR / "vibe_checklist.yaml")

    resources_dict = {}
    for cat_key, items in raw_resources.get("resources", {}).items():
        resources_dict[cat_key] = [ResourceItem(**item) for item in items]

    name_that_ui = ResourceItem(
        name="Name That UI",
        url="https://namethatui.com/",
        category="UI Terminology & Elements",
        description="Visual directory identifying standard UI elements (Bento Grid, Combobox, Drawer, KPI Card, Marquee, Skeleton, Stepper, Toast, etc.) so developers know exact component names rather than generic AI components."
    )

    checklist_items = [VibeChecklistItem(**item) for item in checklist_data]

    return ResourcesResponse(
        resources=resources_dict,
        checklist=checklist_items,
        name_that_ui=name_that_ui
    )
