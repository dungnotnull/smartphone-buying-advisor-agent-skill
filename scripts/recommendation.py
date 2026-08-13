"""Recommendation sub-agent: pick top_k, render trade-offs, compose output."""
from __future__ import annotations

import logging
from typing import Any

from .config import Config

log = logging.getLogger("sba.recommendation")


def _evidence_for(phone: dict, dimension: str) -> str:
    specs = phone.get("specs", {})
    support = phone.get("support", {})
    if dimension == "performance":
        return f"performance_score {specs.get('performance_score')}/100"
    if dimension == "camera":
        return f"camera_score {specs.get('camera_score')}/100, sensor {specs.get('main_sensor_size', 'n/a')}"
    if dimension == "battery":
        return f"{specs.get('battery_hours')}h mixed-use, {specs.get('charge_watts')}W charge"
    if dimension == "display":
        return f"display_score {specs.get('display_score')}/100, {specs.get('panel_type')}, {specs.get('refresh_hz_max')}Hz"
    if dimension == "software_longevity":
        return f"{support.get('os_update_years')}yr OS / {support.get('security_update_years')}yr security"
    if dimension == "ecosystem_fit":
        return f"ecosystem {phone.get('ecosystem')}, switching cost {phone.get('_switching_cost', 0):.0f} {phone.get('_currency','USD')}"
    if dimension == "price_value":
        return f"price {phone.get('price_usd')} {phone.get('_currency','USD')}"
    return ""


def _trade_off_dimension(top_criterion: str | None) -> str:
    return top_criterion or "performance"


def build_trade_offs(
    scored: list[dict],
    raw_by_id: dict[str, dict],
    top_criterion: str | None,
    buyer_max_budget: float | None,
) -> list[dict]:
    """Pick 2-3 decision-relevant trade-offs between the top two finalists."""
    if len(scored) < 2:
        return []
    a = scored[0]
    b = scored[1]
    ph_a = raw_by_id.get(a["phone_id"], {})
    ph_b = raw_by_id.get(b["phone_id"], {})
    dims = []
    if top_criterion and top_criterion != "ecosystem_fit":
        dims.append(top_criterion)
    # add the criterion where the winner most exceeds the runner-up
    diffs = []
    for c, ua in a["criterion_utilities"].items():
        ub = b["criterion_utilities"].get(c, 0)
        diffs.append((c, ua - ub))
    diffs.sort(key=lambda x: abs(x[1]), reverse=True)
    for c, _ in diffs:
        if c not in dims and c != "ecosystem_fit":
            dims.append(c)
        if len(dims) >= 3:
            break

    trade_offs: list[dict] = []
    for dim in dims[:3]:
        ua = a["criterion_utilities"].get(dim, 0)
        ub = b["criterion_utilities"].get(dim, 0)
        winner_id = a["phone_id"] if ua >= ub else b["phone_id"]
        loser_id = b["phone_id"] if winner_id == a["phone_id"] else a["phone_id"]
        winner_phone = raw_by_id.get(winner_id, {})
        loser_phone = raw_by_id.get(loser_id, {})
        gain = _evidence_for(winner_phone, dim)
        loss = _evidence_for(loser_phone, dim)
        trade_offs.append({
            "dimension": dim,
            "winner": winner_id,
            "trade_off": (
                f"{raw_by_id.get(winner_id, {}).get('name', winner_id)} wins on {dim} "
                f"({gain}) but you give up {dim} headroom versus "
                f"{raw_by_id.get(loser_id, {}).get('name', loser_id)} ({loss})."
            ),
            "evidence": f"winner: {gain}; runner-up: {loss}",
            "principle": "PR-08",
        })
    return trade_offs


def render(scored: list[dict], profile: dict, ctx: dict, disqualified: list[dict]) -> dict:
    """Compose the final recommendation using the render_recommendation tool."""
    from .tools import render_recommendation
    cfg: Config = ctx["config"]
    raw_by_id = ctx.get("all_candidates_raw", {})
    top3 = profile.get("priorities", {}).get("top3", [])
    top_criterion = top3[0] if top3 else None
    budget_max = profile.get("constraints", {}).get("budget", {}).get("max")
    trade_offs = build_trade_offs(scored, raw_by_id, top_criterion, budget_max)
    extra_assumptions: list[str] = []
    methodology_notes: list[str] = []
    methodology_notes.append("Multi-criteria model (not single rating): smartphones are multi-attribute; a single score hides the trade-off structure (PR-26).")
    methodology_notes.append("Composite assumes additive utilities (PR-15); ranking robustness is quantified by TOPSIS + weight perturbation.")
    if profile.get("prior_persona") in ("P-MINIMALIST", "P-BUSINESS") or "software_longevity" in (top3 or []):
        methodology_notes.append("Update-commitment years and repairability surfaced as trust/sustainability signals (PR-27/PR-28).")
    if profile.get("priorities", {}).get("source") == "default":
        extra_assumptions.append("weights: used config.default_weights (no priorities stated)")
        methodology_notes.append("AHP-light weighting simplified to top-3 ranking (PR-05).")
    rec = render_recommendation(
        {
            "buyer_profile": profile,
            "scored_candidates": scored,
            "trade_offs": trade_offs,
            "disqualified": disqualified,
            "spec_flag": ctx.get("spec_flag"),
            "extra_assumptions": extra_assumptions,
            "methodology_notes": methodology_notes,
        },
        ctx,
    )
    return rec

