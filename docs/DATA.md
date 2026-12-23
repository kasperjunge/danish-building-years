# Data Sources

This repository contains code and configuration for generating the map data. It
does not commit generated city extracts by default.

## Included

- `data/places.example.json`: example city definitions from the prototype.

## Generated Locally

The following files are generated and ignored by git:

- `data/*-bbr-inspire-points.geojson`
- `data/*-bbr-inspire-records.json`
- `data/*-osm-buildings.geojson`
- `data/*-osm-context.geojson`
- `data/places.json` (the local city registry, written by `add-city`; the app treats a missing file as no cities)
- `data/downloads/*`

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

`data/downloads/DK_INSPIRE_BBR.gpkg`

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
