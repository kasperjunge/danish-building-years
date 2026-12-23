import json

import pytest

from building_years.config import PipelineError
from building_years.places import make_place, read_places, slugify, upsert_place, validate_place_id


def test_slugify():
    assert slugify("Helsingør") == "helsingoer"
    assert slugify("Årsdale By") == "aarsdale-by"


def test_validate_place_id():
    assert validate_place_id("roskilde-2") == "roskilde-2"
    with pytest.raises(PipelineError):
        validate_place_id("../etc")


def test_upsert_place(tmp_path):
    path = tmp_path / "nested" / "places.json"
    assert read_places(path) == []

    upsert_place(path, make_place("svaneke", "Svaneke", "Svaneke", "3740 Svaneke", [55.13, 15.13, 55.14, 15.15]))
    upsert_place(path, make_place("aarsdale", "Årsdale", "", "3740 Svaneke", [55.10, 15.13, 55.11, 15.15]))
    upsert_place(path, make_place("svaneke", "Svaneke", "", "3740 Svaneke", [55.0, 15.0, 55.2, 15.2]))

    places = json.loads(path.read_text())
    assert [place["id"] for place in places] == ["svaneke", "aarsdale"]  # sorted by name: "S" < "Å"
    assert places[0]["bbrLocality"] == ""
    assert places[0]["bbox"] == {"south": 55.0, "west": 15.0, "north": 55.2, "east": 15.2}
    assert places[0]["files"]["bbrPoints"] == "svaneke-bbr-inspire-points.geojson"


def test_move_legacy_files(tmp_path):
    from building_years.places import legacy_files, move_legacy_files

    legacy = tmp_path / "data"
    target = legacy / "generated"
    (legacy / "downloads").mkdir(parents=True)
    for name in ["places.json", "a-osm-buildings.geojson", "a-osm-context.geojson", "a-bbr-inspire-points.geojson"]:
        (legacy / name).write_text("[]")
    (legacy / "places.example.json").write_text("[]")

    assert len(legacy_files(legacy)) == 5
    move_legacy_files(legacy, target)
    assert legacy_files(legacy) == []
    assert (target / "downloads").is_dir()
    assert (target / "places.json").exists()
    assert (legacy / "places.example.json").exists()


def test_move_legacy_files_refuses_to_overwrite(tmp_path):
    from building_years.places import move_legacy_files

    legacy = tmp_path / "data"
    (legacy / "generated").mkdir(parents=True)
    (legacy / "places.json").write_text("[]")
    (legacy / "generated" / "places.json").write_text("[]")
    with pytest.raises(PipelineError):
        move_legacy_files(legacy, legacy / "generated")
    assert (legacy / "places.json").exists()
