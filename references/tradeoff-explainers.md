# Plain-Language Trade-off Explainers

> Used by the recommendation sub-agent to render the `trade_offs` section. Each explainer states a trade-off in buyer-verifiable terms (PR-10) and frames gains/losses symmetrically (PR-08).

## Chipset / SoC
- A higher-tier SoC gives smoother gaming and longer *headroom* (feels fast longer) but usually costs more, runs warmer, and drains faster under load.
- An efficient mid-tier SoC (e.g. a recent 4nm mid-range chip) often beats a hot flagship for sustained gaming on battery because it throttles less.
- Verify via: Geekbench multi-core sustained (not peak), and throttling % after 15 min load.

## Display
- Higher peak brightness helps outdoor legibility; beyond ~1200 nits typical use sees little benefit and battery cost rises.
- 120Hz+ refresh improves scrolling/gaming feel but costs battery; LTPO panels that drop to 1Hz recover that cost.
- OLED gives infinite contrast (deep blacks) vs LCD; OLED risks burn-in on static UI over multi-year ownership.
- Verify via: peak brightness in nits, refresh range (Hz min–max), panel type.

## Camera
- Megapixels above ~50MP rarely improve daylight photos; sensor size and pixel binning matter more.
- A larger main sensor + OIS + good ISP beats a higher MP count for low light.
- Ultrawide and telephoto diversify *capability*; a strong main-only camera may still be the better pick if the buyer rarely shoots other focal lengths.
- Verify via: sensor size (1/1.x"), OIS presence, focal-length set, DXOMARK-style composite if available.

## Battery
- Capacity (mAh) is not endurance; the SoC efficiency, display, and software give effective hours.
- Faster charging (watts) trades battery longevity — frequent 100W charging ages cells faster than 20–30W.
- A removable/replaceable battery extends useful life (minimalist/longevity buyers).
- Verify via: mixed-use battery life (h), charge speed (W), and battery health policy.

## Storage / RAM
- 128GB is the practical floor for a 3-yr ownership with photos+apps; 256GB is the comfort zone; cloud offsets lower storage but adds recurring cost (TCO).
- RAM above 8GB rarely changes phone feel today but extends headroom for 4+ yr ownership.
- Verify via: storage GB, RAM GB, whether expandable (rare).

## Software longevity
- Committed OS-update years + security-patch years is the strongest predictor of long-term value (minimalist/business).
- A cheap phone with 1 yr of updates is false economy (PR-12).
- Verify via: vendor's published update commitment (years).

## Ecosystem
- Switching ecosystems can unlock price/feature wins but incurs re-purchase + accessory + learning costs (see `tco-ecosystem.md`).
- Apple retains higher trade-in value and longer update support; Android offers wider hardware variety and price competition.
- Verify via: paid-app library, owned accessories, family/continuity dependencies.

## Rendering rule
For each finalist, the recommendation sub-agent picks the **2–3 most decision-relevant** trade-offs (not all of them) — those where the finalists actually differ. Each trade-off entry:
```
{ "dimension": "camera", "winner": "<phone_id>", "trade_off": "<plain language, both gain and loss>",
  "evidence": "<verifiable spec/benchmark>", "principle": "PR-08" }
```
