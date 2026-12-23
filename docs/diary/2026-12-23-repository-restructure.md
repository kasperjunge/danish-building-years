# Repository restructure

The repository was reorganised so that each part's name says what it does and
generated data is kept apart from tracked files.

- `AGENTS.md` now describes the layout, commands and conventions. CI runs the
  frontend tests and a new pipeline job (ruff + pytest).
- `data/places.json` is no longer tracked. Running `add-city` used to leave the
  working tree dirty. The app now loads the registry at request time and treats
  a missing file as "no cities", so new cities show up without a rebuild.
- `+page.svelte` (1,330 lines) was split into components under
  `frontend/src/lib/components/`, with shared types, the era colour scale and
  pure helpers in `frontend/src/lib/`. The era colours were previously
  duplicated between the map and the animation renderer. A screenshot diff
  against the old page showed no visual change except en dashes in the legend.
- `api/` became `pipeline/`, because it is the data pipeline rather than an API.
  The 490-line CLI was split into modules with a pytest suite built on a
  synthetic GeoPackage. Its BBR output was checked to be byte-identical to the
  old implementation's (apart from timestamps). The unused FastAPI stub and its
  dependencies were removed.
- Generated files moved to `data/generated/`. Both halves read
  `BUILDING_YEARS_DATA_DIR` to override that location (and the app reads
  `BUILDING_YEARS_EXPORT_DIR` for animations). `building-years migrate-data`
  moves files from the old layout.
