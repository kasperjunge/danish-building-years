# Publishing

Use these steps when creating the public GitHub repository.

## Local Checks

```bash
npm install --prefix frontend
uv --project api sync
npm run check
npm run build
```

Optional API check:

```bash
cd api
uv sync
uv run building-years api serve --reload
```

## Confirm Ignored Generated Files

```bash
git check-ignore data/roskilde-bbr-inspire-points.geojson
git check-ignore data/downloads/DK_INSPIRE_BBR.gpkg
git check-ignore artifacts/roskilde-lazy-heatmap.png
git check-ignore .playwright-cli/page-2026-07-06T16-55-04-135Z.yml
```

## Create the Repository

```bash
git init
git add .
git status --short
git commit -m "Initial open source release"
gh repo create kasperjunge/building-years --public --source=. --remote=origin --push
```

Before committing, inspect `git status --short` and make sure generated data,
downloaded GeoPackages, screenshots, browser logs, and local environment files
are not staged.
