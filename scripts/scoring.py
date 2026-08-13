"""MCDA weighted-scoring engine.

Operationalizes references/mcda-scoring.md and references/kano-model.md.
This module is pure logic (no LLM calls) and is unit-testable.
"""
from __future__ import annotations

import logging
import math
from typing import Any, Iterable

log = logging.getLogger("sba.scoring")

CRITERIA = (
    "performance",
    "camera",
    "battery",
    "display",
    "software_longevity",
    "ecosystem_fit",
    "price_value",
)


class KanoDisqualification(Exception):
    """Carries the disqualified candidate list out of the must-be gate."""


def _normalize_weights(weights: dict[str, float]) -> dict[str, float]:
    total = sum(float(weights.get(c, 0.0)) for c in CRITERIA)
    if total <= 0:
        raise ValueError("weights sum to zero; cannot normalize")
    return {c: float(weights.get(c, 0.0)) / total for c in CRITERIA}


def derive_weights_from_top3(
    top3: list[str], defaults: dict[str, float]
) -> tuple[dict[str, float], str]:
    """Return (weights, source). See references/mcda-scoring.md Â§'Deriving weights'."""
    if not top3:
        log.info("no top3 provided; using default weights")
        return _normalize_weights({c: float(defaults.get(c, 0.0)) for c in CRITERIA}), "default"

    raw: dict[str, float] = {}
    for rank, crit in enumerate(top3):
        if crit not in CRITERIA:
            raise ValueError(f"unknown criterion in top3: {crit}")
        raw[crit] = float(len(top3) - rank)  # 3,2,1
    # non-ranked criteria get 0.5 so trade-offs aren't hidden
    for c in CRITERIA:
        raw.setdefault(c, 0.5)
    weights = _normalize_weights(raw)
    return weights, "elicited_top3"


def _raw_criterion(phone: dict, criterion: str, buyer_max_budget: float | None) -> float:
    """Extract the raw value for a criterion. See references/mcda-scoring.md table."""
    specs = phone.get("specs", {})
    support = phone.get("support", {})
    if criterion == "performance":
        return float(specs.get("performance_score", 0))
    if criterion == "camera":
        return float(specs.get("camera_score", 0))
    if criterion == "battery":
        return float(specs.get("battery_hours", 0))
    if criterion == "display":
        return float(specs.get("display_score", 0))
    if criterion == "software_longevity":
        # max of os/security update years as the support horizon
        return float(max(support.get("os_update_years", 0), support.get("security_update_years", 0)))
    if criterion == "ecosystem_fit":
        # Lower switching cost is better. The actual switching cost is computed
        # in tco.py; here we use 0 as baseline and let post_score inject the
        # real inverted value. For the pure-MCDA pass we use support horizon
        # as a proxy (longer support -> more ecosystem stickiness value).
        return float(max(support.get("os_update_years", 0), support.get("security_update_years", 0)))
    if criterion == "price_value":
        if buyer_max_budget and buyer_max_budget > 0:
            price = float(phone.get("price_usd", 0))
            return max(0.0, (buyer_max_budget - price) / buyer_max_budget) * 100.0
        return 50.0
    raise ValueError(f"unknown criterion: {criterion}")


def kano_must_be_gate(
    candidates: list[dict],
    buyer_profile: dict,
    *,
    ownership_horizon_years: int,
) -> tuple[list[dict], list[dict]]:
    """Split candidates into (passing, disqualified) via the must-be gate.

    Baseline must-bes (see references/kano-model.md):
      - security_update_years >= ownership horizon (or >= 3 default)
      - not EOL
    Plus buyer-specific must_haves (feature keys).
    """
    required_security = max(ownership_horizon_years, 3)
    must_haves = buyer_profile.get("constraints", {}).get("must_haves", []) or []
    passing: list[dict] = []
    disqualified: list[dict] = []
    for ph in candidates:
        fails: list[str] = []
        support = ph.get("support", {})
        sec = float(support.get("security_update_years", 0))
        if sec < required_security:
            fails.append(f"security_update_years={sec} < {required_security}")
        if support.get("eol", False):
            fails.append("device is EOL")
        # buyer must-haves: simple feature-key checks (specs.* or top-level)
        specs = ph.get("specs", {})
        for req in must_haves:
            parts = req.split(".")
            node: object = ph
            for part in parts:
                if isinstance(node, dict) and part in node:
                    node = node[part]
                else:
                    node = None
                    break
            if isinstance(node, bool) and not node:
                fails.append(req)
            elif node in (None, "", []):
                fails.append(req)
            elif isinstance(node, (int, float)) and node <= 0:
                fails.append(req)
        if fails:
            disqualified.append({
                "phone_id": ph.get("phone_id"),
                "name": ph.get("name"),
                "failed_requirements": fails,
                "class": "must-be",
            })
        else:
            passing.append(ph)
    return passing, disqualified


