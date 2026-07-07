# Danish Building Years

Local-first tool for generating historical building-age maps for Danish cities.

Choose a city, generate local BBR and OpenStreetMap extracts, then explore:

- `Points`: BBR building points colored by construction era.
- `Heatmap`: aggregated development density for larger cities.
- `Development Activity`: busiest construction decades for the selected city.

Generated data is not committed. A fresh checkout starts empty and lets you add
the cities you care about.

## Stack

- `frontend/`: SvelteKit, TypeScript, Vite
- `api/`: Typer/FastAPI package used for the `uv` CLI
- `data/places.json`: local generated-city registry

City data is loaded on demand through `frontend/src/routes/data/[placeId]/+server.ts`.

## Quick Start

```bash
npm install --prefix frontend
uv --project api run building-years download-bbr
uv --project api run building-years add-city --name "Roskilde" --postal "4000 Roskilde" --bbox "55.613,12.03,55.675,12.145"
npm run dev
```

Open `http://localhost:5173`.

`uv --project api run building-years download-bbr` downloads and extracts the public INSPIRE BBR national
GeoPackage to `data/downloads/DK_INSPIRE_BBR.gpkg`.

`uv --project api run building-years add-city` fetches OSM buildings/context, extracts BBR records inside
the bbox, writes generated data files, and updates `data/places.json`.

## Add a City

Basic form:

```bash
uv --project api run building-years add-city \
  --id roskilde \
  --name "Roskilde" \
  --postal "4000 Roskilde" \
  --bbox "55.613,12.03,55.675,12.145"
```

For smaller localities where BBR stores a locality between street and postal
city, pass `--locality`:

```bash
uv --project api run building-years add-city \
  --id svaneke \
  --name "Svaneke" \
  --locality "Svaneke" \
  --postal "3740 Svaneke" \
  --bbox "55.13,15.13,55.1455,15.1555"
```

For cases where BBR address formatting is unusual, pass the exact SQL `LIKE`
pattern:

```bash
uv --project api run building-years add-city \
  --id aarsdale \
  --name "Årsdale" \
  --postal "3740 Svaneke" \
  --address-pattern "%, Aarsdale, 3740 Svaneke" \
  --bbox "55.1005,15.134,55.1145,15.1585"
```

Example city definitions from the prototype live in `data/places.example.json`.

There is also a project-local agent skill with the full workflow:

`.agents/skills/add-building-year-city/SKILL.md`

## Run the App

```bash
npm run dev
```

The first-run screen explains how to generate city data if `data/places.json`
is empty.

## Verify

```bash
npm run check
npm run build
```

Use browser verification for both `Points` and `Heatmap` mode. The console
should have 0 errors and 0 warnings.

## Data

Generated files are ignored by git. See `docs/DATA.md` for sources and
licensing notes.

Ignored generated files include:

- `data/*-bbr-inspire-points.geojson`
- `data/*-bbr-inspire-records.json`
- `data/*-osm-buildings.geojson`
- `data/*-osm-context.geojson`
- `data/downloads/*`

## API

The API package is a small experimental FastAPI/Typer scaffold.

```bash
cd api
uv sync
uv run building-years api serve --reload
```

It currently serves `/system/health` and `/buildings`.

## License

Code is released under the MIT license. Data sources have their own licenses;
see `docs/DATA.md`.
