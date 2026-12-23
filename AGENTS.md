# Agent Instructions

Danish Building Years is a local tool that turns Danish BBR (building register)
and OpenStreetMap data into historical maps of building ages per city, with an
export of social-media animations (MP4/GIF).

## Layout

- `pipeline/`: Python package (`uv`, Typer) providing the `building-years` CLI
  that generates city data. Modules in `src/building_years/`:
  - `cli.py`: `download-bbr` and `add-city` commands (thin; no logic).
  - `bbr.py`: GeoPackage download, address probing, BBR record extraction.
  - `osm.py`: Overpass queries and OSM building/context features.
  - `geo.py`: bbox parsing, GeoPackage point decoding, UTM32 -> WGS84.
  - `places.py`: the `places.json` registry. `config.py`: paths and URLs.
  - `tests/`: pytest, using a tiny synthetic GeoPackage (no network).
- `frontend/`: SvelteKit + TypeScript + Vite app (adapter-node).
  - `src/routes/+page.svelte`: page state and layout; UI pieces live in
    `src/lib/components/` (map, controls, sidebar sections, export dialog).
  - `src/routes/+page.server.ts`: loads the city list at request time.
  - `src/lib/types.ts`: shapes of the generated files and `places.json`.
  - `src/lib/eras.ts`: the era colour scale used by the map, legend and export.
  - `src/lib/{stats,features,format,map-projection}.ts`: pure helpers (tested).
  - `src/routes/data/[placeId]/`: serves one city's generated files.
  - `src/routes/export/[placeId]/`: generates/downloads animations (needs FFmpeg).
  - `src/lib/server/paths.ts`: data/export directories (env-configurable).
  - `src/lib/server/places.ts`: reads `places.json` (missing file = no cities).
  - `src/lib/server/animation-export.ts`: frame rendering (Sharp) + FFmpeg encoding.
- `data/`: `places.example.json` is tracked. Generated files live in
  `data/generated/` (gitignored): the registry `places.json`, the per-city
  `*.geojson`/`*-records.json` files, and `downloads/`.
- `docs/`: `DATA.md` (sources and licences), `diary/` (dated design and
  implementation notes), `assets/` (README media).
- `.agents/skills/add-building-year-city/`: the workflow for adding a city.

Both the CLI and the app read generated data from `data/generated/`, or from
`$BUILDING_YEARS_DATA_DIR` when set (use an absolute path). Animations go to
`exports/` or `$BUILDING_YEARS_EXPORT_DIR`. Without the variables the app
resolves paths from its working directory, so run it from `frontend/` (the root
`npm run dev` does this). `building-years migrate-data` moves files from the
old layout (directly in `data/`) into `data/generated/`.

## Commands

Run from the repository root:

```bash
npm install --prefix frontend      # install frontend deps
uv --project pipeline run building-years download-bbr
uv --project pipeline run building-years add-city --name "Roskilde" --postal "4000 Roskilde" --bbox "55.613,12.03,55.675,12.145"
npm run dev                        # http://localhost:5173
npm run check                      # svelte-check + ruff (lint and format check)
npm test                           # vitest + pytest
npm run format                     # ruff format for the pipeline
npm run build                      # production build
```

To add a city, follow `.agents/skills/add-building-year-city/SKILL.md`.

## Verification

Before finishing a change, run `npm run check`, `npm test` and `npm run build`.
For UI changes, also verify the map, timeline, building details and export flow
in a browser. The console should show 0 errors and 0 warnings.

## Conventions

- Never commit generated data, downloaded GeoPackages, `data/generated/`,
  `exports/`, screenshots or `.env` files. Check `git status --short` before
  committing.
- Keep city data behind the `/data/[placeId]` endpoint. Do not import it into
  client bundles.
- Pipeline modules raise `PipelineError` for user-facing failures; `cli.py`
  turns them into a clean error message. Keep network access out of tests.
- The README is written in Danish. Code, UI labels and other docs are in English.
- Record notable design or implementation work as a dated note in `docs/diary/`.
