from building_years import osm


def test_building_feature_closes_ring_and_reads_tags():
    element = {
        "type": "way",
        "id": 7,
        "geometry": [{"lon": 0, "lat": 0}, {"lon": 1, "lat": 0}, {"lon": 1, "lat": 1}, {"lon": 0, "lat": 1}],
        "tags": {"building": "church", "name": "Kirke", "start_date": "1250s", "ref": "bbr:abc"},
    }
    feature = osm.building_feature(element)
    ring = feature["geometry"]["coordinates"][0]
    assert ring[0] == ring[-1]
    assert feature["properties"] == {
        "id": "way/7",
        "source": "osm",
        "building": "church",
        "name": "Kirke",
        "year": 1250,
        "yearSource": "osm:start_date",
        "bbrUuid": "abc",
    }


def test_building_feature_skips_degenerate_geometry():
    assert osm.building_feature({"type": "way", "id": 1, "geometry": [{"lon": 0, "lat": 0}]}) is None


def test_context_feature_kinds():
    line = [{"lon": 0, "lat": 0}, {"lon": 1, "lat": 1}]
    coast = osm.context_feature({"type": "way", "id": 1, "geometry": line, "tags": {"natural": "coastline"}})
    road = osm.context_feature({"type": "way", "id": 2, "geometry": line, "tags": {"highway": "primary"}})
    assert coast["properties"]["kind"] == "coastline"
    assert road["properties"]["kind"] == "road"
    assert road["properties"]["highway"] == "primary"


def test_queries_use_bbox_order():
    assert "(55.0,12.0,56.0,13.0)" in osm.buildings_query([55.0, 12.0, 56.0, 13.0])


def test_overpass_endpoints_env(monkeypatch):
    monkeypatch.setenv("OVERPASS_URLS", " https://a/api ,, https://b/api")
    assert osm.overpass_endpoints() == ["https://a/api", "https://b/api"]
