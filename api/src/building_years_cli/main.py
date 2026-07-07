from __future__ import annotations

import json
import math
import os
import re
import shutil
import sqlite3
import struct
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

import typer
import uvicorn


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data"
DOWNLOAD_DIR = DATA_DIR / "downloads"
GPKG_PATH = DOWNLOAD_DIR / "DK_INSPIRE_BBR.gpkg"
FEED_URL = "https://www2.sdfe.dk/INSPIRE/feeds/BBR.xml"
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
]
USER_AGENT = "danish-building-years/0.1"

app = typer.Typer(no_args_is_help=True)
api_app = typer.Typer(no_args_is_help=True)
app.add_typer(api_app, name="api")


@api_app.command("serve")
def serve(host: str = "0.0.0.0", port: int = 8000, reload: bool = False) -> None:
    uvicorn.run("building_years_api.main:app", host=host, port=port, reload=reload)


@app.command("download-bbr")
def download_bbr(force: bool = False) -> None:
    """Download and extract the public national INSPIRE BBR GeoPackage."""
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    if GPKG_PATH.exists() and GPKG_PATH.stat().st_size > 0 and not force:
        typer.echo(f"{relative(GPKG_PATH)} already exists. Use --force to download again.")
        return

    download_url = find_bbr_download_url()
    zip_path = DOWNLOAD_DIR / "DK_INSPIRE_BBR.zip"
    temp_zip_path = zip_path.with_suffix(".zip.tmp")

    typer.echo(f"Downloading {download_url}")
    request = urllib.request.Request(download_url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request) as response, temp_zip_path.open("wb") as output:
        shutil.copyfileobj(response, output)
    temp_zip_path.replace(zip_path)

    typer.echo(f"Extracting {relative(zip_path)}")
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(DOWNLOAD_DIR)

    candidates = sorted(DOWNLOAD_DIR.glob("**/*.gpkg"))
    gpkg = next((candidate for candidate in candidates if "bbr" in candidate.name.lower()), None)
    if gpkg is None:
        raise typer.BadParameter(f"Could not find extracted BBR GeoPackage under {relative(DOWNLOAD_DIR)}")
    if gpkg != GPKG_PATH:
        gpkg.replace(GPKG_PATH)

    typer.echo(f"Ready: {relative(GPKG_PATH)}")


@app.command("add-city")
def add_city(
    name: str = typer.Option(..., help="Display name, e.g. Roskilde."),
    postal: str = typer.Option(..., help="BBR postal string, e.g. 4000 Roskilde."),
    bbox: str = typer.Option(..., help="south,west,north,east."),
    city_id: str | None = typer.Option(None, "--id", help="Lowercase ASCII slug. Defaults from name."),
    locality: str = typer.Option("", help="Optional BBR locality between street and postal city."),
    address_pattern: str | None = typer.Option(None, help="Exact SQL LIKE pattern for addressRepresentation."),
) -> None:
    """Generate OSM and INSPIRE BBR extracts for a Danish city."""
    resolved_id = city_id or slugify(name)
    if not re.fullmatch(r"[a-z0-9-]+", resolved_id):
        raise typer.BadParameter(f"City id must be lowercase ASCII letters, numbers, or hyphens: {resolved_id}")

    bbox_values = parse_bbox(bbox)
    pattern = address_pattern or (f"%, {locality}, {postal}" if locality else f"%, {postal}")
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not GPKG_PATH.exists():
        raise typer.BadParameter("Run `uv run building-years download-bbr` before adding a city.")

    probe_bbr(pattern)

    files = {
        "buildings": f"{resolved_id}-osm-buildings.geojson",
        "context": f"{resolved_id}-osm-context.geojson",
        "bbrPoints": f"{resolved_id}-bbr-inspire-points.geojson",
        "bbrRecords": f"{resolved_id}-bbr-inspire-records.json",
    }

    write_osm_buildings(resolved_id, bbox_values, DATA_DIR / files["buildings"])
    write_osm_context(resolved_id, bbox_values, DATA_DIR / files["context"])
    write_bbr_extract(
        locality=locality,
        postal=postal,
        address_pattern=pattern,
        bbox_values=bbox_values,
        points_output=DATA_DIR / files["bbrPoints"],
        records_output=DATA_DIR / files["bbrRecords"],
    )

    places_path = DATA_DIR / "places.json"
    places = json.loads(places_path.read_text()) if places_path.exists() else []
    next_place = {
        "id": resolved_id,
        "name": name,
        "bbrLocality": locality,
        "postal": postal,
        "bbox": {
            "south": bbox_values[0],
            "west": bbox_values[1],
            "north": bbox_values[2],
            "east": bbox_values[3],
        },
        "files": files,
    }

    existing_index = next((index for index, place in enumerate(places) if place["id"] == resolved_id), None)
    if existing_index is None:
        places.append(next_place)
    else:
        places[existing_index] = next_place
    places.sort(key=lambda place: place["name"])
    places_path.write_text(f"{json.dumps(places, ensure_ascii=False, indent=2)}\n")
    typer.echo(f"Added {name} to {relative(places_path)}")


