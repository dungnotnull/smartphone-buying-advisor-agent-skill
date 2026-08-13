---
name: smartphone-buying-advisor
description: |
  Needs-based smartphone recommendation skill. Matches device specifications and
  ecosystem factors to a buyer's needs, usage patterns, budget, and ownership plan
  using structured multi-criteria decision analysis (MCDA), the Kano model,
  Jobs-to-be-Done elicitation, and Total-Cost-of-Ownership framing. Produces a
  transparent, scored, trade-off-aware recommendation rather than generic
  "best phones" lists. Trigger when a user asks which phone to buy, compare
  phones, decide between ecosystems, or understand phone trade-offs.
---

# SKILL.md — Smartphone Buying Advisor

> The canonical skill registry + orchestration document. Read this first; it
> resolves every sub-skill, hook, tool, schema, and reference the agent uses.
> The Python runtime that implements this contract lives in `scripts/`.

## 1. When to trigger
Trigger when the user's intent matches this skill's domain even without exact
keywords — infer intent from context:
- "Which phone should I buy?" / "iPhone vs Pixel" / "best phone for …"
- Needs: camera, gaming, battery, budget, ecosystem lock-in, longevity.
- "Is it worth switching from Android to iPhone?"
- Comparing specs, trade-offs, or total cost of ownership.

**Do not trigger** for: carrier-plan optimization, repair/teardown guides,
resale-price forecasting, or medical/safety-critical device advice (see
`references/guardrails.md`).

## 2. Architecture — modular skill-registry pattern
The skill is a **router + specialized sub-agents** pipeline, with lifecycle
**hooks** at every boundary and a **tool registry** agents invoke by name.

```
Router ─► Elicitation ─► Scoring ─► (Ecosystem/TCO) ─► Recommendation ─► Hooks/Guardrails
          (JTBD)        (Kano+MCDA)  (gated by flag)    (top_k + trade-offs)
```

See `assets/diagrams/architecture.mmd.md` for the full Mermaid diagram.

### Sub-agents (registered skills)
| id | role | input | output | reference |
|---|---|---|---|---|
| `router` | Classify intent + persona; gate confidence; decide clarifying-question vs proceed. | user text | routing decision | `references/persona-taxonomy.md` |
| `elicitation` | JTBD jobs + constraints + weight elicitation → schema-valid buyer_profile. | user text / request | `buyer_profile` | `references/jtbd-elicitation.md` |
| `scoring` | Kano must-be gate then weighted MCDA over candidates. | buyer_profile + candidates | `scored_candidates[]` | `references/mcda-scoring.md`, `references/kano-model.md` |
| `ecosystem_tco` | Switching cost + TCO per surviving candidate. | buyer_profile + candidate | `tco` | `references/tco-ecosystem.md` |
| `recommendation` | Pick top_k, render symmetric trade-offs, compose output. | scored_candidates + profile | `scored_recommendation` | `references/output-templates.md`, `references/tradeoff-explainers.md` |

Sub-agents are *roles*, not hard-coded modules — a single LLM can play several in
one session. The deterministic runtime in `scripts/` implements each as a pure
function so the pipeline runs without an LLM call; wiring a real provider in
`scripts/llm.py` upgrades the synthesizers to LLM-backed reasoning.

## 3. Skill registry — register, resolve, execute, validate
### Registration
Skills (sub-agents), hooks, and tools are registered in code, not config:
- **Hooks** register via `@register("name")` in `scripts/hooks.py` and run through `hooks.run_hook(name, ctx)`.
- **Tools** register via `Tool(name, description, invoked_by, handler, input_schema_name, output_schema_name)` into `ToolRegistry` (`scripts/tools.py`).
- **Schemas** register in `scripts/schemas.py::SCHEMA_FILES` and live in `assets/schemas/`.

### Resolution
1. The orchestrator (`scripts/orchestrator.py::advise`) fires hooks in order.
2. Each sub-agent invokes tools by name through `ToolRegistry.call(name, input, ctx)`.
3. The registry looks up the tool, validates input against its JSON schema
   (when `feature_flags.enable_strict_schema_validation`), calls the handler,
   validates the output schema, and logs the call.

### Execution & validation
- **Input validation**: every tool input is JSON-schema-validated before the handler runs.
- **Output validation**: tool outputs validate against their declared schema.
- **Hook validation**: `post_elicit` validates the `buyer_profile`; `post_recommend` validates the final `scored_recommendation` and runs `guardrail_check`.
- **Schema sources**: `assets/schemas/buyer-profile.schema.json`, `phone-candidate.schema.json`, `scored-recommendation.schema.json`.
- **Strictness toggle**: `feature_flags.enable_strict_schema_validation` (default `true`). When `false`, validation errors are collected, not raised — useful for diagnostics.

