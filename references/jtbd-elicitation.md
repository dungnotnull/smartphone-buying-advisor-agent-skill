# Jobs-to-be-Done Elicitation Reference

> Operationalizes PR-03 (JTBD) and PR-05 (adaptive depth). Used by the **elicitation sub-agent**.

## Goal
Convert a free-form buyer request into a structured `buyer_profile` (see `../assets/schemas/buyer-profile.schema.json`) by surfacing the *job* the phone is being hired to do, not just spec preferences.

## The elicitation flow (3 stages)

### Stage 1 — Job discovery (always run)
Ask, in plain language, the buyer's primary and secondary jobs. A job statement follows the form:
> "When [situation], I want to [motivation], so I can [expected outcome]."

Example job statements:
- "When traveling without a camera, I want to capture low-light street shots, so I can post publication-quality photos."
- "When commuting 90 minutes each way, I want a phone that lasts a full day on a charge, so I don't battery-anxiety."

If the buyer already supplied enough context in their opening message, **synthesize the job statements yourself** rather than asking again (PR-05: don't over-question simple cases).

### Stage 2 — Constraint capture (always run)
Capture hard constraints that *disqualify* candidates (must-be, PR-02):
- Budget ceiling (and currency).
- Ecosystem preference / existing investment (iOS, Android, HarmonyOS, none).
- Must-have features (e.g. "headphone jack", "5G", "physical SIM", "security updates ≥ 4 yrs").
- Form constraints (max weight, screen-size band, foldable/flat).

### Stage 3 — Preference weighting (run, but allow defaults)
Elicit relative importance across the seven scoring criteria. Use the **pairwise-light** method: ask the buyer to rank their top 3 priorities; derive weights via the routine in `mcda-scoring.md` §"Deriving weights from a top-3 ranking". If the buyer declines, fall back to `config.default_weights` and *say so*.

## Adaptive depth rule (PR-05)
- **Low complexity** (1 job, single ecosystem, clear budget): run Stage 1 + 2 only, assume default weights. Max 1 clarifying round.
- **Medium** (2 jobs or ecosystem-switch contemplated): full flow, max 2 clarifying rounds.
- **High** (≥3 jobs, ecosystem switch, flagship tier with camera+gaming tension): full flow + explicit pairwise on the conflicting criteria, max 2 rounds.

## Defaults policy
When `agents.elicitation.assume_reasonable_defaults` is true (default), the agent proceeds with a *clearly stated* reasonable assumption instead of stalling. Every assumed field is tagged `assumed: true` in the `buyer_profile.assumptions` map so it is auditable and overridable.

## Output
A complete `buyer_profile` JSON object conforming to `../assets/schemas/buyer-profile.schema.json`. Pass to the scoring sub-agent via the `assemble_buyer_profile` tool contract.
