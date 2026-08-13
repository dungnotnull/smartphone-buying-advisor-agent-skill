"""Self-test harness: run the full pipeline on all 6 buyer personas and report.

This is the Phase-5 validation referenced in DEVELOPMENT-TASK-BY-PHASES.md.
Exits nonzero if any persona run fails guardrails or schema validation.
"""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

from .config import Config, setup_logging
from .orchestrator import advise
from .schemas import validate

log = logging.getLogger("sba.selftest")


def run_all(cfg: Config | None = None) -> list[dict]:
    cfg = cfg or Config()
    setup_logging(cfg)
    personas = json.load(open(cfg.personas_path, encoding="utf-8"))["personas"]
    results: list[dict] = []
    for p in personas:
        req = dict(p["request"])
        # switching_inputs (if present) is forwarded to the orchestrator as-is.
        rec = advise(req, cfg)
        errs = validate(rec, "scored_recommendation", strict=False)
        top = rec.get("top_pick")
        top_name = next((c["name"] for c in rec.get("scored_candidates", []) if c["phone_id"] == top), None)
        results.append({
            "persona": p["id"],
            "label": p["label"],
            "top_pick": top,
            "top_pick_name": top_name,
            "scored_count": len(rec.get("scored_candidates", [])),
            "disqualified_count": len(rec.get("disqualified", [])),
            "spec_flag": bool(rec.get("spec_flag")),
            "guardrail_passed": rec.get("guardrail_report", {}).get("passed", False),
            "schema_errors": errs,
        })
    return results


def main(argv: list[str] | None = None) -> int:
    cfg = Config()
    setup_logging(cfg)
    results = run_all(cfg)
    print(json.dumps(results, indent=2))
    failures = [r for r in results if (r["schema_errors"] or not r["guardrail_passed"])]
    print()
    for r in results:
        status = "OK " if (not r["schema_errors"] and r["guardrail_passed"]) else "FAIL"
        print(f"  [{status}] {r['persona']:<22} top={r['top_pick_name']} finalists={r['scored_count']} dq={r['disqualified_count']} specflag={r['spec_flag']}")
    if failures:
        print(f"\n[selftest] {len(failures)} persona(s) failed.")
        return 1
    print("\n[selftest] all personas passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