## 4. Input / output JSON schemas (summary)
### Input — `buyer_profile` (`assets/schemas/buyer-profile.schema.json`)
```json
{
  "profile_id": "bp-...",
  "prior_persona": "P-PHOTOGRAPHER | null",
  "jobs": [{"statement": "When ... I want to ... so I can ...", "kind": "functional|emotional|social", "weight_hint": "camera|null"}],
  "constraints": {
    "budget": {"min": 0, "max": 1000}, "currency": "USD",
    "ecosystem": "ios|android|harmonyos|any|unknown",
    "current_ecosystem": "ios|android|harmonyos|none|unknown",
    "must_haves": ["specs.has_headphone_jack"], "nice_to_haves": [], "indifferent_to": [],
    "screen_size_band": "compact|standard|large|any|null"
  },
  "priorities": {"top3": ["camera","battery","display"], "weights": {<7 criteria>}, "source": "elicited_top3|default|..."},
  "ownership": {"horizon_years": 4, "plans_trade_in": true, "carrier_bands": []},
  "adoption_profile": "early-adopter|pragmatist|late-majority|unknown",
  "assumptions": {"field.path": "assumed value (string)"},
  "elicitation_depth": "low|medium|high"
}
```

### Input — `phone_candidate` (`assets/schemas/phone-candidate.schema.json`)
Seeded catalog entries. Key fields: `phone_id`, `name`, `ecosystem`, `tier`,
`price_usd`, `specs.{performance_score, camera_score, battery_hours, display_score, ram_gb, storage_gb, ...}`,
`support.{os_update_years, security_update_years, eol}`, `tco_inputs`, `delighters`, `benchmark_confidence`.

### Output — `scored_recommendation` (`assets/schemas/scored-recommendation.schema.json`)
```json
{
  "recommendation_id": "rec-...",
  "buyer_profile_id": "bp-...",
  "methodology": {"model": "Weighted MCDA with Kano must-be gate",
                  "principles": ["PR-01","PR-02","PR-04","PR-08","PR-10","PR-12"],
                  "weight_source": "elicited_top3", "notes": []},
  "scored_candidates": [{"phone_id","name","composite_score","criterion_utilities",
                         "weights_used","tco","benchmark_confidence","delighters"}],
  "top_pick": "iphone-16-pro", "runner_up": "pixel-9-pro|null",
  "trade_offs": [{"dimension","winner","trade_off","evidence","principle":"PR-08"}],
  "spec_flag": {"top_spec_phone","top_spec_criterion","composite_winner","message"} | null,
  "disqualified": [{"phone_id","name","failed_requirements","class":"must-be"}],
  "assumptions": ["..."], "disclaimer": "...",
  "guardrail_report": {"passed": true, "violations": []},
  "generated_at": "2026-08-04T..."
}
```

## 5. Hooks (lifecycle management)
See `references/hooks-and-tools.md` for the full contract. Firing order:
`pre_elicit` → `post_elicit` → `pre_score` → `post_score` → `pre_recommend` →
`post_recommend`; `on_error` fires on any uncaught exception and returns a
degraded recommendation. Hooks may raise `GuardrailViolation` to abort.

## 6. Tools (agent-invocable)
| tool | invoked_by | purpose |
|---|---|---|
| `lookup_phone_catalog` | router, scoring | filter catalog by budget/ecosystem/must-haves |
| `validate_buyer_profile` | elicitation | schema-validate a buyer_profile |
| `compute_mcda_scores` | scoring | weighted MCDA over candidates |
| `compute_tco` | ecosystem_tco | switching cost + TCO for one candidate |
| `render_recommendation` | recommendation | compose the final recommendation object |
| `guardrail_check` | post_recommend hook | enforce `references/guardrails.md` rules |

Tool input schemas for non-file-backed tools are in `scripts/tools.py::TOOL_INPUT_SCHEMAS`.

