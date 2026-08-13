"""Validate every JSON schema, the config, and the data files against their schemas."""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

from .config import Config, setup_logging
from .schemas import SCHEMAS_DIR, load_schema, validate

log = logging.getLogger("sba.validate")


def main(argv: list[str] | None = None) -> int:
    cfg = Config()
    setup_logging(cfg)

    failures: list[str] = []

    # 1. config valid (load_config already validated it)
    try:
        _ = Config()
        log.info("config OK")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"config: {exc}")

    # 2. each schema file is itself valid JSON-Schema (meta-check via Draft7)
    import jsonschema
    meta = jsonschema.Draft7Validator.META_SCHEMA
    for name in ("buyer_profile", "phone_candidate", "scored_recommendation"):
        sch = load_schema(name)
        try:
            jsonschema.Draft7Validator.check_schema(sch)
        except jsonschema.exceptions.SchemaError as exc:
            failures.append(f"schema {name}: {exc.message}")
        else:
            log.info("schema %s OK", name)

    # 3. catalog validates against phone_candidate
    catalog_path = cfg.catalog_path
    if catalog_path.exists():
        with catalog_path.open(encoding="utf-8") as fh:
            data = json.load(fh)
        for i, ph in enumerate(data.get("phones", [])):
            errs = validate(ph, "phone_candidate", strict=False)
            if errs:
                failures.append(f"catalog phone[{i}] {ph.get('phone_id')}: {'; '.join(errs)}")
        log.info("catalog OK: %d phones", len(data.get("phones", [])))
    else:
        failures.append(f"catalog missing: {catalog_path}")

    # 4. run the pipeline on each persona and validate the recommendation
    from .orchestrator import advise
    personas_path = cfg.personas_path
    with personas_path.open(encoding="utf-8") as fh:
        personas = json.load(fh)["personas"]
    for p in personas:
        req = dict(p["request"])
        req.setdefault("switching_inputs", {})
        rec = advise(req, cfg)
        errs = validate(rec, "scored_recommendation", strict=False)
        if errs:
            failures.append(f"persona {p['id']} recommendation: {'; '.join(errs)}")
        else:
            log.info("persona %s recommendation OK (top=%s)", p["id"], rec.get("top_pick"))

    if failures:
        for f in failures:
            print(f"[validate_schemas] FAIL: {f}", file=sys.stderr)
        return 1
    print("[validate_schemas] all schemas, config, catalog, and persona runs valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
