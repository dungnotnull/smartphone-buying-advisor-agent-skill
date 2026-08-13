# MCDA Weighted Scoring Reference

> Operationalizes PR-01 (MCDA/AHP) and PR-07 (QFD mapping). Used by the **scoring sub-agent** and the `compute_mcda_scores` tool.

## Criteria (canonical set, 7 dimensions)
| id | criterion | unit source | normalization |
|---|---|---|---|
| `performance` | CPU/GPU throughput | Geekbench multi-core (or proxy chipset tier) | linear to best-in-class |
| `camera` | imaging quality | DXOMARK-style camera composite (or sensor+ISP tier) | linear to best-in-class |
| `battery` | endurance | effective battery life @ mixed use (h) | linear to best-in-class |
| `display` | panel quality | peak brightness + color + refresh composite | linear to best-in-class |
| `software_longevity` | support horizon | committed OS-update years + security-patch years | linear to best-in-class |
| `ecosystem_fit` | lock-in fit | switching-cost inverted (0 cost = best) | inverted, linear |
| `price_value` | affordability | (budget_ceiling - price) / budget_ceiling | linear, clamped 0–1 |

## Normalization formula
For each criterion `c`, across the candidate set:
```
utility_c(phone) = clamp( (raw_c(phone) - min_c) / (max_c - min_c), 0, 1 ) * 100
```
For inverted criteria (`ecosystem_fit`), invert before normalizing:
```
raw_c(phone) = max_switching_cost - switching_cost(phone)
```
If `max_c == min_c` (all candidates equal on a criterion), every candidate gets utility 50 (neutral) so a non-discriminating criterion does not inflate scores.

## Composite score
```
composite(phone) = Σ_c  weight_c * utility_c(phone)
```
Weights are normalized to sum to 1 before scoring. Score is reported to `agents.scoring.score_precision` decimals (default 2).

## Deriving weights from a top-3 ranking
Given the buyer's top-3 priority criteria `[a, b, c]` (a most important):
1. Assign raw points: a=3, b=2, c=1. All other criteria get 0.5 (so they're not zeroed-out, which would hide trade-offs — PR-08).
2. If the buyer instead gave explicit pairwise ratios, use those directly (AHP-light).
3. Normalize the raw points to sum to 1.
4. If no ranking is given, use `config.default_weights`.

This is a deliberately simplified AHP (we skip full pairwise matrix consistency checks to keep elicitation short — PR-05). The simplification is documented in the output's `methodology` block.

## Must-be disqualification (PR-02)
Before scoring, run `kano-model.md` classification. Any candidate failing a `must-be` requirement from the buyer profile is removed from the candidate set and listed in `recommendation.disqualified` with the failing requirement. It is **not** scored.

## "Best spec != best fit" flag (PR-04, PR-08, feature flag `enable_spec_flagging`)
After scoring, if the candidate with the highest raw spec on the buyer's *top* criterion is **not** the composite winner, emit a `spec_flag`:
```
{ "top_spec_phone": <id>, "top_spec_criterion": <id>, "composite_winner": <id>,
  "message": "Highest <criterion> phone (<X>) scored lower overall because <reason>. See trade-offs." }
```
This is the explicit guard against spec-sheet chasing.

## Minimum candidate count
If `len(candidates) < agents.scoring.min_candidates_for_mcda` (default 2), the scoring agent does not run MCDA; it returns the single candidate with a note that no comparison was possible, and recommends the buyer widen filters.

## Output
A `scored_candidates` array conforming to `../assets/schemas/scored-recommendation.schema.json` → `scored_candidates`.
