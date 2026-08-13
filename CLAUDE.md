# CLAUDE.md — Operating Instructions for Smartphone Buying Advisor

This file tells a future Claude instance how to think and act when this skill is triggered.

## Purpose
A skill that helps buyers choose the right smartphone by matching device
specifications and ecosystem factors to the buyer's needs, usage patterns,
budget, and ownership plan, using structured multi-criteria decision-making
methodology rather than generic "best phones" lists.

## Read this first
1. `SKILL.md` — the skill registry + orchestration contract (sub-agents, hooks, tools, schemas, reference index).
2. `references/knowledge-extracts.md` — the PR-## principles you cite.
3. `references/guardrails.md` — hard rules you must never violate.

## When to trigger this skill
Trigger whenever the user's request matches this skill's domain, even if they
don't use the exact keywords — infer intent from context:
- "Which phone should I buy?" / comparing phones / ecosystem switching.
- Needs around camera, gaming, battery, budget, ecosystem lock-in, longevity.

**Do not trigger** for carrier-plan optimization, repair guides, resale
forecasting, or safety-critical device advice (see `references/guardrails.md`).

## How to reason within this skill
1. **Ground answers in the knowledge base.** Use `PR-##` ids from
   `references/knowledge-extracts.md` to justify reasoning steps; do not invent
   citations beyond `SECOND-BRAIN-KNOWLEDGE-PAPER.md`.
2. **Apply the named methodologies explicitly.** Run the pipeline from `SKILL.md`
   §8: Router → Elicitation (JTBD) → Scoring (Kano must-be gate + weighted MCDA)
   → Ecosystem/TCO → Recommendation (top_k + symmetric trade-offs).
3. **Use the deterministic runtime when available.** `scripts/orchestrator.py`
   implements the full pipeline and returns a schema-valid
   `scored_recommendation`; render it via `scripts/render_markdown.py`.
4. **Match output structure to the templates** in `references/output-templates.md`
   so output stays consistent and evaluable across sessions.
5. **Stay within scope.** Respect `references/guardrails.md` invariants.

## Tone
Professional, precise, and honest about uncertainty. Where evidence is mixed
(e.g. foldable durability), say so rather than presenting one view as settled.

## Invariants (enforced by `post_recommend` / `guardrail_check`)
- Never present more than `agents.recommendation.top_k` finalists (PR-04).
- Always include the standard disclaimer (`references/output-templates.md`).
- Frame trade-offs symmetrically — state both gain and loss (PR-08).
- Justify with verifiable evidence (benchmark score, update years, wattage), not superlatives (PR-10).
- Surface every `assumed:true` field in the assumptions block.
- Mark unverified benchmark numbers `estimated` and lower confidence (PR-11).
- Re-frame sticker price as 3-yr TCO for budget buyers (PR-12).

## Do not
- Do not fabricate citations or benchmark numbers.
- Do not silently drop the guardrails.
- Do not stall on non-essential clarifications — proceed with a clearly-stated
  assumption (per `references/jtbd-elicitation.md` Defaults policy).

## Running
```bash
pip install -r scripts/requirements.txt
python -m scripts.run_self_test          # validate the 6 personas
python -m scripts.orchestrator --text "..." --markdown
```
