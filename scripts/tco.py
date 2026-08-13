"""Total Cost of Ownership & ecosystem switching-cost engine.

Operationalizes references/tco-ecosystem.md. Pure logic, unit-testable.
"""
from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger("sba.tco")

# Conservative trade-in retention curve (age_years -> retention fraction).
TRADE_IN_RETENTION = {1: 0.55, 2: 0.40, 3: 0.28, 4: 0.18, 5: 0.10}

# Flat cost defaults (USD). Tunable via config in the orchestrator.
DEFAULT_LEARNING_CURVE_COST = 25.0
DEFAULT_DATA_LOSS_COST = 20.0
DEFAULT_AVG_PAID_APP_PRICE = 5.0


def _trade_in_retention(phone: dict, age_years: int) -> float:
    override = phone.get("tco_inputs", {}).get("trade_in_retention_override", {})
    if str(age_years) in override:
        return float(override[str(age_years)])
    if age_years in override:
        return float(override[age_years])
    # linear interpolation between known points; clamp to endpoints
    if age_years <= min(TRADE_IN_RETENTION):
        return TRADE_IN_RETENTION[min(TRADE_IN_RETENTION)]
    if age_years >= max(TRADE_IN_RETENTION):
        return TRADE_IN_RETENTION[max(TRADE_IN_RETENTION)]
    lower = max(k for k in TRADE_IN_RETENTION if k <= age_years)
    upper = min(k for k in TRADE_IN_RETENTION if k >= age_years)
    if lower == upper:
        return TRADE_IN_RETENTION[lower]
    frac = (age_years - lower) / (upper - lower)
    return TRADE_IN_RETENTION[lower] + frac * (TRADE_IN_RETENTION[upper] - TRADE_IN_RETENTION[lower])


def switching_cost(
    phone: dict,
    buyer_profile: dict,
    *,
    paid_app_count: int | None = None,
    incompatible_accessory_value: float | None = None,
    annual_subs_nonportable_usd: float | None = None,
    months_remaining_on_annual_subs: int | None = None,
    learning_curve_cost: float = DEFAULT_LEARNING_CURVE_COST,
    data_loss_cost: float = DEFAULT_DATA_LOSS_COST,
    avg_paid_app_price: float = DEFAULT_AVG_PAID_APP_PRICE,
) -> dict:
    """Compute switching cost in USD when moving from current ecosystem to phone's.

    Returns a breakdown dict. Cost is 0 when ecosystems match.
    """
    current = buyer_profile.get("constraints", {}).get("current_ecosystem", "unknown")
    target = phone.get("ecosystem")
    if current in (None, "none", "unknown") or current == target:
        return {
            "app_repurchase": 0.0,
            "accessory_replacement": 0.0,
            "subscription_continuity": 0.0,
            "learning_curve": 0.0,
            "data_continuity_loss": 0.0,
            "total": 0.0,
            "switched": False,
        }

    app_repl = (paid_app_count or 0) * avg_paid_app_price
    accessory = float(incompatible_accessory_value or 0.0)
    subs = 0.0
    if annual_subs_nonportable_usd and months_remaining_on_annual_subs:
        subs = (annual_subs_nonportable_usd / 12.0) * months_remaining_on_annual_subs
    learning = learning_curve_cost
    data_loss = data_loss_cost
    total = round(app_repl + accessory + subs + learning + data_loss, 2)
    return {
        "app_repurchase": round(app_repl, 2),
        "accessory_replacement": round(accessory, 2),
        "subscription_continuity": round(subs, 2),
        "learning_curve": round(learning, 2),
        "data_continuity_loss": round(data_loss, 2),
        "total": total,
        "switched": True,
    }


def compute_tco(
    phone: dict,
    buyer_profile: dict,
    *,
    ownership_horizon_years: int,
    currency: str = "USD",
    switching_kwargs: dict | None = None,
    condition_factor: float = 0.9,
    plans_trade_in: bool = True,
) -> dict:
    """Compute full TCO per references/tco-ecosystem.md."""
    switching_kwargs = switching_kwargs or {}
    sc = switching_cost(phone, buyer_profile, **switching_kwargs)
    annual_sub = float(phone.get("tco_inputs", {}).get("annual_subscription_usd", 0.0))
    sticker = float(phone.get("price_usd", 0.0))
    repair = float(phone.get("tco_inputs", {}).get("repair_risk_usd", 0.0))

    trade_in_value = 0.0
    if plans_trade_in:
        retention = _trade_in_retention(phone, ownership_horizon_years)
        trade_in_value = round(sticker * retention * condition_factor, 2)

    subs_total = round(annual_sub * ownership_horizon_years, 2)
    tco = round(sticker + sc["total"] + subs_total - trade_in_value + repair, 2)
    annualized = round(tco / ownership_horizon_years, 2)

    assumptions = []
    if sc["switched"]:
        assumptions.append(
            f"Switching cost estimated ({sc['total']} {currency}); override paid_app_count/accessory/subs for precision."
        )
    if not plans_trade_in:
        assumptions.append("plans_trade_in=false; trade-in credit set to 0.")
    assumptions.append(
        f"Trade-in retention interpolated at {ownership_horizon_years} yr; condition_factor={condition_factor}."
    )
    assumptions.append(f"Annual subscription assumed {annual_sub} {currency}/yr (catalog value).")
    assumptions.append(f"Repair risk assumed {repair} {currency} (catalog value).")

    return {
        "currency": currency,
        "sticker_price": round(sticker, 2),
        "switching_cost": round(sc["total"], 2),
        "subscriptions_total": subs_total,
        "expected_trade_in": trade_in_value,
        "expected_repair": round(repair, 2),
        "tco": tco,
        "annualized_tco": annualized,
        "switching_breakdown": {
            "app_repurchase": sc["app_repurchase"],
            "accessory_replacement": sc["accessory_replacement"],
            "subscription_continuity": sc["subscription_continuity"],
            "learning_curve": sc["learning_curve"],
            "data_continuity_loss": sc["data_continuity_loss"],
        },
        "assumptions": assumptions,
    }
