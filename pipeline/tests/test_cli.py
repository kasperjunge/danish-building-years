import json

from typer.testing import CliRunner

from building_years import cli, osm

runner = CliRunner()


def fake_overpass(query: str) -> dict:
    if '"building"' in query:
        ring = [
            {"lon": 12.56, "lat": 55.67},
            {"lon": 12.561, "lat": 55.67},
            {"lon": 12.561, "lat": 55.671},
            {"lon": 12.56, "lat": 55.671},
        ]
        return {"elements": [{"type": "way", "id": 1, "geometry": ring, "tags": {"building": "yes"}}]}
    line = [{"lon": 12.55, "lat": 55.66}, {"lon": 12.58, "lat": 55.68}]
    return {"elements": [{"type": "way", "id": 2, "geometry": line, "tags": {"highway": "primary"}}]}


def configure(monkeypatch, tmp_path, gpkg):
    monkeypatch.setattr(cli, "DATA_DIR", tmp_path)
    monkeypatch.setattr(cli, "PLACES_PATH", tmp_path / "places.json")
    monkeypatch.setattr(cli, "GPKG_PATH", gpkg)
    monkeypatch.setattr(osm, "fetch_overpass", fake_overpass)


def test_add_city_writes_files_and_registry(monkeypatch, tmp_path, gpkg):
    configure(monkeypatch, tmp_path, gpkg)
    result = runner.invoke(
        cli.app,
        ["add-city", "--name", "København", "--postal", "1550 København V", "--bbox", "55.66,12.55,55.68,12.58"],
    )
    assert result.exit_code == 0, result.output

    places = json.loads((tmp_path / "places.json").read_text())
    assert places[0]["id"] == "koebenhavn"
    for file_name in places[0]["files"].values():
        assert (tmp_path / file_name).exists()
    points = json.loads((tmp_path / "koebenhavn-bbr-inspire-points.geojson").read_text())
    assert points["summary"]["features"] == 2
    buildings = json.loads((tmp_path / "koebenhavn-osm-buildings.geojson").read_text())
    assert buildings["bbox"] == [12.55, 55.66, 12.58, 55.68]


def test_add_city_reports_unmatched_pattern(monkeypatch, tmp_path, gpkg):
    configure(monkeypatch, tmp_path, gpkg)
    result = runner.invoke(
        cli.app, ["add-city", "--name", "Nowhere", "--postal", "9999 Nowhere", "--bbox", "55,12,56,13"]
    )
    assert result.exit_code == 1
    assert "0 BBR rows matched" in result.output
    assert not (tmp_path / "places.json").exists()


def test_add_city_requires_geopackage(monkeypatch, tmp_path, gpkg):
    configure(monkeypatch, tmp_path, tmp_path / "missing.gpkg")
    result = runner.invoke(cli.app, ["add-city", "--name", "X", "--postal", "1 X", "--bbox", "55,12,56,13"])
    assert result.exit_code == 1
    assert "download-bbr" in result.output
