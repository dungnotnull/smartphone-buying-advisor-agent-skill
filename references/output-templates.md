# Output Templates

> Canonical structures the recommendation sub-agent renders. The JSON shape is enforced by `../assets/schemas/scored-recommendation.schema.json`; these templates show the *human-readable* rendering on top of that JSON.

## 1. Final recommendation (Markdown render)

```
# Smartphone Recommendation for <buyer handle>

## Your job(s) to be done
- <job 1>
- <job 2>

## Method
Weighted MCDA across <N> candidates (Kano must-be gate applied first).
Weights derived from your top-3 priorities: <a>, <b>, <c>. [PR-01]

## Top pick: <phone name>  (composite <score>/100)
**Why it fits your job:** <2-3 sentences tied to job statements, with evidence [PR-10]>

**What you gain vs runner-up:** <...>
**What you give up:** <...>            [PR-08 symmetric framing]

### Scores
| criterion (weight) | this phone | runner-up |
|---|---|---|
| performance (0.20) | 88 | 92 |
| ... | ... | ... |
| **composite** | **82.4** | **80.1** |

### Total cost of ownership (<horizon> yrs)
- Sticker: $<p>   Switching cost: $<s>   Subs: $<sub>   Trade-in est: -$<t>   Repairs est: $<r>
- **TCO: $<tco>**  (~$<annual>/yr)        [PR-12]

## Runner-up: <phone name> (<score>/100)
<one-line reason it lost, with the single deciding criterion>

## Also considered but disqualified
- <phone> — failed must-be: <requirement>  [PR-02]

## Spec flag
Highest <criterion> phone <X> scored lower overall because <reason>. [PR-04/08]
*(shown only when feature flag enable_spec_flagging fires)*

## Assumptions made for you
- <assumed field>: <assumed value> — say "actually, ..." to override.

## Disclaimer
<standard disclaimer>
```

## 2. Elicitation clarifying question (when router confidence < threshold)
```
Before I score candidates, one quick thing: <single most decisive unknown>.
(If you'd rather I assume: I'll assume <reasonable default> and proceed.)
```

## 3. Disclaimer (standard, always present)
```
This recommendation applies a transparent weighted-scoring model using the
specifications and benchmarks available at generation time. Prices, update
commitments, and trade-in values are estimates — verify locally before
purchase. It is general consumer guidance, not professional financial advice.
```

## 4. Assumptions block (always present if any field assumed)
Listed under "Assumptions made for you" with each `assumed:true` field from the buyer profile, the assumed value, and a one-line reason. The buyer can override any with a single reply.

## 5. Disqualified-only response (when all candidates fail must-be)
```
None of the <N> candidates in your budget/tier passed your must-haves:
- <phone> — failed: <req>
- ...

Options: relax a must-have, raise budget to <next tier floor>, or tell me which must-have is flexible.
```
