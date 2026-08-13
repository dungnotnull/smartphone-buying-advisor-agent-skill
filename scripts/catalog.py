"""Phone catalog loader with feature-flagged schema validation."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable

from .config import Config
from .schemas import assert_valid, load_json_file

log = logging.getLogger("sba.catalog")


def load_catalog(cfg: Config, path: Path | str | None = None) -> list[dict]:
    p = Path(path) if path else cfg.catalog_path
    data = load_json_file(p)
    if not isinstance(data, dict) or "phones" not in data:
        raise ValueError(f"catalog file {p} must be an object with a 'phones' array")
    phones = data["phones"]
    if not isinstance(phones, list):
        raise ValueError(f"catalog 'phones' must be an array, got {type(phones).__name__}")
    for phone in phones:
        assert_valid(phone, "phone_candidate", cfg)
    log.info("loaded %d phone candidates from %s", len(phones), p)
    return phones


def filter_candidates(
    phones: Iterable[dict],
    *,
    budget_max: int | float | None = None,
    ecosystem: str | None = None,
    must_haves: list[str] | None = None,
) -> list[dict]:
    """Apply hard pre-filters before the Kano must-be gate.

    ``must_haves`` here are simple feature keys (e.g. "has_headphone_jack",
    "has_physical_sim") checked against top-level/spec boolean fields.
    """
    out: list[dict] = []
    for ph in phones:
        if budget_max is not None and ph.get("price_usd", 0) > budget_max:
            continue
        if ecosystem and ecosystem != "any" and ph.get("ecosystem") != ecosystem:
            continue
        if must_haves:
            if not _meets_must_haves(ph, must_haves):
                continue
        out.append(ph)
    return out


def _meets_must_haves(phone: dict, must_haves: list[str]) -> bool:
    specs = phone.get("specs", {})
    for req in must_haves:
        # dotted path lookup: specs.has_headphone_jack
        parts = req.split(".")
        node: object = phone
        for part in parts:
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                node = None
                break
        if isinstance(node, bool):
            if not node:
                return False
        elif isinstance(node, (int, float)):
            if node <= 0:
                return False
        elif node in (None, "", []):
            return False
    return True
