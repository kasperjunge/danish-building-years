# Agent Instructions

Danish Building Years is a local tool that turns Danish BBR (building register)
and OpenStreetMap data into historical maps of building ages per city, with an
export of social-media animations (MP4/GIF).

## Layout

- `api/`: Python package managed with `uv`. Despite the name, it is mainly the
  data pipeline CLI (`building-years`):
  - `src/building_years_cli/main.py`: `download-bbr`, `add-city`, `api serve`.
  - `src/building_years_api/main.py`: small, experimental FastAPI stub.
- `frontend/`: SvelteKit + TypeScript + Vite app (adapter-node).
  - `src/routes/+page.svelte`: the whole map UI.
  - `src/routes/+page.server.ts`: loads the city list at request time.
  - `src/routes/data/[placeId]/`: serves one city's generated files.
  - `src/routes/export/[placeId]/`: generates/downloads animations (needs FFmpeg).
  - `src/lib/server/places.ts`: reads `data/places.json` (missing file = no cities).
  - `src/lib/server/animation-export.ts`: frame rendering (Sharp) + FFmpeg encoding.
- `data/`: `places.example.json` is tracked. Everything else is generated and
  gitignored, including the registry `places.json`, the per-city
  `*.geojson`/`*-records.json` files, and `downloads/`.
- `docs/`: `DATA.md` (sources and licences), `diary/` (dated design and
  implementation notes), `assets/` (README media).
- `.agents/skills/add-building-year-city/`: the workflow for adding a city.

The frontend reads `../data` relative to its working directory, so run it from
`frontend/` (the root `npm run dev` does this).

## Commands

Run from the repository root:

```bash
npm install --prefix frontend      # install frontend deps
uv --project api run building-years download-bbr
uv --project api run building-years add-city --name "Roskilde" --postal "4000 Roskilde" --bbox "55.613,12.03,55.675,12.145"
npm run dev                        # http://localhost:5173
npm run check                      # svelte-check / TypeScript
npm test                           # vitest
npm run build                      # production build
```

To add a city, follow `.agents/skills/add-building-year-city/SKILL.md`.

## Verification

Before finishing a change, run `npm run check`, `npm test` and `npm run build`.
For UI changes, also verify the map, timeline, building details and export flow
in a browser. The console should show 0 errors and 0 warnings.

## Conventions

- Never commit generated data, downloaded GeoPackages, `data/places.json`,
  `exports/`, screenshots or `.env` files. Check `git status --short` before
  committing.
- Keep city data behind the `/data/[placeId]` endpoint. Do not import it into
  client bundles.
- The README is written in Danish. Code, UI labels and other docs are in English.
- Record notable design or implementation work as a dated note in `docs/diary/`.
