"""The `places.json` city registry read by the web app."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from building_years.config import PipelineError
from building_years.geo import Bbox
from building_years.geojson import write_json

Place = dict[str, Any]


def slugify(value: str) -> str:
    value = value.lower().replace("æ", "ae").replace("ø", "oe").replace("å", "aa")
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-")


def validate_place_id(place_id: str) -> str:
    if not re.fullmatch(r"[a-z0-9-]+", place_id):
        raise PipelineError(f"City id must be lowercase ASCII letters, numbers, or hyphens: {place_id}")
    return place_id


def place_files(place_id: str) -> dict[str, str]:
    """File names (relative to the data directory) generated for one city."""
    return {
        "buildings": f"{place_id}-osm-buildings.geojson",
        "context": f"{place_id}-osm-context.geojson",
        "bbrPoints": f"{place_id}-bbr-inspire-points.geojson",
        "bbrRecords": f"{place_id}-bbr-inspire-records.json",
    }


def make_place(place_id: str, name: str, locality: str, postal: str, bbox: Bbox) -> Place:
    south, west, north, east = bbox
    return {
        "id": place_id,
        "name": name,
        "bbrLocality": locality,
        "postal": postal,
        "bbox": {"south": south, "west": west, "north": north, "east": east},
        "files": place_files(place_id),
    }


def legacy_files(legacy_dir: Path) -> list[Path]:
    """Generated files left in the old data/ layout, which should move to the data directory."""
    patterns = ["places.json", "*-osm-buildings.geojson", "*-osm-context.geojson", "*-bbr-inspire-*", "downloads"]
    return sorted({path for pattern in patterns for path in legacy_dir.glob(pattern)})


def move_legacy_files(legacy_dir: Path, data_dir: Path) -> list[Path]:
    """Moves legacy generated files into `data_dir`; refuses to overwrite anything already there."""
    files = legacy_files(legacy_dir)
    conflicts = [path.name for path in files if (data_dir / path.name).exists()]
    if conflicts:
        raise PipelineError(f"{data_dir} already contains: {', '.join(conflicts)}. Move these files by hand.")
    data_dir.mkdir(parents=True, exist_ok=True)
    for path in files:
        path.rename(data_dir / path.name)
    return files


def read_places(path: Path) -> list[Place]:
    return json.loads(path.read_text()) if path.exists() else []


def upsert_place(path: Path, place: Place) -> list[Place]:
    """Adds or replaces `place` by id, keeps the registry sorted by name, and writes it."""
    places = [existing for existing in read_places(path) if existing["id"] != place["id"]]
    places.append(place)
    places.sort(key=lambda entry: entry["name"])
    write_json(path, places, indent=2)
    return places
