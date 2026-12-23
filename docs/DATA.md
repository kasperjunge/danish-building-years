# Data Sources

This repository contains code and configuration for generating the map data. It
does not commit generated city extracts by default.

## Included

- `data/places.example.json`: example city definitions from the prototype.

## Generated Locally

Generated files live in `data/generated/` (or `$BUILDING_YEARS_DATA_DIR`) and
are ignored by git:

- `places.json`: the local city registry, written by `add-city`. The app treats
  a missing file as no cities.
- `*-bbr-inspire-points.geojson`, `*-bbr-inspire-records.json`
- `*-osm-buildings.geojson`, `*-osm-context.geojson`
- `downloads/`: the national INSPIRE BBR GeoPackage

## INSPIRE BBR

The prototype extracts construction-year point records from the public Danish
INSPIRE BBR GeoPackage.

Source:

`https://www2.sdfe.dk/INSPIRE/feeds/BBR.xml`

Attribution used in generated files:

`Klimadatastyrelsen/Vurderingsstyrelsen INSPIRE BBR, CC BY 4.0`

Download the national GeoPackage ZIP and extract it locally with:

```bash
uv --project pipeline run building-years download-bbr
```

This writes:

`data/generated/downloads/DK_INSPIRE_BBR.gpkg`

Then run `uv --project pipeline run building-years add-city ...` as described in the README.

## OpenStreetMap

The prototype fetches building footprints, roads, and coastline data from
OpenStreetMap through Overpass.

Source:

`https://www.openstreetmap.org/copyright`

Generated OSM extracts include this attribution:

`OpenStreetMap contributors, ODbL`

## Credentials

The default INSPIRE BBR and OpenStreetMap flow does not require credentials.
Do not commit local API keys or downloaded datasets.
