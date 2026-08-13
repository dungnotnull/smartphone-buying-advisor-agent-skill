# Kano Model — Feature Classification Reference

> Operationalizes PR-02. Used by the scoring sub-agent's **disqualification pass** before MCDA.

## Classification taxonomy
| class | definition | scoring treatment |
|---|---|---|
| `must-be` | Absence causes immediate rejection of the phone regardless of other strengths. | **Hard gate**: failing any must-be disqualifies the candidate *before* scoring. |
| `one-dimensional` | More/better is linearly better; the buyer explicitly values it. | Normal MCDA criterion with a weight. |
| `attractive` | Delighter when present; not missed when absent. | No disqualification; may be noted as a tie-breaker or `delighters` field. |
| `indifferent` | Buyer does not care. | Excluded from scoring to avoid noise. |
| `reverse` | More is *worse* for this buyer (e.g. screen size for a small-hands buyer). | Inverted utility. |

## Default must-be baseline (applies unless buyer overrides)
Every candidate must have:
- Working cellular voice + data on the buyer's carrier bands.
- An active security-update commitment for ≥ the buyer's intended ownership horizon (default 3 years; lower for entry tier).
- A functional charging solution in-box or as a documented included accessory.
- Not discontinued/EOL with no spare-part channel (repairability guard).

Buyer-specific must-bes (from `buyer_profile.must_haves`) are **unioned** with the baseline. Examples: "physical SIM", "headphone jack", "≥ 256GB storage", "IP68", "5G n78 band".

## Classification procedure
1. Start from the baseline must-be set above.
2. Union with `buyer_profile.must_haves` (each treated as `must-be` unless the buyer labels it as a nice-to-have).
3. For each scoring criterion, default to `one-dimensional`.
4. Promote a criterion to `attractive` only when the buyer *explicitly* says "would be nice" / "bonus".
5. Demote to `indifferent` only when the buyer *explicitly* says "don't care".
6. Tag `reverse` when the buyer expresses an upper bound as a preference ("not too big", "not too expensive *for the tier*").

## Disqualification output
For each disqualified candidate emit:
```
{ "phone_id": <id>, "failed_requirements": [<req_id>, ...], "class": "must-be" }
```
These are surfaced in `recommendation.disqualified` so the buyer sees *why* a familiar phone didn't make it (PR-08 transparency).
