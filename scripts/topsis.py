"""TOPSIS cross-validation (PR-13).

A second, independent MCDA method run alongside the weighted-sum composite.
TOPSIS ranks alternatives by closeness to the ideal point and distance from the
negative-ideal point. Agreement with the weighted-sum winner is a robustness
signal; disagreement means the ranking is method-sensitive (PR-13/PR-15).
"""
from __future__ import annotations

import math
from typing import Iterable

from .scoring import CRITERIA


def _normalized_weighted_matrix(
    candidates: list[dict],
    weights: dict[str, float],
    *,
    buyer_max_budget: float | None,
    switching_costs: dict[str, float] | None,
) -> dict[str, dict[str, float]]:
    """Build the normalized × weighted decision matrix using the same raw values
    as the weighted-sum scorer (vector normalization per TOPSIS convention)."""
    from .scoring import _raw_criterion

    raws: dict[str, dict[str, float]] = {}
    for ph in candidates:
        pid = ph["phone_id"]
        raws[pid] = {c: _raw_criterion(ph, c, buyer_max_budget) for c in CRITERIA}
    if switching_costs:
        max_sc = max(switching_costs.values()) if switching_costs else 0.0
        for pid, sc in switching_costs.items():
            if pid in raws:
                raws[pid]["ecosystem_fit"] = max_sc - float(sc) if max_sc > 0 else 0.0

    # vector normalization: r_ij / sqrt(sum_i r_ij^2)
    norm: dict[str, dict[str, float]] = {pid: {} for pid in raws}
    for c in CRITERIA:
        denom = math.sqrt(sum(v[c] ** 2 for v in raws.values())) or 1.0
        for pid in raws:
            norm[pid][c] = raws[pid][c] / denom

    w = {c: float(weights.get(c, 0.0)) for c in CRITERIA}
    return {pid: {c: norm[pid][c] * w[c] for c in CRITERIA} for pid in norm}


def topsis_rank(
    candidates: list[dict],
    weights: dict[str, float],
    *,
    buyer_max_budget: float | None = None,
    switching_costs: dict[str, float] | None = None,
) -> list[dict]:
    """Return candidates ranked by TOPSIS closeness (desc).

    Output items: {phone_id, name, topsis_closeness, ideal_distance, nadir_distance}
    """
    if not candidates:
        return []
    mat = _normalized_weighted_matrix(candidates, weights,
                                      buyer_max_budget=buyer_max_budget,
                                      switching_costs=switching_costs)
    # ideal (best) and negative-ideal (worst) per criterion
    ideal = {c: max(mat[pid][c] for pid in mat) for c in CRITERIA}
    nadir = {c: min(mat[pid][c] for pid in mat) for c in CRITERIA}

    rows: list[dict] = []
    for ph in candidates:
        pid = ph["phone_id"]
        d_plus = math.sqrt(sum((mat[pid][c] - ideal[c]) ** 2 for c in CRITERIA))
        d_minus = math.sqrt(sum((mat[pid][c] - nadir[c]) ** 2 for c in CRITERIA))
        closeness = d_minus / (d_plus + d_minus) if (d_plus + d_minus) > 0 else 0.0
        rows.append({
            "phone_id": pid,
            "name": ph.get("name"),
            "topsis_closeness": round(closeness, 4),
            "ideal_distance": round(d_plus, 4),
            "nadir_distance": round(d_minus, 4),
        })
    rows.sort(key=lambda r: r["topsis_closeness"], reverse=True)
    return rows


def cross_validate(weighted_winner_id: str, topsis_rows: list[dict]) -> dict:
    """Report agreement between the weighted-sum winner and the TOPSIS winner."""
    if not topsis_rows:
        return {"agreement": True, "topsis_winner": None, "weighted_winner": weighted_winner_id,
                "topsis_rank_of_weighted_winner": None, "note": "no candidates for TOPSIS"}
    topsis_winner = topsis_rows[0]["phone_id"]
    rank = next(i + 1 for i, r in enumerate(topsis_rows) if r["phone_id"] == weighted_winner_id)
    agreement = topsis_winner == weighted_winner_id
    return {
        "agreement": agreement,
        "topsis_winner": topsis_winner,
        "weighted_winner": weighted_winner_id,
        "topsis_rank_of_weighted_winner": rank,
        "note": "Methods agree on the top pick." if agreement else
                f"TOPSIS prefers {topsis_rows[0]['name']} (rank {rank} by weighted-sum). "
                f"Ranking is method-sensitive — present with lower confidence (PR-13/PR-15).",
    }
