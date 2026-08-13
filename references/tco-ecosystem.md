# Ecosystem Lock-in & Total Cost of Ownership (TCO) Reference

> Operationalizes PR-06 (switching costs) and PR-12 (sticker-price vs TCO re-framing). Used by the **ecosystem/tco sub-agent** and the `compute_tco` tool.

## What "ecosystem" means here
An ecosystem is the interlocking set of: OS + default services (iCloud/Google), paid app library, accessory protocol (MagSafe, Find My, Android Auto, smartwatch pairing), family/continuity features, and home-automation integration. Switching cost is incurred when crossing any of these boundaries.

## Switching-cost components (all in buyer's currency)
| component | formula | notes |
|---|---|---|
| `app_repurchase` | Σ (paid app price on target ecosystem) for apps the buyer owns on source ecosystem that aren't cross-buy | Use catalog `avg_paid_app_price` per app if exact unknown. |
| `accessory_replacement` | Σ (accessory price) for accessories incompatible with target | MagSafe chargers, Apple Watch, Galaxy Watch, smart-tags. |
| `subscription_continuity` | Σ (months remaining × monthly) for annual subs that don't transfer | Prorate; ignore auto-cancelable monthly subs. |
| `learning_curve` | flat `learning_curve_cost` from config (default $25) | Acknowledges time cost; tunable. |
| `data_continuity_loss` | 0 if migration tools exist end-to-end, else flat `data_loss_cost` (default $20) | e.g. WhatsApp business history friction. |

Switching cost is **0 when the buyer stays within their current ecosystem**.

## TCO formula (over `ownership_horizon_years`)
```
tco = sticker_price
    + ecosystem_switching_cost
    + Σ annual_subscription * ownership_horizon_years
    - expected_trade_in_value
    + expected_repair_cost
```
- `expected_trade_in_value` = sticker_price × trade_in_retention[age] (see table below) × condition_factor.
- `expected_repair_cost` = tier-based flat estimate from catalog (`repair_risk_usd`).
- `annual_subscription` includes cloud storage, device insurance, music/streaming tied to the device decision.

## Trade-in retention curve (approximate, % of sticker retained at trade-in)
| age at trade-in | retention |
|---|---|
| 1 yr | 55% |
| 2 yrs | 40% |
| 3 yrs | 28% |
| 4 yrs | 18% |
| 5 yrs | 10% |

These are conservative industry averages; per-phone `trade_in_retention` fields in the catalog override the curve when present (flagship iPhones retain more; budget Androids less).

## Upgrade-cycle guidance (feature flag `enable_trade_in_guidance`)
Recommend the trade-in/upgrade timing that minimizes annualized TCO:
- For buyers planning ≤2 yr ownership: flag that fast upgrade cycles favor high-retention phones (often flagships with strong trade-in programs).
- For buyers planning ≥4 yr: weight `software_longevity` heavily; trade-in value is negligible, so TCO ≈ (sticker + repairs)/years.
- Surface the **annualized TCO** (`tco / ownership_horizon_years`) alongside sticker price so the buyer sees cost-per-year (PR-12).

## Output
Append to each scored candidate:
```
"tco": {
  "currency": "USD",
  "sticker_price": <n>,
  "switching_cost": <n>,
  "subscriptions_total": <n>,
  "expected_trade_in": <n>,
  "expected_repair": <n>,
  "tco": <n>,
  "annualized_tco": <n>,
  "switching_breakdown": { ...components },
  "assumptions": [ "...", ... ]
}
```
All estimated components must appear in `assumptions` (PR-08).
