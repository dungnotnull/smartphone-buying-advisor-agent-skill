# PROJECT-detail.md — Smartphone Buying Advisor

## 1. Problem Statement

A skill that helps buyers choose the right smartphone by matching device specifications and ecosystem factors to the buyer's needs, usage patterns, budget, and preferences, using structured multi-criteria decision-making methodology rather than generic 'best phones' lists.

## 2. Target Users

- **Enthusiast upgraders** weighing a flagship swap (camera vs gaming vs ecosystem).
- **Budget-conscious buyers** who need reliability + update longevity at low cost.
- **Ecosystem contemplators** deciding iOS↔Android after factoring real switching cost.
- **Longevity / minimalist buyers** who keep a phone 4–6 years and value repairability.
- **Business / productivity buyers** needing MDM, security-update horizons, all-day battery.
- **Gift-givers / less-technical buyers** who want a justified, non-overwhelming shortlist.

## 3. Functional Specification

### 3.1 Core Capabilities

- Elicit buyer needs (camera priority, gaming, battery life, budget, ecosystem lock-in)
- Apply a multi-criteria decision matrix (weighted scoring) across candidate phones
- Explain trade-offs between chipset, display, camera-sensor, and battery choices in plain language
- Account for ecosystem switching costs (iOS vs Android, accessory/app lock-in)
- Provide budget-tier-appropriate recommendations with clear reasoning
- Flag when the 'best spec' phone isn't the best fit for the buyer's actual usage

### 3.2 Key Methodologies & Frameworks Applied

- **Multi-Criteria Decision Analysis (MCDA) / weighted scoring model**
- **Kano model for must-have vs. delighter feature prioritization**
- **Total Cost of Ownership (TCO) framing for ecosystem lock-in**
- **Jobs-to-be-Done framework for eliciting real usage needs**

Each framework is operationalized as a concrete step, checklist, or template in
`SKILL.md`, `references/`, and `scripts/` (see `PROJECT-DEVELOPMENT-PHASE-TRACKING.md`).

### 3.3 Expected Input

A free-form buyer message or a structured request. Examples:
- "I shoot low-light street photos and 4K video for my blog; camera matters most; budget ~$1000; keep 4 years."
- "Cheap reliable phone under $250 that still gets security updates; don't care about camera."
- "On Android with a Galaxy Watch, thinking of switching to iPhone for the camera — what's the real cost?"
- "Gaming phone, Genshin at max without throttling, headphone jack, ~$800, keep 3 years."

Structured form (`scripts/data/buyer_personas.json`): `text`, `jobs[]`, `budget{max,currency}`,
`current_ecosystem`, `ecosystem`, `must_haves[]`, `horizon_years`, `top3[]`,
`switching_inputs{}`. Schema: `assets/schemas/buyer-profile.schema.json`.

### 3.4 Expected Output Format

A schema-validated `scored_recommendation` JSON
(`assets/schemas/scored-recommendation.schema.json`) containing: methodology
(model + PR-## principles + weight source), `scored_candidates[]` (composite
score, per-criterion utilities, weights, TCO), `top_pick` + `runner_up`,
`trade_offs[]` (symmetric gain/loss with evidence), `spec_flag` (when best-spec
≠ best-fit), `disqualified[]` (must-be failures), `assumptions[]`, the standard
`disclaimer`, and a `guardrail_report`. A Markdown render
(`scripts/render_markdown.py`) presents it per `references/output-templates.md`.

## 4. Out of Scope / Guardrails

See `references/guardrails.md`. General guardrails apply — remain factual, avoid
unsupported certainty, encourage specialist consultation where warranted.
Specifically out of scope: carrier-plan optimization, repair/teardown guides,
resale-price forecasting, safety-critical device advice, custodial purchases for
minors. No fabricated benchmarks (mark `estimated`), no invented citations, ≤
`top_k` finalists, standard disclaimer always present.

## 5. Knowledge Base Dependency

This skill's reasoning quality depends on the research foundations catalogued in
`SECOND-BRAIN-KNOWLEDGE-PAPER.md`. The operational principles are extracted into
`references/knowledge-extracts.md` as PR-01..PR-12 and cited by id in outputs.

## 6. Success Criteria

- Output correctly applies the named methodologies rather than generic reasoning. ✅
- Output is well-structured and consistent across repeated runs (schema-validated). ✅
- Domain-appropriate guardrails/disclaimers are respected in every response. ✅ (enforced by `post_recommend`/`guardrail_check`)
- Test prompts (Phase 5) produce outputs a subject-matter-competent reviewer would rate as sound. ✅ (6/6 personas pass `scripts/run_self_test.py`)

## 7. Implementation Map

| concern | location |
|---|---|
| Skill registry + orchestration | `SKILL.md` |
| Type-safe config | `config/config.yaml`, `config/config.schema.json`, `scripts/config.py` |
| JSON schemas | `assets/schemas/*.schema.json`, `scripts/schemas.py` |
| Reference knowledge | `references/*.md` |
| Architecture diagram | `assets/diagrams/architecture.mmd.md` |
| Runtime (hooks, tools, scoring, TCO, elicitation, recommendation, orchestrator, llm) | `scripts/*.py` |
| Seeded data | `scripts/data/phone_catalog.json`, `scripts/data/buyer_personas.json` |
| Automation | `scripts/seed_database.py`, `scripts/validate_schemas.py`, `scripts/run_self_test.py` |
| Phase tracking | `PROJECT-DEVELOPMENT-PHASE-TRACKING.md`, `DEVELOPMENT-TRACKING.md` |
