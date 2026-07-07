from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI


PROJECT_ROOT = Path(__file__).resolve().parents[3]
PLACES = PROJECT_ROOT / "data" / "places.json"


def create_app() -> FastAPI:
    app = FastAPI(title="Danish Building Years")

    @app.get("/system/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/buildings")
    def buildings() -> dict:
        if not PLACES.exists():
            return {"places": []}
        with PLACES.open() as file:
            return {"places": json.load(file)}

    return app


app = create_app()
