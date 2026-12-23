"""The `building-years` command line interface."""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager

import typer

from building_years import bbr, osm
from building_years.config import (
    DATA_DIR,
    DOWNLOAD_DIR,
    GPKG_PATH,
    LEGACY_DATA_DIR,
    PLACES_PATH,
    PipelineError,
    relative,
)
from building_years.geo import parse_bbox
from building_years.geojson import write_json
from building_years.places import (
    legacy_files,
    make_place,
    move_legacy_files,
    slugify,
    upsert_place,
    validate_place_id,
)

app = typer.Typer(no_args_is_help=True, help="Generate building-year map data for Danish cities.")


@app.callback()
def main(ctx: typer.Context) -> None:
    migrating = ctx.invoked_subcommand == "migrate-data"
    if not migrating and DATA_DIR != LEGACY_DATA_DIR and legacy_files(LEGACY_DATA_DIR):
        typer.secho(
            f"Found generated files in {relative(LEGACY_DATA_DIR)}/ from the old layout. "
            f"Run `building-years migrate-data` to move them to {relative(DATA_DIR)}/.",
            err=True,
            fg=typer.colors.YELLOW,
        )


@app.command("download-bbr")
def download_bbr(force: bool = typer.Option(False, help="Download again even if the GeoPackage exists.")) -> None:
    """Download and extract the public national INSPIRE BBR GeoPackage."""
    if GPKG_PATH.exists() and GPKG_PATH.stat().st_size > 0 and not force:
        typer.echo(f"{relative(GPKG_PATH)} already exists. Use --force to download again.")
        return
    with _user_errors():
        bbr.download_geopackage(DOWNLOAD_DIR, GPKG_PATH, log=typer.echo)
    typer.echo(f"Ready: {relative(GPKG_PATH)}")


@app.command("add-city")
def add_city(
    name: str = typer.Option(..., help="Display name, e.g. Roskilde."),
    postal: str = typer.Option(..., help="BBR postal string, e.g. 4000 Roskilde."),
    bbox: str = typer.Option(..., help="south,west,north,east."),
    city_id: str | None = typer.Option(None, "--id", help="Lowercase ASCII slug. Defaults from name."),
    locality: str = typer.Option("", help="Optional BBR locality between street and postal city."),
    address_pattern: str | None = typer.Option(None, help="Exact SQL LIKE pattern for addressRepresentation."),
) -> None:
    """Generate OSM and INSPIRE BBR extracts for a Danish city and register it in places.json."""
    with _user_errors():
        place_id = validate_place_id(city_id or slugify(name))
        bbox_values = parse_bbox(bbox)
        pattern = bbr.address_pattern(postal, locality, address_pattern)

        if not GPKG_PATH.exists():
            raise PipelineError("Run `building-years download-bbr` before adding a city.")

        count, examples = bbr.probe(GPKG_PATH, pattern)
        typer.echo(f"BBR rows matching `{pattern}`: {count}")
        for address in examples:
            typer.echo(f"  {address}")
        if count == 0:
            raise PipelineError("0 BBR rows matched. Adjust --locality or --address-pattern.")

        place = make_place(place_id, name, locality, postal, bbox_values)
        files = {key: DATA_DIR / file_name for key, file_name in place["files"].items()}

        buildings = osm.fetch_buildings(place_id, bbox_values)
        write_json(files["buildings"], buildings)
        typer.echo(f"Wrote {len(buildings['features'])} buildings to {relative(files['buildings'])}")

        context = osm.fetch_context(place_id, bbox_values)
        write_json(files["context"], context)
        typer.echo(f"Wrote {len(context['features'])} context features to {relative(files['context'])}")

        points, records = bbr.extract(
            GPKG_PATH,
            name=files["bbrPoints"].name.removesuffix(".geojson"),
            locality=locality,
            postal=postal,
            pattern=pattern,
            bbox=bbox_values,
        )
        write_json(files["bbrPoints"], points)
        write_json(files["bbrRecords"], records, indent=2)
        typer.echo(f"Wrote {len(points['features'])} BBR points to {relative(files['bbrPoints'])}")
        typer.echo(json.dumps(points["summary"], indent=2))

        upsert_place(PLACES_PATH, place)
    typer.echo(f"Added {name} to {relative(PLACES_PATH)}")


@app.command("migrate-data")
def migrate_data() -> None:
    """Move generated files from the old data/ layout into the data directory."""
    with _user_errors():
        moved = move_legacy_files(LEGACY_DATA_DIR, DATA_DIR)
    if not moved:
        typer.echo("Nothing to migrate.")
    for path in moved:
        typer.echo(f"Moved {relative(path)} -> {relative(DATA_DIR / path.name)}")


@contextmanager
def _user_errors() -> Iterator[None]:
    """Turns PipelineError into a clean CLI error instead of a traceback."""
    try:
        yield
    except PipelineError as error:
        typer.secho(f"Error: {error}", err=True, fg=typer.colors.RED)
        raise typer.Exit(1) from error


if __name__ == "__main__":
    app()
