"""Paths and endpoints shared by the pipeline modules."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def resolve_data_dir() -> Path:
    """Where generated data lives: $BUILDING_YEARS_DATA_DIR, or data/generated/ in the repository."""
    configured = os.environ.get("BUILDING_YEARS_DATA_DIR")
    return Path(configured).expanduser().resolve() if configured else PROJECT_ROOT / "data" / "generated"


# The layout before generated files moved to data/generated/.
LEGACY_DATA_DIR = PROJECT_ROOT / "data"

DATA_DIR = resolve_data_dir()
DOWNLOAD_DIR = DATA_DIR / "downloads"
GPKG_PATH = DOWNLOAD_DIR / "DK_INSPIRE_BBR.gpkg"
PLACES_PATH = DATA_DIR / "places.json"

BBR_FEED_URL = "https://www2.sdfe.dk/INSPIRE/feeds/BBR.xml"
BBR_ATTRIBUTION = "Klimadatastyrelsen/Vurderingsstyrelsen INSPIRE BBR, CC BY 4.0"
OSM_ATTRIBUTION = "OpenStreetMap contributors, ODbL"
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
]
USER_AGENT = "danish-building-years/0.1"


class PipelineError(Exception):
    """A user-facing error, such as bad input or a failed download."""


def relative(path: Path) -> str:
    """Path relative to the project root when possible, for readable output."""
    try:
        return str(path.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)
