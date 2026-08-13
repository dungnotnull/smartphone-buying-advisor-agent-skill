"""Seed / validate the phone catalog against the JSON schema.

Usage:
    python -m scripts.seed_database            # validate existing catalog
    python -m scripts.seed_database --check     # exit nonzero if invalid
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from .config import Config, setup_logging
from .schemas import load_schema, validate

log = logging.getLogger("sba.seed")


def validate_catalog(path: Path) -> tuple[bool, list[str]]:
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or "phones" not in data:
        return False, ["catalog must be an object with a 'phones' array"]
    schema = load_schema("phone_candidate")
    errors: list[str] = []
    for i, phone in enumerate(data["phones"]):
        msgs = validate(phone, "phone_candidate", strict=False)
        if msgs:
            errors.append(f"phone[{i}] {phone.get('phone_id','?')}: " + "; ".join(msgs))
    return (len(errors) == 0, errors)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate/seed the phone catalog.")
    parser.add_argument("--path", default=None, help="path to phone_catalog.json")
    parser.add_argument("--check", action="store_true", help="exit nonzero on invalid catalog")
    args = parser.parse_args(argv)

    cfg = Config()
    setup_logging(cfg)
    path = Path(args.path) if args.path else cfg.catalog_path
    ok, errors = validate_catalog(path)
    if ok:
        log.info("catalog OK: %d phones valid against phone_candidate schema", len(json.load(open(path, encoding="utf-8"))["phones"]))
        print(f"[seed_database] catalog valid: {path}")
        return 0
    for e in errors:
        print(f"[seed_database] INVALID: {e}", file=sys.stderr)
    return 1 if args.check else 0


if __name__ == "__main__":
    raise SystemExit(main())
