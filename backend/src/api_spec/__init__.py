from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


def _spec_path() -> Path:
    return Path(__file__).with_name("openapi.json")


def load_spec() -> Dict[str, Any]:
    path = _spec_path()
    if not path.exists():
        raise FileNotFoundError(
            f"OpenAPI spec not found at {path}. Run `python scripts/generate_openapi.py` to generate it."
        )
    return json.loads(path.read_text(encoding="utf-8"))
