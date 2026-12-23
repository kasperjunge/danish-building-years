"""Writing GeoJSON/JSON output files."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def write_json(output: Path, value: Any, *, indent: int | None = None) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(f"{json.dumps(value, ensure_ascii=False, indent=indent)}\n")


def feature_collection(name: str, attribution: str, features: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    return {
        "type": "FeatureCollection",
        "name": name,
        "generatedAt": iso_now(),
        "attribution": attribution,
        **extra,
        "features": features,
    }
