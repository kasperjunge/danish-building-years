"""OpenStreetMap building footprints and map context (roads, coastline) via Overpass."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
import urllib.request
from collections.abc import Callable
from typing import Any

from building_years.config import OSM_ATTRIBUTION, OVERPASS_URLS, USER_AGENT, PipelineError
from building_years.geo import Bbox
from building_years.geojson import feature_collection

Feature = dict[str, Any]


def buildings_query(bbox: Bbox) -> str:
    south, west, north, east = bbox
    return f"""[out:json][timeout:25];
(
  way["building"]({south},{west},{north},{east});
  relation["building"]({south},{west},{north},{east});
);
out body geom;"""


def context_query(bbox: Bbox) -> str:
    south, west, north, east = bbox
    return f"""[out:json][timeout:25];
(
  way["highway"]({south},{west},{north},{east});
  way["natural"="coastline"]({south},{west},{north},{east});
);
out body geom;"""


def overpass_endpoints() -> list[str]:
    """Endpoints to try in order; override with a comma-separated OVERPASS_URLS env var."""
    configured = os.environ.get("OVERPASS_URLS", ",".join(OVERPASS_URLS))
    return [endpoint.strip() for endpoint in configured.split(",") if endpoint.strip()]


def fetch_overpass(query: str) -> dict[str, Any]:
    errors: list[str] = []
    for endpoint in overpass_endpoints():
        url = f"{endpoint}?{urllib.parse.urlencode({'data': query})}"
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as error:  # noqa: BLE001 - any failure means: try the next endpoint
            errors.append(f"{endpoint}: {error}")
            print(f"Overpass request failed, trying next endpoint: {error}", file=sys.stderr)
    raise PipelineError("All Overpass endpoints failed:\n" + "\n".join(errors))


def building_feature(element: dict[str, Any]) -> Feature | None:
    geometry = element.get("geometry")
    if not geometry or len(geometry) < 4:
        return None
    coordinates = [[point["lon"], point["lat"]] for point in geometry]
    if coordinates[0] != coordinates[-1]:
        coordinates.append(coordinates[0])
    tags = element.get("tags", {})
    start_date = tags.get("start_date") or tags.get("building:start_date")
    year = int(start_date[:4]) if start_date and re.match(r"^\d{4}", start_date) else None
    ref = tags.get("ref", "")
    return {
        "type": "Feature",
        "geometry": {"type": "Polygon", "coordinates": [coordinates]},
        "properties": {
            "id": f"{element['type']}/{element['id']}",
            "source": "osm",
            "building": tags.get("building", "yes"),
            "name": tags.get("name"),
            "year": year,
            "yearSource": "osm:start_date" if year else None,
            "bbrUuid": ref[4:] if ref.startswith("bbr:") else None,
        },
    }


def context_feature(element: dict[str, Any]) -> Feature | None:
    geometry = element.get("geometry")
    if not geometry or len(geometry) < 2:
        return None
    tags = element.get("tags", {})
    return {
        "type": "Feature",
        "geometry": {"type": "LineString", "coordinates": [[point["lon"], point["lat"]] for point in geometry]},
        "properties": {
            "id": f"{element['type']}/{element['id']}",
            "kind": "coastline" if tags.get("natural") == "coastline" else "road",
            "highway": tags.get("highway"),
            "name": tags.get("name"),
        },
    }


def _collect(elements: list[dict[str, Any]], convert: Callable[[dict[str, Any]], Feature | None]) -> list[Feature]:
    return [feature for element in elements if (feature := convert(element)) is not None]


def fetch_buildings(place_id: str, bbox: Bbox) -> dict[str, Any]:
    features = _collect(fetch_overpass(buildings_query(bbox))["elements"], building_feature)
    return osm_collection(f"{place_id}-osm-buildings", bbox, features)


def fetch_context(place_id: str, bbox: Bbox) -> dict[str, Any]:
    features = _collect(fetch_overpass(context_query(bbox))["elements"], context_feature)
    return osm_collection(f"{place_id}-osm-context", bbox, features)


def osm_collection(name: str, bbox: Bbox, features: list[Feature]) -> dict[str, Any]:
    south, west, north, east = bbox
    return feature_collection(name, OSM_ATTRIBUTION, features, bbox=[west, south, east, north])
