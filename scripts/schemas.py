"""Schema loading and JSON-schema validation helpers."""
from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any

import jsonschema  # type: ignore

from .config import PROJECT_ROOT, Config

log = logging.getLogger("sba.schemas")

SCHEMAS_DIR = PROJECT_ROOT / "assets" / "schemas"

SCHEMA_FILES = {
    "buyer_profile": "buyer-profile.schema.json",
    "phone_candidate": "phone-candidate.schema.json",
    "scored_recommendation": "scored-recommendation.schema.json",
}


@lru_cache(maxsize=None)
def load_schema(name: str) -> dict:
    if name not in SCHEMA_FILES:
        raise KeyError(f"unknown schema '{name}'; known: {list(SCHEMA_FILES)}")
    path = SCHEMAS_DIR / SCHEMA_FILES[name]
    with path.open("r", encoding="utf-8-sig") as fh:
        return json.load(fh)


class SchemaValidationError(Exception):
    """Raised when an instance fails schema validation."""

    def __init__(self, schema_name: str, errors: list[str]) -> None:
        self.schema_name = schema_name
        self.errors = errors
        super().__init__(f"[{schema_name}] " + "; ".join(errors))


def validate(instance: Any, schema_name: str, *, strict: bool = True) -> list[str]:
    """Validate ``instance`` against a registered schema. Returns list of errors."""
    schema = load_schema(schema_name)
    validator = jsonschema.Draft7Validator(schema)
    errors = sorted(validator.iter_errors(instance), key=lambda e: list(e.path))
    msgs = [
        f"{'/'.join(str(p) for p in err.absolute_path) or '<root>'}: {err.message}"
        for err in errors
    ]
    if strict and msgs:
        raise SchemaValidationError(schema_name, msgs)
    return msgs


def validate_or_raise(instance: Any, schema_name: str) -> Any:
    validate(instance, schema_name, strict=True)
    return instance


def assert_valid(instance: Any, schema_name: str, cfg: Config) -> None:
    """Validate only when the strict feature flag is enabled."""
    if cfg.flag("enable_strict_schema_validation"):
        validate(instance, schema_name, strict=True)


def load_json_file(path: Path | str) -> Any:
    p = Path(path)
    with p.open("r", encoding="utf-8-sig") as fh:
        return json.load(fh)

