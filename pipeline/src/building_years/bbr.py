"""INSPIRE BBR: downloading the national GeoPackage and extracting building records per city."""

from __future__ import annotations

import re
import shutil
import sqlite3
import urllib.parse
import urllib.request
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from building_years.config import BBR_ATTRIBUTION, BBR_FEED_URL, USER_AGENT, PipelineError
from building_years.geo import Bbox, in_bbox, parse_gpkg_point
from building_years.geojson import feature_collection

BBR_COLUMNS = [
    "id",
    "hex(geometry)",
    "addressRepresentation",
    "dateOfConstruction_dateOfEvent_anyPoint",
    "dateOfRenovation_dateOfEvent_anyPoint",
    "currentUse",
    "buildingNature",
    "conditionOfConstruction",
    "officialArea",
    "numberOfFloorsAboveGround",
    "materialOfWall",
    "materialOfRoof",
    "inspireId_localId",
]


# --- Download -----------------------------------------------------------------


def find_download_url(feed_url: str = BBR_FEED_URL) -> str:
    request = urllib.request.Request(feed_url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request) as response:
        text = response.read().decode("utf-8", errors="replace")
    return download_url_from_feed(text, feed_url)


def download_url_from_feed(text: str, feed_url: str = BBR_FEED_URL) -> str:
    direct = re.search(r"https?://[^\"'<> ]*DK_INSPIRE_BBR\.zip", text, flags=re.I)
    if direct:
        return direct.group(0).replace("&amp;", "&")

    href = re.search(r"href=[\"']([^\"']*DK_INSPIRE_BBR\.zip[^\"']*)[\"']", text, flags=re.I)
    if href:
        return urllib.parse.urljoin(feed_url, href.group(1).replace("&amp;", "&"))

    raise PipelineError(f"Could not find DK_INSPIRE_BBR.zip link in {feed_url}")


def download_geopackage(download_dir: Path, target: Path, log: Callable[[str], None] = print) -> None:
    """Downloads the national BBR ZIP and extracts its GeoPackage to `target`."""
    download_dir.mkdir(parents=True, exist_ok=True)
    download_url = find_download_url()
    zip_path = download_dir / "DK_INSPIRE_BBR.zip"
    temp_zip_path = zip_path.with_suffix(".zip.tmp")

    log(f"Downloading {download_url}")
    request = urllib.request.Request(download_url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request) as response, temp_zip_path.open("wb") as output:
        shutil.copyfileobj(response, output)
    temp_zip_path.replace(zip_path)

    log(f"Extracting {zip_path.name}")
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(download_dir)

    candidates = sorted(download_dir.glob("**/*.gpkg"))
    gpkg = next((candidate for candidate in candidates if "bbr" in candidate.name.lower()), None)
    if gpkg is None:
        raise PipelineError(f"Could not find an extracted BBR GeoPackage under {download_dir}")
    if gpkg != target:
        gpkg.replace(target)


# --- Extraction ---------------------------------------------------------------


def address_pattern(postal: str, locality: str = "", explicit: str | None = None) -> str:
    """SQL LIKE pattern for BBR's `addressRepresentation` ("Street, [Locality, ]Postal City")."""
    if explicit:
        return explicit
    return f"%, {locality}, {postal}" if locality else f"%, {postal}"


def probe(gpkg: Path, pattern: str, limit: int = 5) -> tuple[int, list[str]]:
    """Number of BBR rows matching `pattern`, plus a few example addresses."""
    with sqlite3.connect(gpkg) as connection:
        count = connection.execute(
            "select count(*) from building where addressRepresentation like ?", (pattern,)
        ).fetchone()[0]
        examples = connection.execute(
            "select addressRepresentation from building where addressRepresentation like ? limit ?", (pattern, limit)
        ).fetchall()
    return count, [address for (address,) in examples]


def extract(
    gpkg: Path,
    *,
    name: str,
    locality: str,
    postal: str,
    pattern: str,
    bbox: Bbox,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Returns (points FeatureCollection, records document) for BBR rows matching `pattern` inside `bbox`."""
    query = f"select {', '.join(BBR_COLUMNS)} from building where addressRepresentation like ?"
    with sqlite3.connect(gpkg) as connection:
        rows = connection.execute(query, (pattern,)).fetchall()

    features: list[dict[str, Any]] = []
    records: list[dict[str, Any]] = []
    missing_geometry = 0
    outside_bbox = 0

    for row in rows:
        record = record_from_row(row)
        point = parse_gpkg_point(row[1])
        if point is None:
            missing_geometry += 1
            continue
        if not in_bbox(point, bbox):
            outside_bbox += 1
            continue
        records.append({**record, "coordinates": point})
        features.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": point}, "properties": record})

    years = [record["year"] for record in records if record["year"] is not None]
    summary = {
        "rows": len(rows),
        "features": len(features),
        "missingGeometry": missing_geometry,
        "outsideBbox": outside_bbox,
        "rowsWithConstructionYear": len(years),
        "rowsWithoutConstructionYear": len(records) - len(years),
        "featuresWithConstructionYear": len(years),
        "featuresWithoutConstructionYear": len(features) - len(years),
        "minYear": min(years) if years else None,
        "maxYear": max(years) if years else None,
    }
    collection = feature_collection(
        name,
        BBR_ATTRIBUTION,
        features,
        source=BBR_FEED_URL,
        query={"locality": locality, "postal": postal, "addressPattern": pattern, "bbox": bbox},
        summary=summary,
    )
    metadata = {key: collection[key] for key in ["name", "generatedAt", "attribution", "source", "query", "summary"]}
    return collection, {**metadata, "records": records}


def record_from_row(row: tuple[Any, ...]) -> dict[str, Any]:
    (
        row_id,
        _geometry_hex,
        address,
        construction_raw,
        renovation_raw,
        current_use,
        building_nature,
        condition,
        official_area,
        floors,
        wall,
        roof,
        inspire_local_id,
    ) = row
    return {
        "id": f"inspire-bbr/{row_id}",
        "source": "INSPIRE BBR",
        "sourceUrl": BBR_FEED_URL,
        "address": address,
        "year": parse_year(construction_raw),
        "yearRaw": construction_raw or None,
        "renovationYear": parse_year(renovation_raw),
        "renovationYearRaw": renovation_raw or None,
        "currentUse": current_use or None,
        "buildingNature": building_nature or None,
        "conditionOfConstruction": condition or None,
        "officialArea": parse_float(official_area),
        "floorsAboveGround": parse_int(floors),
        "materialOfWall": wall or None,
        "materialOfRoof": roof or None,
        "inspireLocalId": inspire_local_id or None,
    }


def parse_year(value: Any) -> int | None:
    """Leading 4-digit year, or None for missing and placeholder values (BBR uses 1000 as 'unknown')."""
    raw = str(value or "").strip()
    year = int(raw[:4]) if re.match(r"^\d{4}", raw) else None
    if year is None or year <= 1000 or year > 2100:
        return None
    return year


def parse_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def parse_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
