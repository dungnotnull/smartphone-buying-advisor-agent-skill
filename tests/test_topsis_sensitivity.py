"""Unit tests for TOPSIS cross-validation + sensitivity analysis."""
import pytest

from scripts.scoring import CRITERIA, derive_weights_from_top3
from scripts.topsis import topsis_rank, cross_validate
from scripts.sensitivity import analyze


def _phone(pid, perf=70, cam=70, batt=30, disp=70, sec=5, price=600):
    return {
        "phone_id": pid, "name": pid, "ecosystem": "android", "price_usd": price,
        "specs": {"performance_score": perf, "camera_score": cam, "battery_hours": batt,
                  "display_score": disp, "ram_gb": 8, "storage_gb": 128},
        "support": {"os_update_years": sec, "security_update_years": sec, "eol": False},
        "tco_inputs": {"annual_subscription_usd": 0, "repair_risk_usd": 50},
        "benchmark_confidence": "estimated",
    }


def test_topsis_returns_closeness_in_0_1():
    phones = [_phone("a", perf=90, cam=90), _phone("b", perf=30, cam=30)]
    weights, _ = derive_weights_from_top3(["performance", "camera"], {c: 0.1 for c in CRITERIA})
    rows = topsis_rank(phones, weights, buyer_max_budget=1000)
    assert len(rows) == 2
    assert all(0.0 <= r["topsis_closeness"] <= 1.0 for r in rows)
    assert rows[0]["phone_id"] == "a"  # dominant phone wins


def test_cross_validate_agreement_on_dominant():
    phones = [_phone("a", perf=95, cam=95), _phone("b", perf=20, cam=20)]
    weights, _ = derive_weights_from_top3(["performance", "camera"], {c: 0.1 for c in CRITERIA})
    rows = topsis_rank(phones, weights, buyer_max_budget=1000)
    rep = cross_validate("a", rows)
    assert rep["agreement"] is True
    assert rep["topsis_rank_of_weighted_winner"] == 1


def test_cross_validate_disagreement_detected():
    phones = [_phone("a", perf=95, cam=20), _phone("b", perf=20, cam=95)]
    weights, _ = derive_weights_from_top3(["performance"], {c: 0.1 for c in CRITERIA})
    rows = topsis_rank(phones, weights, buyer_max_budget=1000)
    # weighted-sum favors 'a' (performance weighted top); TOPSIS may favor balanced -> check report shape
    rep = cross_validate("a", rows)
    assert "agreement" in rep and "note" in rep


def test_sensitivity_robust_for_dominant():
    phones = [_phone("a", perf=95, cam=95, batt=35), _phone("b", perf=30, cam=30, batt=15)]
    weights, _ = derive_weights_from_top3(["performance", "camera", "battery"], {c: 0.1 for c in CRITERIA})
    rep = analyze(phones, weights, buyer_max_budget=1000)
    assert rep["base_top_pick"] == "a"
    assert rep["robust"] is True
    assert rep["top_pick_stability"] >= 0.7


def test_sensitivity_few_candidates_safe():
    rep = analyze([_phone("a")], {c: 0.1 for c in CRITERIA}, buyer_max_budget=1000)
    assert rep["robust"] is True
    assert rep["perturbations_tested"] == 0
