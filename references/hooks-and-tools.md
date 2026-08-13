# Hooks & Tools Reference

> Documents the lifecycle **hooks** and the **tools** agents invoke. Mirrors the implementation in `../scripts/` so the SKILL.md orchestration and the Python runtime stay in sync.

## Hooks (lifecycle events)
Hooks are pure-Python callables registered in `scripts/hooks.py`. Each receives a `ctx` dict (the run context) and may mutate it or raise `GuardrailViolation` to abort. The orchestrator fires them in order.

| hook name | fires when | purpose | impl |
|---|---|---|---|
| `pre_elicit` | before elicitation | load persona priors, set default weights | `hooks.pre_elicit` |
| `post_elicit` | after elicitation | validate `buyer_profile` against schema; log assumptions | `hooks.post_elicit` |
| `pre_score` | before scoring | load candidate catalog, apply must-be gate (Kano) | `hooks.pre_score` |
| `post_score` | after scoring | check min-candidate count, compute spec-flag, log scores | `hooks.post_score` |
| `pre_recommend` | before recommendation | load output templates, set top_k | `hooks.pre_recommend` |
| `post_recommend` | after recommendation | run guardrail_check, inject disclaimer, enforce top_k | `hooks.post_recommend` |
| `on_error` | any sub-agent raises | graceful fallback: log + return degraded recommendation | `hooks.on_error` |

Hook contract:
```python
def hook(ctx: dict) -> dict:  # returns possibly-mutated ctx
    ...
class GuardrailViolation(Exception): ...
```

## Tools (agent-invocable)
Tools are defined in `scripts/tools.py` with a JSON-schema `spec` and a `handler` callable. The router/sub-agents invoke tools by name; the orchestrator resolves them through the `ToolRegistry`. Every tool's input/output is JSON-schema-validated when `feature_flags.enable_strict_schema_validation` is true.

| tool name | invoked by | input schema | output | impl |
|---|---|---|---|---|
| `lookup_phone_catalog` | router/scoring | `{filters: {budget_max, ecosystem?, tier?, must_haves?}}` | `PhoneCandidate[]` | `tools.lookup_phone_catalog` |
| `validate_buyer_profile` | elicitation | `BuyerProfile` | `{valid: bool, errors[]}` | `tools.validate_buyer_profile` |
| `compute_mcda_scores` | scoring | `{buyer_profile, candidates}` | `ScoredCandidate[]` | `tools.compute_mcda_scores` |
| `compute_tco` | ecosystem/tco | `{buyer_profile, candidate, ownership_horizon_years}` | `TCO` | `tools.compute_tco` |
| `render_recommendation` | recommendation | `{scored_candidates, buyer_profile, trade_offs}` | `Recommendation` | `tools.render_recommendation` |
| `guardrail_check` | post_recommend hook | `Recommendation` | `{passed: bool, violations[]}` | `tools.guardrail_check` |

Tool contract:
```python
{
  "name": str,
  "description": str,
  "invoked_by": [agent_ids],
  "input_schema": <json-schema>,
  "output_schema": <json-schema>,
  "handler": callable(input, ctx) -> output
}
```

## Resolution & validation flow
1. Agent emits a tool-call intent `{tool, input}`.
2. Orchestrator looks up the tool in `ToolRegistry`.
3. If `enable_strict_schema_validation`: validate `input` against `input_schema`; reject with `ToolInputError` if invalid.
4. Call `handler(input, ctx)`.
5. Validate output against `output_schema`.
6. On handler exception: trigger `on_error` hook; return degraded output.
7. Tool calls are logged (`tool`, `latency_ms`, `valid`) for observability.
