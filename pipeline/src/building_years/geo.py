"""Coordinate helpers: bounding boxes, GeoPackage point decoding and UTM32 conversion."""

from __future__ import annotations

import math
import struct

from building_years.config import PipelineError

# A bbox is [south, west, north, east] in WGS84 degrees, matching the CLI's --bbox order.
Bbox = list[float]


def parse_bbox(value: str) -> Bbox:
    try:
        values = [float(part) for part in value.split(",")]
    except ValueError as error:
        raise PipelineError("Bbox must be four numbers: south,west,north,east.") from error
    if len(values) != 4:
        raise PipelineError("Bbox must be four numbers: south,west,north,east.")
    south, west, north, east = values
    if south >= north or west >= east:
        raise PipelineError("Bbox must be ordered south,west,north,east with south < north and west < east.")
    return values


def in_bbox(point: list[float], bbox: Bbox) -> bool:
    south, west, north, east = bbox
    lon, lat = point
    return south <= lat <= north and west <= lon <= east


def parse_gpkg_point(hex_value: str | None) -> list[float] | None:
    """Decodes a hex-encoded GeoPackage point in ETRS89/UTM32 into [lon, lat]."""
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
    """Inverse transverse Mercator for UTM zone 32N (WGS84/GRS80 ellipsoid)."""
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
        d
        - ((1 + 2 * t1 + c1) * d**3) / 6
        + ((5 - 2 * c1 + 28 * t1 - 3 * c1**2 + 8 * ecc_prime_squared + 24 * t1**2) * d**5) / 120
    ) / cosfp + (long_origin * math.pi) / 180
    return [(lon * 180) / math.pi, (lat * 180) / math.pi]
