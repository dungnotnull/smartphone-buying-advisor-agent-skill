"""Unit tests for the MCDA scoring engine + Kano gate + weight coherence."""
import pytest

from scripts.scoring import (
    CRITERIA, derive_weights_from_top3, kano_must_be_gate,
    score_candidates, compute_spec_flag, validate_weights, _normalize_weights,
)


def _phone(pid, perf=70, cam=70, batt=30, disp=70, sec=4, price=600):
    return {
        "phone_id": pid, "name": pid, "ecosystem": "android",
        "price_usd": price,
        "specs": {"performance_score": perf, "camera_score": cam, "battery_hours": batt,
                  "display_score": disp, "ram_gb": 8, "storage_gb": 128},
        "support": {"os_update_years": sec, "security_update_years": sec, "eol": False},
        "tco_inputs": {"annual_subscription_usd": 0, "repair_risk_usd": 50},
        "benchmark_confidence": "estimated",
    }


def test_weights_sum_to_one():
    w, src = derive_weights_from_top3(["camera", "battery", "performance"], {"performance": 0.18, "camera": 0.18, "battery": 0.18, "display": 0.12, "software_longevity": 0.1, "ecosystem_fit": 0.1, "price_value": 0.14})
    assert src == "elicited_top3"
    assert pytest.approx(sum(w.values()), abs=1e-9) == 1.0
    assert w["camera"] > w["battery"] > w["performance"]


def test_default_weights_when_no_top3():
    defaults = {c: 0.1 for c in CRITERIA}
    w, src = derive_weights_from_top3([], defaults)
    assert src == "default"
    assert pytest.approx(sum(w.values()), abs=1e-9) == 1.0


def test_kano_gate_disqualifies_low_security():
    horizon = 4
    phones = [_phone("a", sec=3), _phone("b", sec=5), _phone("c", sec=2)]
    profile = {"constraints": {"must_haves": []}}
    passing, dq = kano_must_be_gate(phones, profile, ownership_horizon_years=horizon)
    ids_pass = [p["phone_id"] for p in passing]
    assert "b" in ids_pass and "a" not in ids_pass and "c" not in ids_pass
    assert {d["phone_id"] for d in dq} == {"a", "c"}
    assert all(d["class"] == "must-be" for d in dq)


def test_kano_gate_buyer_must_have():
    phones = [_phone("a"), {**_phone("b"), "specs": {**_phone("b")["specs"], "has_headphone_jack": False}}]
    profile = {"constraints": {"must_haves": ["specs.has_headphone_jack"]}}
    passing, dq = kano_must_be_gate(phones, profile, ownership_horizon_years=3)
    # _phone() does not set has_headphone_jack -> None -> fails for both
    assert len(passing) == 0


def test_scoring_orders_by_composite_desc():
    phones = [_phone("weak", perf=30, cam=30), _phone("strong", perf=95, cam=95)]
    weights = {c: 1.0 for c in CRITERIA}  # equal -> normalized
    scored = score_candidates(phones, weights, buyer_max_budget=1000)
    assert scored[0]["phone_id"] == "strong"
    assert scored[0]["composite_score"] > scored[1]["composite_score"]
    assert 0 <= scored[0]["composite_score"] <= 100


def test_scoring_equal_criteria_yield_neutral_50():
    phones = [_phone("a", perf=70), _phone("b", perf=70)]  # identical perf
    weights = {c: 1.0 for c in CRITERIA}
    scored = score_candidates(phones, weights, buyer_max_budget=1000)
    # performance equal -> utility 50 for both
    assert scored[0]["criterion_utilities"]["performance"] == 50.0
    assert scored[1]["criterion_utilities"]["performance"] == 50.0


def test_spec_flag_fires_when_top_spec_not_winner():
    # 'cam_king' has top camera but loses overall to 'balanced'
    phones = [_phone("balanced", perf=90, cam=80, batt=35),
              _phone("cam_king", perf=40, cam=99, batt=20)]
    weights, _ = derive_weights_from_top3(["performance", "battery", "camera"],
                                          {c: 0.1 for c in CRITERIA})
    scored = score_candidates(phones, weights, buyer_max_budget=1000)
    raw = {p["phone_id"]: p for p in phones}
    flag = compute_spec_flag(scored, raw, "camera", buyer_max_budget=1000)
    assert flag is not None
    assert flag["top_spec_phone"] == "cam_king"
    assert flag["composite_winner"] == scored[0]["phone_id"]


def test_spec_flag_none_when_winner_is_top_spec():
    phones = [_phone("a", perf=95), _phone("b", perf=30)]
    weights, _ = derive_weights_from_top3(["performance"], {c: 0.1 for c in CRITERIA})
    scored = score_candidates(phones, weights, buyer_max_budget=1000)
    raw = {p["phone_id"]: p for p in phones}
    assert compute_spec_flag(scored, raw, "performance", buyer_max_budget=1000) is None


def test_validate_weights_flags_incoherent():
    weights = {"camera": 0.95, "performance": 0.01, "battery": 0.01, "display": 0.01,
               "software_longevity": 0.01, "ecosystem_fit": 0.005, "price_value": 0.005}
    chk = validate_weights(weights, top3=["performance"])
    assert not chk["coherent"]  # camera 0.95 but not #1 priority
    assert any("camera" in w for w in chk["warnings"])


def test_validate_weights_ok_when_top_weight_is_stated_priority():
    weights = {"camera": 0.8, "performance": 0.05, "battery": 0.05, "display": 0.04,
               "software_longevity": 0.02, "ecosystem_fit": 0.02, "price_value": 0.02}
    chk = validate_weights(weights, top3=["camera"])
    assert chk["coherent"]


def test_normalize_weights_rejects_zero():
    with pytest.raises(ValueError):
        _normalize_weights({c: 0.0 for c in CRITERIA})
