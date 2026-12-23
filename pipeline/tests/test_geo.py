import pytest

from building_years.config import PipelineError
from building_years.geo import in_bbox, parse_bbox, parse_gpkg_point, utm32_to_lon_lat

from .conftest import gpkg_point_hex

# Reference values from pyproj (EPSG:25832 -> EPSG:4326).
REFERENCE_POINTS = [
    ((724000, 6175000), (12.56205877021406, 55.66905190079341)),
    ((500000, 6200000), (9.0, 55.9453750028629)),
    ((870000, 6110000), (14.787312356135134, 54.99892247385122)),
]


@pytest.mark.parametrize(("utm", "expected"), REFERENCE_POINTS)
def test_utm32_matches_reference(utm, expected):
    lon, lat = utm32_to_lon_lat(*utm)
    assert lon == pytest.approx(expected[0], abs=1e-6)
    assert lat == pytest.approx(expected[1], abs=1e-6)


@pytest.mark.parametrize("envelope", [False, True])
def test_parse_gpkg_point(envelope):
    lon, lat = parse_gpkg_point(gpkg_point_hex(724000, 6175000, envelope=envelope))
    assert (lon, lat) == pytest.approx(REFERENCE_POINTS[0][1], abs=1e-6)


def test_parse_gpkg_point_rejects_invalid_input():
    assert parse_gpkg_point(None) is None
    assert parse_gpkg_point("") is None
    assert parse_gpkg_point("00" * 40) is None


def test_parse_bbox():
    assert parse_bbox("55.613,12.03,55.675,12.145") == [55.613, 12.03, 55.675, 12.145]
    for invalid in ["1,2,3", "a,b,c,d", "55.7,12.0,55.6,12.1"]:
        with pytest.raises(PipelineError):
            parse_bbox(invalid)


def test_in_bbox():
    bbox = [55.0, 12.0, 56.0, 13.0]
    assert in_bbox([12.5, 55.5], bbox)
    assert not in_bbox([11.9, 55.5], bbox)