def find_bbr_download_url() -> str:
    request = urllib.request.Request(FEED_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request) as response:
        text = response.read().decode("utf-8", errors="replace")

    direct = re.search(r"https?://[^\"'<> ]*DK_INSPIRE_BBR\.zip", text, flags=re.I)
    if direct:
        return direct.group(0).replace("&amp;", "&")

    href = re.search(r"href=[\"']([^\"']*DK_INSPIRE_BBR\.zip[^\"']*)[\"']", text, flags=re.I)
    if href:
        return urllib.parse.urljoin(FEED_URL, href.group(1).replace("&amp;", "&"))

    raise typer.BadParameter(f"Could not find DK_INSPIRE_BBR.zip link in {FEED_URL}")


def probe_bbr(pattern: str) -> None:
    escaped = pattern.replace("'", "''")
    with sqlite3.connect(GPKG_PATH) as connection:
        rows = connection.execute(
            f"select count(*) from building where addressRepresentation like '{escaped}'"
        ).fetchone()[0]
        examples = connection.execute(
            f"select addressRepresentation from building where addressRepresentation like '{escaped}' limit 5"
        ).fetchall()

    typer.echo(f"BBR rows matching `{pattern}`: {rows}")
    for (address,) in examples:
        typer.echo(f"  {address}")
    if rows == 0:
        raise typer.BadParameter("0 BBR rows matched. Adjust --locality or --address-pattern.")


def write_osm_buildings(place_id: str, bbox_values: list[float], output: Path) -> None:
    south, west, north, east = bbox_values
    query = f"""[out:json][timeout:25];
(
  way["building"]({south},{west},{north},{east});
  relation["building"]({south},{west},{north},{east});
);
out body geom;"""
    data = fetch_overpass(query)
    features = [feature for element in data["elements"] if (feature := osm_building_feature(element)) is not None]
    write_geojson(output, f"{place_id}-osm-buildings", "OpenStreetMap contributors, ODbL", [west, south, east, north], features)
    typer.echo(f"Wrote {len(features)} buildings to {relative(output)}")


def write_osm_context(place_id: str, bbox_values: list[float], output: Path) -> None:
    south, west, north, east = bbox_values
    query = f"""[out:json][timeout:25];
(
  way["highway"]({south},{west},{north},{east});
  way["natural"="coastline"]({south},{west},{north},{east});
);
out body geom;"""
    data = fetch_overpass(query)
    features = [feature for element in data["elements"] if (feature := osm_context_feature(element)) is not None]
    write_geojson(output, f"{place_id}-osm-context", "OpenStreetMap contributors, ODbL", [west, south, east, north], features)
    typer.echo(f"Wrote {len(features)} context features to {relative(output)}")


def fetch_overpass(query: str) -> dict[str, Any]:
    errors: list[str] = []
    endpoints = [endpoint.strip() for endpoint in os.environ.get("OVERPASS_URLS", ",".join(OVERPASS_URLS)).split(",") if endpoint.strip()]
    for endpoint in endpoints:
        url = f"{endpoint}?{urllib.parse.urlencode({'data': query})}"
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as error:
            errors.append(f"{endpoint}: {error}")
            typer.echo(f"Overpass request failed, trying next endpoint: {error}", err=True)
    raise typer.BadParameter("All Overpass endpoints failed:\n" + "\n".join(errors))


