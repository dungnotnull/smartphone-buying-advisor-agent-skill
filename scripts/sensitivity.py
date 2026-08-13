"""Sensitivity / robustness analysis (PR-13, PR-15, PR-19).

Perturbs the buyer's weights ±20% (and ±10%) and re-runs the weighted-sum
scoring to see whether the top pick is stable. A robust top pick (rank 1 across
most perturbations) strengthens the recommendation; an unstable one is
disclosed as method/weight-sensitive.
"""
from __future__ import annotations

import itertools
import logging
from typing import Any

from .scoring import CRITERIA, score_candidates

log = logging.getLogger("sba.sensitivity")


def _perturb(weights: dict[str, float], factors: tuple[float, ...]) -> dict[str, float]:
    out = {}
    for i, c in enumerate(CRITERIA):
        f = factors[i % len(factors)]
        out[c] = max(1e-6, float(weights.get(c, 0.0)) * f)
    # re-normalize
    total = sum(out.values()) or 1.0
    return {c: out[c] / total for c in CRITERIA}


def analyze(
    candidates: list[dict],
    weights: dict[str, float],
    *,
    buyer_max_budget: float | None = None,
    switching_costs: dict[str, float] | None = None,
    score_precision: int = 2,
    perturbation: float = 0.20,
    samples: int = 16,
) -> dict:
    """Run a structured weight-perturbation robustness check.

    Returns: {base_top_pick, top_pick_stability (0-1), perturbations_tested,
              distinct_top_picks, runner_up_share, robust (bool), note}.
    """
    if len(candidates) < 2:
        return {"base_top_pick": (candidates[0]["phone_id"] if candidates else None),
                "top_pick_stability": 1.0, "perturbations_tested": 0,
                "distinct_top_picks": [], "robust": True,
                "note": "fewer than 2 candidates; robustness not applicable."}

    base = score_candidates(candidates, weights, buyer_max_budget=buyer_max_budget,
                            score_precision=score_precision, switching_costs=switching_costs)
    base_top = base[0]["phone_id"]

    # deterministic structured perturbations: cycle each criterion up/down by the factor
    factors_pool = (1.0 + perturbation, 1.0 - perturbation, 1.0 + perturbation / 2, 1.0 - perturbation / 2)
    top_picks: dict[str, int] = {base_top: 1}
    tested = 0
    # rotate which criterion gets amplified
    for shift in range(len(CRITERIA)):
        for combo_idx in range(2):
            factors = []
            for i in range(len(CRITERIA)):
                idx = (i + shift) % len(factors_pool)
                factors.append(factors_pool[(idx + combo_idx) % len(factors_pool)])
            w = _perturb(weights, tuple(factors))
            sc = score_candidates(candidates, w, buyer_max_budget=buyer_max_budget,
                                  score_precision=score_precision, switching_costs=switching_costs)
            top = sc[0]["phone_id"]
            top_picks[top] = top_picks.get(top, 0) + 1
            tested += 1
            if tested >= samples:
                break
        if tested >= samples:
            break

    stability = round(top_picks.get(base_top, 0) / (tested + 1), 3)
    distinct = sorted(top_picks, key=lambda k: top_picks[k], reverse=True)
    robust = stability >= 0.7
    return {
        "base_top_pick": base_top,
        "top_pick_stability": stability,
        "perturbations_tested": tested,
        "distinct_top_picks": [{"phone_id": k, "wins": top_picks[k]} for k in distinct],
        "runner_up_share": round(top_picks.get(distinct[1], 0) / (tested + 1), 3) if len(distinct) > 1 else 0.0,
        "robust": robust,
        "note": (f"Top pick is robust (stable in {int(stability*100)}% of weight perturbations)."
                 if robust else
                 f"Top pick is weight-sensitive (only {int(stability*100)}% stable); "
                 f"present ranking with extra caution (PR-13/PR-15/PR-19)."),
    }
