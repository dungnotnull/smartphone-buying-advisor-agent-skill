"""End-to-end orchestrator: router -> elicitation -> scoring -> TCO -> recommendation.

Wires the sub-agents, hooks, and tools into a single runnable pipeline.
Production LLM calls are abstracted behind ``llm.py`` with graceful fallback;
the deterministic synthesizers keep the pipeline runnable without a network.
"""
from __future__ import annotations

import json
import logging
import uuid
from typing import Any

from .config import Config, setup_logging
from .elicitation import synthesize_profile
from .hooks import GuardrailViolation, on_error, run_hook
from .recommendation import render
from .scoring import score_candidates
from .tools import build_registry

log = logging.getLogger("sba.orchestrator")


def _attach_tco_to_candidates(ctx: dict) -> None:
    """Run the TCO engine per surviving candidate and attach to phone dicts."""
    cfg: Config = ctx["config"]
    if not cfg.flag("enable_ecosystem_tco"):
        return
    profile = ctx["buyer_profile"]
    horizon = int(profile.get("ownership", {}).get("horizon_years", 3))
    currency = profile.get("constraints", {}).get("currency", "USD")
    current_ecosystem = profile.get("constraints", {}).get("current_ecosystem", "unknown")

    from .tco import compute_tco, switching_cost

    # Forward buyer-supplied switching inputs (paid apps, accessories, subs) if present.
    sw_inputs = ctx.get("request", {}).get("switching_inputs", {}) or {}
    switching_kwargs = {
        "paid_app_count": sw_inputs.get("paid_app_count"),
        "incompatible_accessory_value": sw_inputs.get("incompatible_accessory_value"),
        "annual_subs_nonportable_usd": sw_inputs.get("annual_subs_nonportable_usd"),
        "months_remaining_on_annual_subs": sw_inputs.get("months_remaining_on_annual_subs"),
    }
    switching_costs: dict[str, float] = {}
    for ph in ctx["candidates"]:
        sc = switching_cost(ph, profile, **switching_kwargs)
        tco = compute_tco(
            ph, profile, ownership_horizon_years=horizon, currency=currency,
            switching_kwargs=switching_kwargs,
        )
        ph["_tco"] = tco
        ph["_switching_cost"] = sc["total"]
        ph["_currency"] = currency
        switching_costs[ph["phone_id"]] = sc["total"]
    ctx["switching_costs"] = switching_costs


def advise(request: dict, cfg: Config | None = None) -> dict:
    """Run the full pipeline for a structured buyer request. Returns the
    ``scored-recommendation`` JSON object (validated)."""
    cfg = cfg or Config()
    setup_logging(cfg)
    ctx: dict = {"config": cfg, "request": request, "run_id": uuid.uuid4().hex}

    try:
        # ---- Router: persona + confidence gating ----------------------------
        # In the deterministic runtime the router always proceeds (confidence
        # is implicit); an LLM-backed router would emit a clarifying question
        # below the configured threshold instead.
        ctx = run_hook("pre_elicit", ctx)

        # ---- Elicitation ---------------------------------------------------
        profile = synthesize_profile(request, cfg)
        ctx["buyer_profile"] = profile
        ctx = run_hook("post_elicit", ctx)

        # ---- Scoring: must-be gate then MCDA -------------------------------
        ctx = run_hook("pre_score", ctx)
        if not ctx["candidates"]:
            # disqualified-only path
            ctx["scored_candidates"] = []
            ctx["spec_flag"] = None
        else:
            _attach_tco_to_candidates(ctx)
            weights = profile["priorities"]["weights"]
            precision = int(cfg.get("agents", "scoring", "score_precision", default=2) or 2)
            ctx["scored_candidates"] = score_candidates(
                ctx["candidates"], weights,
                buyer_max_budget=profile.get("constraints", {}).get("budget", {}).get("max"),
                score_precision=precision,
                switching_costs=ctx.get("switching_costs"),
            )
            # PR-13/PR-15: TOPSIS cross-validation + sensitivity robustness.
            from .topsis import topsis_rank, cross_validate
            from .sensitivity import analyze as sensitivity_analyze
            budget_max = profile.get("constraints", {}).get("budget", {}).get("max")
            sw = ctx.get("switching_costs")
            trows = topsis_rank(ctx["candidates"], weights,
                               buyer_max_budget=budget_max, switching_costs=sw)
            tclose = {r["phone_id"]: r["topsis_closeness"] for r in trows}
            for sc in ctx["scored_candidates"]:
                if sc["phone_id"] in tclose:
                    sc["topsis_closeness"] = tclose[sc["phone_id"]]
            winner = ctx["scored_candidates"][0]["phone_id"] if ctx["scored_candidates"] else None
            topsis_report = cross_validate(winner, trows)
            topsis_report["topsis_rows"] = trows
            sens = sensitivity_analyze(ctx["candidates"], weights,
                                       buyer_max_budget=budget_max, switching_costs=sw,
                                       score_precision=precision)
            ctx["robustness"] = {"topsis": topsis_report, "sensitivity": sens}
        ctx = run_hook("post_score", ctx)

        # ---- Recommendation ------------------------------------------------
        ctx = run_hook("pre_recommend", ctx)
        rec = render(ctx["scored_candidates"], profile, ctx, ctx.get("disqualified", []))
        ctx["recommendation"] = rec
        ctx = run_hook("post_recommend", ctx)

        log.info("pipeline complete: run_id=%s top_pick=%s", ctx["run_id"], rec.get("top_pick"))
        return ctx["recommendation"]

    except GuardrailViolation as exc:
        log.warning("guardrail violation: %s", exc)
        ctx["error"] = f"guardrail: {exc}"
        ctx = on_error(ctx)
        return ctx["recommendation"]
    except Exception as exc:
        log.exception("pipeline error: %s", exc)
        ctx["error"] = f"{type(exc).__name__}: {exc}"
        ctx = on_error(ctx)
        return ctx["recommendation"]


def advise_from_text(text: str, **overrides: Any) -> dict:
    """Convenience: advise from a free-form user message."""
    return advise({"text": text, **overrides})

def advise_with_markdown(request: dict, cfg: "Config | None" = None) -> tuple[dict, str]:
    """Run the pipeline and return (recommendation_json, markdown_string)."""
    from .render_markdown import render_markdown
    cfg = cfg or Config()
    setup_logging(cfg)
    ctx: dict = {"config": cfg, "request": request, "run_id": uuid.uuid4().hex}
    rec = advise(request, cfg)
    # rebuild ctx raw map for the renderer (advise() doesn't expose ctx)
    from .catalog import load_catalog
    raw = {ph["phone_id"]: ph for ph in load_catalog(cfg)}
    rec["_horizon_years"] = request.get("horizon_years", 3)
    md = render_markdown(rec, raw)
    return rec, md


def main(argv=None) -> int:
    import argparse, json
    parser = argparse.ArgumentParser(description="Run the smartphone buying advisor.")
    parser.add_argument("--text", help="free-form buyer request text")
    parser.add_argument("--json", help="path to a JSON buyer request file")
    parser.add_argument("--markdown", action="store_true", help="also print Markdown output")
    args = parser.parse_args(argv)
    request = {}
    if args.json:
        request = json.load(open(args.json, encoding="utf-8-sig"))
    elif args.text:
        request = {"text": args.text}
    else:
        parser.error("provide --text or --json")
    rec, md = advise_with_markdown(request)
    print(json.dumps(rec, indent=2))
    if args.markdown:
        print("\n" + md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