## 7. Execution & quality standards
### Context-window management
- `config.llm.context_budget_tokens` (default 16000) hard-caps assembled prompt context.
- `LLMClient.fit_context` trims oldest messages first to fit the budget (char/4 heuristic).
- Reference files are *linked and read on demand*, not embedded wholesale into the prompt; only the principles relevant to the active sub-agent are loaded (see `references/knowledge-extracts.md` PR-### ids).

### Robustness & honesty (PR-13/PR-15/PR-19)
- Every recommendation reports TOPSIS-vs-weighted-sum agreement and a weight-perturbation stability score in `methodology.robustness`.
- Method disagreement or low stability is *disclosed*, not hidden — the buyer learns how method-sensitive the ranking is.
- Weights are coherence-checked at elicitation (PR-16); incoherent weights are flagged, not silently used.

### Token consumption
- The 7-criterion MCDA + top_k=3 finalists keeps outputs compact (PR-04 choice-overload control).
- Methodology `notes` are kept to ≤5 short strings; full reasoning lives in `trade_offs`.

### Production-grade error handling
- **Retry/backoff**: LLM calls retry `config.llm.max_retries` with exponential backoff, then fall back to `config.llm.fallback_model`.
- **Graceful fallback**: any sub-agent exception triggers `on_error`, which returns a degraded, schema-valid recommendation explaining the failure — never a raw traceback to the user.
- **Schema-first**: strict validation gates every tool boundary; invalid inputs raise `ToolError` / `SchemaValidationError` before side effects.
- **Structured logging**: every hook and tool call logs name, latency, and validity; `ToolRegistry.call_log()` exposes the trace.

### Guardrails (enforced by `post_recommend` + `guardrail_check`)
See `references/guardrails.md`. Highlights: no fabricated benchmarks (mark `estimated`),
cite `PR-##` not invented papers, symmetric trade-off framing (PR-08), standard
disclaimer always present, ≤ `top_k` finalists, no price guarantees, proactive
assumption over stalling.

## 8. Reasoning method (what the agent does, step by step)
1. **Router**: classify persona + confidence. If below `agents.router.confidence_threshold`, ask exactly *one* decisive clarifying question (PR-05). Else proceed.
2. **Elicitation**: synthesize `buyer_profile` — JTBD jobs, hard constraints, must-haves, top-3 priorities → weights (`references/jtbd-elicitation.md`). Tag every assumed field.
3. **Scoring**: load catalog (`scripts/data/phone_catalog.json`), pre-filter by budget/ecosystem/must-haves, run the **Kano must-be gate** (disqualify before scoring), then **weighted MCDA** (`references/mcda-scoring.md`), cross-validated with **TOPSIS** (`scripts/topsis.py`, PR-13) and a **weight-perturbation sensitivity** check (`scripts/sensitivity.py`, PR-15). Compute the **spec-flag** when the top-spec phone ≠ composite winner (PR-04/08).
4. **Ecosystem/TCO** (gated by `feature_flags.enable_ecosystem_tco`): compute switching cost + TCO + annualized TCO per survivor (`references/tco-ecosystem.md`).
5. **Recommendation**: pick top_k finalists, render 2–3 symmetric trade-offs (`references/tradeoff-explainers.md`), inject disclaimer, surface assumptions and disqualified list.
6. **Hooks** validate + guardrail-check the final object.

## 9. Reference index
| file | purpose |
|---|---|
| `references/knowledge-extracts.md` | PR-01..PR-12 operationalized research principles |
| `references/jtbd-elicitation.md` | Jobs-to-be-Done elicitation flow + adaptive depth |
| `references/mcda-scoring.md` | weighted MCDA normalization & weight derivation |
| `references/kano-model.md` | must-be / one-dimensional / attractive classification |
| `references/tco-ecosystem.md` | switching cost + TCO + trade-in retention |
| `references/persona-taxonomy.md` | 6 buyer personas + usage-signal mapping |
| `references/tradeoff-explainers.md` | plain-language dimension trade-offs |
| `references/output-templates.md` | Markdown render templates + disclaimer |
| `references/guardrails.md` | in/out-of-scope rules + behavioral guardrails |
| `references/hooks-and-tools.md` | hook & tool contracts |
| `RESEARCH-PAPER-KNOWLEDGE-BRAIN.md` | 28 scientist papers/books → PR-## principles (PR-13..PR-28) |

## 10. Running the skill
```bash
pip install -r scripts/requirements.txt
python -m scripts.validate_schemas          # validate config, schemas, catalog, all personas
python -m scripts.run_self_test             # run the 6-persona self-test
python -m scripts.orchestrator --text "I want a camera phone under \$1000" --markdown
python -m scripts.seed_database --check     # validate the catalog
```
The orchestrator returns the `scored_recommendation` JSON; `--markdown` also
prints the human-readable render from `references/output-templates.md`.

## 11. Configuration
`config/config.yaml` (validated by `config/config.schema.json`). Override any
value via env: `SBA__llm__temperature=0.3`, `SBA__feature_flags__enable_ecosystem_tco=false`.
See `config/config.yaml` for the full, commented schema.