def score_candidates(
    candidates: list[dict],
    weights: dict[str, float],
    *,
    buyer_max_budget: float | None = None,
    score_precision: int = 2,
    switching_costs: dict[str, float] | None = None,
) -> list[dict]:
    """Run weighted MCDA. Returns scored candidate dicts (sorted desc)."""
    if len(candidates) < 1:
        return []
    w = _normalize_weights(weights)

    # Compute raw values per criterion per phone
    raws: dict[str, dict[str, float]] = {}
    for ph in candidates:
        pid = ph["phone_id"]
        raws[pid] = {c: _raw_criterion(ph, c, buyer_max_budget) for c in CRITERIA}

    # Override ecosystem_fit raw with inverted switching cost when provided
    if switching_costs:
        max_sc = max(switching_costs.values()) if switching_costs.values() else 0.0
        for pid, sc in switching_costs.items():
            if pid in raws:
                raws[pid]["ecosystem_fit"] = max_sc - float(sc) if max_sc > 0 else 0.0

    # Normalize per criterion across the candidate set
    utilities: dict[str, dict[str, float]] = {}
    for c in CRITERIA:
        vals = {pid: raws[pid][c] for pid in raws}
        vmin = min(vals.values())
        vmax = max(vals.values())
        if math.isclose(vmax, vmin):
            for pid in raws:
                utilities.setdefault(pid, {})[c] = 50.0
        else:
            span = vmax - vmin
            for pid, v in vals.items():
                utilities.setdefault(pid, {})[c] = round(((v - vmin) / span) * 100.0, score_precision)

    scored: list[dict] = []
    for ph in candidates:
        pid = ph["phone_id"]
        cu = utilities[pid]
        composite = round(sum(w[c] * cu[c] for c in CRITERIA), score_precision)
        scored.append({
            "phone_id": pid,
            "name": ph.get("name"),
            "composite_score": composite,
            "criterion_utilities": cu,
            "weights_used": w,
            "tco": ph.get("_tco", None),
            "benchmark_confidence": ph.get("benchmark_confidence", "estimated"),
            "delighters": ph.get("delighters", []),
        })
    scored.sort(key=lambda s: s["composite_score"], reverse=True)
    return scored


def compute_spec_flag(
    scored: list[dict],
    raw_phone_by_id: dict[str, dict],
    top_criterion: str | None,
    *,
    buyer_max_budget: float | None,
) -> dict | None:
    """If the top-spec phone (on the buyer's top criterion) != composite winner,
    emit a spec_flag dict (PR-04/08)."""
    if len(scored) < 2 or not top_criterion:
        return None
    # find top raw on that criterion
    best_pid = None
    best_val = -math.inf
    for pid, ph in raw_phone_by_id.items():
        v = _raw_criterion(ph, top_criterion, buyer_max_budget)
        if v > best_val:
            best_val = v
            best_pid = pid
    winner = scored[0]["phone_id"]
    if best_pid and best_pid != winner:
        return {
            "top_spec_phone": best_pid,
            "top_spec_criterion": top_criterion,
            "composite_winner": winner,
            "message": (
                f"Highest {top_criterion} phone ({raw_phone_by_id[best_pid].get('name')}) "
                f"scored lower overall because other weighted criteria trade off against it. "
                f"See the trade-offs section."
            ),
        }
    return None


class WeightCoherenceError(ValueError):
    """Raised when elicited weights are incoherent (PR-16)."""


def validate_weights(weights: dict[str, float], *, top3: list[str] | None = None) -> dict:
    """PR-16 coherence check. A single criterion carrying > 0.6 of total weight
    is incoherent unless it is the buyer's stated #1 priority.

    Returns {coherent: bool, warnings: [...]}.
    """
    w = _normalize_weights(weights) if weights else {}
    warnings: list[str] = []
    coherent = True
    for c in CRITERIA:
        share = w.get(c, 0.0)
        if share > 0.6 and not (top3 and top3 and top3[0] == c):
            warnings.append(
                f"criterion '{c}' carries {share:.0%} of weight but is not the "
                f"stated #1 priority — likely incoherent elicitation."
            )
            coherent = False
    if w and sum(w.values()) < 0.999:
        warnings.append("weights do not sum to 1 after normalization.")
    return {"coherent": coherent, "warnings": warnings}
