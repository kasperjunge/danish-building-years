from __future__ import annotations

import sqlite3
import struct
from pathlib import Path

import pytest

from building_years.bbr import BBR_COLUMNS


def gpkg_point_hex(easting: float, northing: float, *, envelope: bool = False) -> str:
    """Builds a GeoPackage binary point (optionally with an xy envelope) as hex."""
    flags = 0b0000_0011 if envelope else 0b0000_0001  # little-endian header, envelope indicator 1 or 0
    header = b"GP" + bytes([0, flags]) + struct.pack("<i", 25832)
    if envelope:
        header += struct.pack("<4d", easting, easting, northing, northing)
    wkb = struct.pack("<BIdd", 1, 1, easting, northing)
    return (header + wkb).hex()


@pytest.fixture
def gpkg(tmp_path: Path) -> Path:
    """A minimal stand-in for the INSPIRE BBR GeoPackage `building` table."""
    path = tmp_path / "bbr.gpkg"
    columns = [column for column in BBR_COLUMNS if column != "hex(geometry)"] + ["geometry"]
    with sqlite3.connect(path) as connection:
        connection.execute(f"create table building ({', '.join(columns)})")
        rows = [
            # Inside the Copenhagen test bbox, dated.
            (
                1,
                "Rådhuspladsen 1, 1550 København V",
                "1905-01-01",
                "",
                "office",
                "",
                "functional",
                "35000",
                "6",
                "brick",
                "copper",
                "a",
                gpkg_point_hex(724000, 6175000),
            ),
            # Inside, placeholder year 1000 means unknown.
            (
                2,
                "Vestergade 2, 1550 København V",
                "1000-01-01",
                None,
                None,
                None,
                "demolished",
                None,
                None,
                None,
                None,
                "b",
                gpkg_point_hex(724050, 6175050, envelope=True),
            ),
            # Matches the pattern but lies outside the bbox.
            (
                3,
                "Langt Væk 3, 1550 København V",
                "1960",
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                "c",
                gpkg_point_hex(870000, 6110000),
            ),
            # No geometry.
            (
                4,
                "Ingen Geometri 4, 1550 København V",
                "1970",
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                "d",
                None,
            ),
            # Different postal area.
            (
                5,
                "Algade 5, 4000 Roskilde",
                "1800",
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                "e",
                gpkg_point_hex(724000, 6175000),
            ),
        ]
        connection.executemany(
            f"insert into building ({', '.join(columns)}) values ({', '.join('?' for _ in columns)})",
            [(*row[:12], bytes.fromhex(row[12]) if row[12] else None) for row in rows],
        )
    return path


@pytest.fixture
def copenhagen_bbox() -> list[float]:
    return [55.66, 12.55, 55.68, 12.58]
