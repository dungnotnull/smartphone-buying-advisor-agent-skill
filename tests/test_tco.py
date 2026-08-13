"""Unit tests for TCO + switching cost."""
import pytest

from scripts.tco import compute_tco, switching_cost, _trade_in_retention, TRADE_IN_RETENTION


def _phone(ecosystem="android", price=700, sub=30, repair=150):
    return {
        "phone_id": "p", "name": "P", "ecosystem": ecosystem, "price_usd": price,
        "specs": {}, "support": {"os_update_years": 5, "security_update_years": 5, "eol": False},
        "tco_inputs": {"annual_subscription_usd": sub, "repair_risk_usd": repair},
    }


def _profile(current="android"):
    return {"constraints": {"current_ecosystem": current, "currency": "USD"},
            "ownership": {"horizon_years": 3, "plans_trade_in": True}}


def test_switching_cost_zero_when_same_ecosystem():
    sc = switching_cost(_phone("android"), _profile("android"))
    assert sc["total"] == 0.0
    assert sc["switched"] is False


def test_switching_cost_sums_components():
    sc = switching_cost(_phone("ios"), _profile("android"),
                        paid_app_count=10, incompatible_accessory_value=200,
                        annual_subs_nonportable_usd=120, months_remaining_on_annual_subs=6)
    assert sc["switched"] is True
    assert sc["app_repurchase"] == pytest.approx(50.0)  # 10 * default 5
    assert sc["accessory_replacement"] == 200.0
    assert sc["subscription_continuity"] == pytest.approx(60.0)  # 120/12*6
    assert sc["learning_curve"] > 0
    assert sc["total"] == pytest.approx(50 + 200 + 60 + 25 + 20)


def test_tco_includes_switching_and_subs_and_tradein():
    ph = _phone("ios", price=999, sub=36, repair=220)
    tco = compute_tco(ph, _profile("android"), ownership_horizon_years=3,
                      switching_kwargs={"paid_app_count": 12, "incompatible_accessory_value": 250})
    assert tco["sticker_price"] == 999
    assert tco["switching_cost"] > 0
    assert tco["subscriptions_total"] == pytest.approx(108.0)
    assert tco["expected_trade_in"] > 0  # iPhone override present
    assert tco["tco"] > tco["sticker_price"]  # costs exceed trade-in here
    assert tco["annualized_tco"] == pytest.approx(tco["tco"] / 3, rel=1e-6)
    assert tco["currency"] == "USD"


def test_tco_zero_trade_in_when_not_planning_trade():
    ph = _phone("android", price=500)
    tco = compute_tco(ph, _profile("android"), ownership_horizon_years=3)
    # same ecosystem -> switching 0
    assert tco["switching_cost"] == 0
    # plans_trade_in True by default -> some trade-in; flip it
    tco2 = compute_tco(ph, _profile("android"), ownership_horizon_years=3, plans_trade_in=False)
    assert tco2["expected_trade_in"] == 0


def test_trade_in_retention_monotonic_decreasing():
    rets = [TRADE_IN_RETENTION[k] for k in sorted(TRADE_IN_RETENTION)]
    assert rets == sorted(rets, reverse=True)


def test_trade_in_retention_clamps_and_interpolates():
    assert _trade_in_retention(_phone(), 1) == pytest.approx(0.55)
    # interpolation between year 3 (0.28) and 4 (0.18) at 3.5 -> ~0.23
    assert _trade_in_retention(_phone(), 3.5) == pytest.approx(0.23, abs=0.01)
    # beyond max -> clamps to last
    assert _trade_in_retention(_phone(), 99) == pytest.approx(0.10)
