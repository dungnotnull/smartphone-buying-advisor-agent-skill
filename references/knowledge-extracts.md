# Knowledge Extracts — Operationalized Research Foundations

> Source list lives in `../SECOND-BRAIN-KNOWLEDGE-PAPER.md`. This file distills each source's *operational principle* into a concrete instruction the agent applies. Do not cite a paper the agent has not operationalized here.

## How agents use this file
- The router and scoring/recommendation sub-agents reference these principles by **PR-### id** when justifying a reasoning step.
- Cite the principle id (e.g. `[PR-04]`) rather than the paper title inside user-facing output to keep it concise; full citations remain in the knowledge paper for auditability.

## Principles

### PR-01 — Multi-criteria weighted scoring (Saaty 1980, AHP; Hwang & Yoon 1981, MCDA)
Operationalize: Decompose the buying decision into independent, weighted criteria. Normalize each phone's raw spec to a 0–100 utility per criterion before applying weights, so incomparable units (mAh, MP, USD) become comparable. Sum weighted utilities → composite score. Never compare phones on a single "best spec" axis.

### PR-02 — Kano must-have vs delighter (Kano et al. 1984)
Operationalize: Classify every candidate feature as `must-be` (failure erases the phone: e.g. working cellular, security updates), `one-dimensional` (more is linearly better: battery life, storage), or `attractive` (delighter when present, not missed when absent: satellite SOS, foldable form). A phone that fails any must-be is **disqualified before scoring**, not merely penalized.

### PR-03 — Jobs-to-be-Done elicitation (Christensen et al. 2016)
Operationalize: Ask "What job is the buyer hiring this phone to do?" before asking "which phone?". Surface the *functional, emotional, and social* jobs. A photographer's job ("capture publishable shots in low light") drives weights more than the spec sheet headline.

### PR-04 — Decision simplification & choice architecture (Schwartz 2004; Thaler & Sunstein 2008; Roberts 1979)
Operationalize: Never present more than `agents.recommendation.top_k` (default 3) options. Default-annotate the top pick as the recommended choice (a nudge) while keeping runner-ups visible. Expose the 2–3 decision criteria that actually separate the finalists, not the full matrix.

### PR-05 — Adaptive decision strategy (Payney, Bettman & Johnson 1993; Bettman 1979)
Operationalize: Calibrate elicitation depth to decision complexity. A budget buyer with one clear job needs fewer questions than a flagship shopper weighing camera + gaming + ecosystem. The elicitation agent escalates depth only when criteria are in tension.

### PR-06 — Switching costs & network lock-in (Farrell & Klemperer 2007; Shapiro & Varian 1998)
Operationalize: Compute a **switching cost** whenever the buyer would cross ecosystems (iOS↔Android) or leave a paid app/accessory investment. Quantify: (a) re-purchased paid apps, (b) accessory replacement, (c) learning curve, (d) lost continuity (iCloud family sharing, Android automation). Add switching cost to TCO.

### PR-07 — QFD House of Quality (Hauser & Clausing 1988)
Operationalize: Map each buyer job → weighted criterion → measurable spec → benchmark. This is the join between `buyer_profile` and `phone_candidate` schemas. A criterion with no measurable spec is dropped or flagged as subjective.

### PR-08 — Framing & transparency (Tversky & Kahneman 1981)
Operationalize: Present trade-offs symmetrically. For every recommendation state both what the buyer *gains* and *gives up* vs the runner-up. Avoid anchoring the top pick with only positive framing.

### PR-09 — Adoption profile (Rogers 2003)
Operationalize: Tag the buyer's adoption profile (early-adopter / pragmatist / late-majority). Early adopters may tolerate bleeding-edge trade-offs; pragmatists get weighted toward software longevity and proven support cycles.

### PR-10 — Value & trust in explanation (Shafer & Boyd 2015; Kotler & Keller 2015)
Operationalize: Justify each recommendation with *evidence the buyer can verify* (benchmark score, update-commitment years, wattage) not adjectives. Trust comes from transparent reasoning, not superlatives.

### PR-11 — Empirical grounding (IDC/Counterpoint 2023; DXOMARK 2023; Consumer Reports 2022)
Operationalize: Use normalized benchmarks (DXOMARK-style camera/display, Geekbench-style performance, battery drain tests) as the spec utility inputs rather than marketing numbers. When a benchmark is unavailable, mark the utility as `estimated` and lower confidence.