def osm_building_feature(element: dict[str, Any]) -> dict[str, Any] | None:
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


def osm_context_feature(element: dict[str, Any]) -> dict[str, Any] | None:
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


def write_bbr_extract(
    locality: str,
    postal: str,
    address_pattern: str,
    bbox_values: list[float],
    points_output: Path,
    records_output: Path,
) -> None:
    escaped = address_pattern.replace("'", "''")
    query = f"""
select
  id,
  hex(geometry),
  addressRepresentation,
  dateOfConstruction_dateOfEvent_anyPoint,
  dateOfRenovation_dateOfEvent_anyPoint,
  currentUse,
  buildingNature,
  conditionOfConstruction,
  officialArea,
  numberOfFloorsAboveGround,
  materialOfWall,
  materialOfRoof,
  inspireId_localId
from building
where addressRepresentation like '{escaped}'
;"""
    with sqlite3.connect(GPKG_PATH) as connection:
        rows = connection.execute(query).fetchall()

    features: list[dict[str, Any]] = []
    records: list[dict[str, Any]] = []
    missing_geometry = 0
    outside_bbox = 0

    for row in rows:
        (
            row_id,
            geometry_hex,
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
        record = {
            "id": f"inspire-bbr/{row_id}",
            "source": "INSPIRE BBR",
            "sourceUrl": "https://www2.sdfe.dk/INSPIRE/feeds/BBR.xml",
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
        point = parse_gpkg_point(geometry_hex)
        if point is None:
            missing_geometry += 1
            continue
        if not in_bbox(point, bbox_values):
            outside_bbox += 1
            continue
        records.append({**record, "coordinates": point})
        features.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": point}, "properties": record})

    feature_years = [feature["properties"]["year"] for feature in features if feature["properties"]["year"] is not None]
    record_years = [record["year"] for record in records if record["year"] is not None]
    summary = {
        "rows": len(rows),
        "features": len(features),
        "missingGeometry": missing_geometry,
        "outsideBbox": outside_bbox,
        "rowsWithConstructionYear": len(record_years),
        "rowsWithoutConstructionYear": len(records) - len(record_years),
        "featuresWithConstructionYear": len(feature_years),
        "featuresWithoutConstructionYear": len(features) - len(feature_years),
        "minYear": min(record_years) if record_years else None,
        "maxYear": max(record_years) if record_years else None,
    }
    generated_at = iso_now()
    collection = {
        "type": "FeatureCollection",
        "name": points_output.name.removesuffix(".geojson"),
        "generatedAt": generated_at,
        "attribution": "Klimadatastyrelsen/Vurderingsstyrelsen INSPIRE BBR, CC BY 4.0",
        "source": "https://www2.sdfe.dk/INSPIRE/feeds/BBR.xml",
        "query": {"locality": locality, "postal": postal, "addressPattern": address_pattern, "bbox": bbox_values},
        "summary": summary,
        "features": features,
    }
    points_output.write_text(f"{json.dumps(collection, ensure_ascii=False)}\n")
    records_output.write_text(
        f"{json.dumps({**{key: collection[key] for key in ['name', 'generatedAt', 'attribution', 'source', 'query', 'summary']}, 'records': records}, ensure_ascii=False, indent=2)}\n"
    )
    typer.echo(json.dumps(summary, indent=2))


def parse_gpkg_point(hex_value: str | None) -> list[float] | None:
    if not hex_value:
        return None
    buffer = bytes.fromhex(hex_value)
    if len(buffer) < 29 or buffer[:2] != b"GP":
        return None
    flags = buffer[3]
    envelope_indicator = (flags >> 1) & 0b111
    envelope_bytes = [0, 32, 48, 48, 64][envelope_indicator] if envelope_indicator <= 4 else 0
    wkb_offset = 8 + envelope_bytes
    byte_order = buffer[wkb_offset]
    endian = "<" if byte_order == 1 else ">"
    geometry_type = struct.unpack_from(f"{endian}I", buffer, wkb_offset + 1)[0]
    if geometry_type != 1:
        return None
    x = struct.unpack_from(f"{endian}d", buffer, wkb_offset + 5)[0]
    y = struct.unpack_from(f"{endian}d", buffer, wkb_offset + 13)[0]
    return utm32_to_lon_lat(x, y)


def utm32_to_lon_lat(easting: float, northing: float) -> list[float]:
    a = 6378137.0
    ecc_squared = 0.00669438002290
    k0 = 0.9996
    zone_number = 32
    x = easting - 500000.0
    y = northing
    long_origin = (zone_number - 1) * 6 - 180 + 3
    ecc_prime_squared = ecc_squared / (1 - ecc_squared)
    m = y / k0
    mu = m / (a * (1 - ecc_squared / 4 - (3 * ecc_squared**2) / 64 - (5 * ecc_squared**3) / 256))
    e1 = (1 - math.sqrt(1 - ecc_squared)) / (1 + math.sqrt(1 - ecc_squared))
    j1 = (3 * e1) / 2 - (27 * e1**3) / 32
    j2 = (21 * e1**2) / 16 - (55 * e1**4) / 32
    j3 = (151 * e1**3) / 96
    j4 = (1097 * e1**4) / 512
    fp = mu + j1 * math.sin(2 * mu) + j2 * math.sin(4 * mu) + j3 * math.sin(6 * mu) + j4 * math.sin(8 * mu)
    sinfp = math.sin(fp)
    cosfp = math.cos(fp)
    tanfp = math.tan(fp)
    c1 = ecc_prime_squared * cosfp**2
    t1 = tanfp**2
    n1 = a / math.sqrt(1 - ecc_squared * sinfp**2)
    r1 = (a * (1 - ecc_squared)) / (1 - ecc_squared * sinfp**2) ** 1.5
    d = x / (n1 * k0)
    lat = fp - ((n1 * tanfp) / r1) * (
        d**2 / 2
        - ((5 + 3 * t1 + 10 * c1 - 4 * c1**2 - 9 * ecc_prime_squared) * d**4) / 24
        + ((61 + 90 * t1 + 298 * c1 + 45 * t1**2 - 252 * ecc_prime_squared - 3 * c1**2) * d**6) / 720
    )
    lon = (
        (
            d
            - ((1 + 2 * t1 + c1) * d**3) / 6
            + ((5 - 2 * c1 + 28 * t1 - 3 * c1**2 + 8 * ecc_prime_squared + 24 * t1**2) * d**5) / 120
        )
        / cosfp
        + (long_origin * math.pi) / 180
    )
    return [(lon * 180) / math.pi, (lat * 180) / math.pi]


def parse_year(value: Any) -> int | None:
    raw = str(value or "").strip()
    year = int(raw[:4]) if re.match(r"^\d{4}", raw) else None
    if year is None or year == 1000 or year < 1000 or year > 2100:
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


def parse_bbox(value: str) -> list[float]:
    values = [float(part) for part in value.split(",")]
    if len(values) != 4:
        raise typer.BadParameter("Bbox must be south,west,north,east.")
    return values


def in_bbox(point: list[float], bbox_values: list[float]) -> bool:
    south, west, north, east = bbox_values
    lon, lat = point
    return south <= lat <= north and west <= lon <= east


def write_geojson(output: Path, name: str, attribution: str, bbox: list[float], features: list[dict[str, Any]]) -> None:
    output.write_text(
        f"{json.dumps({'type': 'FeatureCollection', 'name': name, 'generatedAt': iso_now(), 'attribution': attribution, 'bbox': bbox, 'features': features}, ensure_ascii=False)}\n"
    )


def slugify(value: str) -> str:
    value = value.lower().replace("æ", "ae").replace("ø", "oe").replace("å", "aa")
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-")


def iso_now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def relative(path: Path) -> str:
    try:
        return str(path.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)
