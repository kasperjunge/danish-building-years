import pytest

from building_years import bbr
from building_years.config import PipelineError


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1905-01-01", 1905),
        ("1905", 1905),
        (" 2001 ", 2001),
        ("1000-01-01", None),
        ("0999", None),
        ("2200", None),
        ("", None),
        (None, None),
        ("abc", None),
    ],
)
def test_parse_year(value, expected):
    assert bbr.parse_year(value) == expected


def test_address_pattern():
    assert bbr.address_pattern("4000 Roskilde") == "%, 4000 Roskilde"
    assert bbr.address_pattern("3740 Svaneke", "Svaneke") == "%, Svaneke, 3740 Svaneke"
    assert bbr.address_pattern("3740 Svaneke", "x", "%, Aarsdale, 3740 Svaneke") == "%, Aarsdale, 3740 Svaneke"


def test_download_url_from_feed():
    assert (
        bbr.download_url_from_feed('<link href="https://x.dk/a?b=1&amp;c=DK_INSPIRE_BBR.zip"/>')
        == "https://x.dk/a?b=1&c=DK_INSPIRE_BBR.zip"
    )
    assert (
        bbr.download_url_from_feed("<a href='/files/DK_INSPIRE_BBR.zip'>", "https://x.dk/feed.xml")
        == "https://x.dk/files/DK_INSPIRE_BBR.zip"
    )
    with pytest.raises(PipelineError):
        bbr.download_url_from_feed("<feed/>")


def test_probe_uses_parameters_safely(gpkg):
    count, examples = bbr.probe(gpkg, "%, 1550 København V")
    assert count == 4
    assert len(examples) == 4
    assert bbr.probe(gpkg, "%' or '1'='1")[0] == 0


def test_extract(gpkg, copenhagen_bbox):
    points, records = bbr.extract(
        gpkg,
        name="kbh-bbr-inspire-points",
        locality="",
        postal="1550 København V",
        pattern="%, 1550 København V",
        bbox=copenhagen_bbox,
    )
    assert points["type"] == "FeatureCollection"
    assert [feature["properties"]["id"] for feature in points["features"]] == ["inspire-bbr/1", "inspire-bbr/2"]
    first = points["features"][0]["properties"]
    assert first["year"] == 1905
    assert first["officialArea"] == 35000.0
    assert first["floorsAboveGround"] == 6
    assert first["renovationYear"] is None
    assert points["features"][1]["properties"]["year"] is None
    assert points["summary"] == {
        "rows": 4,
        "features": 2,
        "missingGeometry": 1,
        "outsideBbox": 1,
        "rowsWithConstructionYear": 1,
        "rowsWithoutConstructionYear": 1,
        "featuresWithConstructionYear": 1,
        "featuresWithoutConstructionYear": 1,
        "minYear": 1905,
        "maxYear": 1905,
    }
    assert len(records["records"]) == 2
    assert "coordinates" in records["records"][0]
    assert records["summary"] == points["summary"]