### PR-12 — Consumer purchasing behavior (Katona 1975)
Operationalize: Recognize that buyers under budget pressure over-weight sticker price and under-weight TCO. The recommendation explicitly re-frames sticker price vs 3-year TCO so the buyer sees ecosystem/subscription costs.

## Extended principles (added by RESEARCH-PAPER-KNOWLEDGE-BRAIN.md)

### PR-13 — TOPSIS cross-validation (Hwang & Yoon 1981)
Operationalize: Run TOPSIS as a *second* MCDA method. For each candidate compute
closeness `C_i = d_i^- / (d_i^+ + d_i^-)` to the ideal/negative-ideal across the
*same normalized weighted* criteria. Report agreement between the TOPSIS winner
and the weighted-sum winner. If they disagree, emit a `robustness.method_disagreement`
flag — the ranking is method-sensitive, so present it with lower confidence.

### PR-14 — Outranking intuition (Brans & Vincke 1985, PROMETHEE)
Operationalize: When two finalists differ by a deal-breaking gap on one
criterion (e.g. camera gap the buyer weighted high) the additive model can
over-compensate. Treat a >15-point utility gap on a top-3 criterion as a
"non-compensatory warning" surfaced in the trade-offs.

### PR-15 — Additive-utility disclosure (Keeney & Raiffa 1976, MAUT)
Operationalize: Disclose in `methodology.notes` that composite scores assume
additive utilities. When criteria plausibly interact (battery×performance under
load), note the approximation. The sensitivity report quantifies how much
rankings move under weight perturbation.

### PR-16 — Weight dominance/coherence check (Louviere et al. 2000)
Operationalize: `validate_weights()` rejects incoherent elicited weights — a
single criterion carrying > 0.6 of total weight (unless the buyer's top-3
justifies it) is flagged for re-elicitation rather than silently used.

### PR-17 — Outcome-anchored weighting (Ulwick 2005, ODI)
Operationalize: Each job carries a `weight_hint` criterion; the elicitation
derives weights from the *outcomes* the buyer wants, not from phone features.

### PR-18 — Structured external memory (Bettman 1979)
Operationalize: The scores table, trade-offs, assumptions, and disqualified list
are external memory aids that raise bounded-rational decision quality.

### PR-19 — Anti-anchoring (Tversky & Kahneman 1974)
Operationalize: Never lead with only positive framing of the top pick; the
spec-flag and symmetric trade-offs counter the anchoring pull of a hero spec.

### PR-20 — Loss-aversion framing (Kahneman & Tversky 1979, prospect theory)
Operationalize: In each trade-off the *give-up* (loss) is stated as prominently
as the gain; losses are framed concretely. The spec-flag reframes "highest spec"
as a *loss* incurred elsewhere.

### PR-21 — Frugal finalist selection (Gigerenzer et al. 1999)
Operationalize: After MCDA, surface only the 2–3 decision-relevant trade-off
dimensions, not the full 7×N matrix — "take the best" cue use.

### PR-22 — Even-small-costs compounding (Klemperer 1987)
Operationalize: The switching-cost engine *sums* small per-app and per-accessory
costs and reports the total; it never dismisses them as negligible.

### PR-23 — Retention/upgrade economics (Reichheld 1996)
Operationalize: Trade-in retention curve + per-phone retention overrides drive
upgrade-cycle guidance; high-retention phones are flagged for ≤2-yr upgraders.

### PR-24 — TAM utility weighting (Davis 1989)
Operationalize: For business/productivity buyers, "perceived usefulness" →
performance + software_longevity and "ease of use" → ecosystem_fit (familiarity
lowers perceived complexity).

### PR-25 — UTAUT social influence (Venkatesh et al. 2003)
Operationalize: Elicit social-influence signals ("family uses iCloud",
"team uses iPhones") and boost ecosystem_fit accordingly.

### PR-26 — Multi-criteria recommendation (Adomavicius & Tuzhilin 2005)
Operationalize: Justify the multi-criteria (not single-rating) model in
`methodology.notes`: smartphones are multi-attribute, so a single score hides
the trade-off structure the buyer needs.

### PR-27 — Brand-trust calibration (Zeithaml 1988; Chaudhuri & Holbrook 2001)
Operationalize: Surface update-commitment years, repairability, and
replaceable-battery as *trust* signals (not just specs) in the explanation.

### PR-28 — Sustainability-longevity tie-breaker (UN E-waste Monitor; OECD)
Operationalize: For minimalist/longevity buyers, repairability_score +
software_longevity + replaceable-battery delighters act as a named
sustainability tie-breaker, called out explicitly in the output.
