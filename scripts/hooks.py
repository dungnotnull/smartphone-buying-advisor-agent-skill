"""Hooks - lifecycle event handlers for the orchestration pipeline.

Each hook receives a ``ctx`` dict (the run context) and returns a possibly-mutated
copy. Hooks raise ``GuardrailViolation`` to abort the pipeline.
See references/hooks-and-tools.md.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Callable

from .config import Config
from .schemas import assert_valid

log = logging.getLogger("sba.hooks")


class GuardrailViolation(Exception):
    """Raised by a hook to abort the pipeline with a clear reason."""


HookFn = Callable[[dict], dict]

_HOOK_REGISTRY: dict[str, HookFn] = {}


def register(name: str) -> Callable[[HookFn], HookFn]:
    def deco(fn: HookFn) -> HookFn:
        _HOOK_REGISTRY[name] = fn
        log.debug("registered hook %s", name)
        return fn
    return deco


def run_hook(name: str, ctx: dict) -> dict:
    fn = _HOOK_REGISTRY.get(name)
    if fn is None:
        log.warning("no hook registered for '%s'; skipping", name)
        return ctx
    start = time.perf_counter()
    try:
        ctx = fn(ctx)
    except GuardrailViolation:
        raise
    except Exception as exc:  # hooks must not silently swallow fatal errors
        log.exception("hook %s raised: %s", name, exc)
        raise
    log.debug("hook %s ok in %.3fs", name, time.perf_counter() - start)
    return ctx


def _cfg(ctx: dict) -> Config:
    cfg = ctx.get("config")
    if cfg is None:
        raise GuardrailViolation("context missing 'config'")
    return cfg


@register("pre_elicit")
def pre_elicit(ctx: dict) -> dict:
    """Load persona priors + default weights so elicitation can fall back."""
    cfg = _cfg(ctx)
    ctx.setdefault("default_weights", cfg.get("default_weights", default={}))
    ctx.setdefault("persona_priors_loaded", True)
    return ctx


@register("post_elicit")
def post_elicit(ctx: dict) -> dict:
    """Validate the buyer_profile against its schema."""
    cfg = _cfg(ctx)
    profile = ctx.get("buyer_profile")
    if profile is None:
        raise GuardrailViolation("elicitation produced no buyer_profile")
    assert_valid(profile, "buyer_profile", cfg)
    weights = profile.get("priorities", {}).get("weights", {})
    wsum = sum(float(v) for v in weights.values()) if weights else 0
    if wsum <= 0:
        raise GuardrailViolation("buyer_profile weights sum to zero")
    # PR-16 weight coherence check
    from .scoring import validate_weights
    top3 = profile.get("priorities", {}).get("top3", [])
    chk = validate_weights(weights, top3=top3)
    if not chk["coherent"]:
        for w in chk["warnings"]:
            profile.setdefault("assumptions", {})[f"weights.{w[:40]}"] = "incoherent-weights-warning"
        log.warning("post_elicit weight coherence: %s", chk["warnings"])
    log.info("post_elicit: profile '%s' valid (depth=%s, %d assumptions, weights_coherent=%s)",
             profile.get("profile_id"), profile.get("elicitation_depth"),
             len(profile.get("assumptions", {})), chk["coherent"])
    return ctx


@register("pre_score")
def pre_score(ctx: dict) -> dict:
    """Load + filter the catalog, run the Kano must-be gate."""
    from .catalog import filter_candidates, load_catalog
    from .scoring import kano_must_be_gate

    cfg = _cfg(ctx)
    profile = ctx["buyer_profile"]
    phones = load_catalog(cfg)
    max_candidates = int(cfg.flag("max_candidates_considered") or 12)
    budget_max = profile.get("constraints", {}).get("budget", {}).get("max")
    ecosystem = profile.get("constraints", {}).get("ecosystem", "any")
    must_haves = profile.get("constraints", {}).get("must_haves", [])
    filtered = filter_candidates(
        phones,
        budget_max=budget_max,
        ecosystem=None if ecosystem == "any" else ecosystem,
        must_haves=must_haves,
    )
    if not filtered:
        raise GuardrailViolation(
            "no candidates survived catalog pre-filter (budget/ecosystem/must-have). "
            "Ask the buyer to relax budget or ecosystem."
        )
    horizon = int(profile.get("ownership", {}).get("horizon_years", 3))
    passing, disqualified = kano_must_be_gate(filtered, profile, ownership_horizon_years=horizon)
    ctx["candidates"] = passing[:max_candidates]
    ctx["disqualified"] = disqualified
    ctx["all_candidates_raw"] = {ph["phone_id"]: ph for ph in filtered}
    log.info("pre_score: %d passed pre-filter, %d passed must-be, %d disqualified",
             len(filtered), len(passing), len(disqualified))
    return ctx


@register("post_score")
def post_score(ctx: dict) -> dict:
    """Enforce min-candidate count and compute spec_flag."""
    from .scoring import compute_spec_flag

    cfg = _cfg(ctx)
    scored = ctx.get("scored_candidates", [])
    min_c = int(cfg.get("agents", "scoring", "min_candidates_for_mcda", default=2) or 2)
    if len(scored) < min_c:
        ctx["spec_flag"] = None
        log.info("post_score: fewer than %d scored; no composite ranking", min_c)
        return ctx
    profile = ctx["buyer_profile"]
    top3 = profile.get("priorities", {}).get("top3", [])
    top_criterion = top3[0] if top3 else None
    budget_max = profile.get("constraints", {}).get("budget", {}).get("max")
    ctx["spec_flag"] = compute_spec_flag(
        scored,
        ctx.get("all_candidates_raw", {}),
        top_criterion,
        buyer_max_budget=budget_max,
    )
    return ctx


@register("pre_recommend")
def pre_recommend(ctx: dict) -> dict:
    """Load output-template settings (top_k, runner-up, trade-off requirement)."""
    cfg = _cfg(ctx)
    ctx.setdefault("top_k", int(cfg.get("agents", "recommendation", "top_k", default=3) or 3))
    ctx.setdefault("include_runner_up", bool(cfg.get("agents", "recommendation", "include_runner_up", default=True)))
    ctx.setdefault("require_trade_off_section", bool(cfg.get("agents", "recommendation", "require_trade_off_section", default=True)))
    return ctx


@register("post_recommend")
def post_recommend(ctx: dict) -> dict:
    """Run guardrail_check, enforce top_k, ensure disclaimer present."""
    from .tools import guardrail_check

    cfg = _cfg(ctx)
    rec = ctx.get("recommendation")
    if rec is None:
        raise GuardrailViolation("recommendation sub-agent produced no recommendation")
    top_k = int(ctx.get("top_k", 3))
    if len(rec.get("scored_candidates", [])) > top_k:
        rec["scored_candidates"] = rec["scored_candidates"][:top_k]
    report = guardrail_check(rec, cfg)
    rec["guardrail_report"] = report
    if not report["passed"]:
        raise GuardrailViolation("; ".join(report["violations"]))
    assert_valid(rec, "scored_recommendation", cfg)
    log.info("post_recommend: guardrails passed, %d finalists", len(rec["scored_candidates"]))
    return ctx


@register("on_error")
def on_error(ctx: dict) -> dict:
    """Graceful fallback: build a degraded recommendation explaining the failure."""
    err = ctx.get("error")
    log.error("on_error fallback triggered: %s", err)
    profile = ctx.get("buyer_profile")
    profile_id = profile.get("profile_id", "unknown") if profile else "unknown"
    ctx["recommendation"] = {
        "recommendation_id": f"degraded-{profile_id}",
        "buyer_profile_id": profile_id,
        "methodology": {
            "model": "degraded-fallback",
            "principles": [],
            "weight_source": "n/a",
            "notes": [f"Pipeline failed: {err}", "Returned a partial/degraded result."],
        },
        "scored_candidates": [],
        "top_pick": None,
        "runner_up": None,
        "trade_offs": [],
        "spec_flag": None,
        "disqualified": ctx.get("disqualified", []),
        "assumptions": [],
        "disclaimer": (
            "A degraded recommendation was returned after an error. "
            "Please retry; if it persists, see the guardrails reference."
        ),
        "guardrail_report": {"passed": False, "violations": [str(err)]},
        "generated_at": _now_iso(),
    }
    return ctx


def _now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()

