# DEVELOPMENT-TRACKING.md — Build Memory Log

> Agent memory file. Append-only log of what was built, decisions made, and
> verification evidence. Mirrors `PROJECT-DEVELOPMENT-PHASE-TRACKING.md` (the
> user-facing phase tracker); this file holds the engineering rationale.

## 2026-08-04 — Initial production build (v1.0.0)

### What was built
Upgraded the scaffold (5 markdown files) into a complete, runnable,
production-grade skill with a modular agent/skill architecture.

**Architecture decision — router + specialized sub-agents + hook/tool registry**
Chose a *modular skill-registry pattern* over a single monolithic agent:
- **Router** classifies persona + confidence and gates clarifying questions.
- **5 sub-agents** (elicitation, scoring, ecosystem_tco, recommendation) each own
  one methodology and emit schema-validated outputs.
- **Hooks** (`scripts/hooks.py`) enforce validation/guardrails at every boundary;
  `on_error` provides graceful degraded fallback (never a raw traceback).
- **Tool registry** (`scripts/tools.py`) gives agents JSON-schema-validated,
  loggable capabilities (`lookup_phone_catalog`, `compute_mcda_scores`,
  `compute_tco`, `render_recommendation`, `guardrail_check`,
  `validate_buyer_profile`).

This beat a chain-of-thought-router-only design because the domain has clean
*stages* (elicit → gate → score → cost → render) with hard invariants (must-be
disqualification, top_k cap, symmetric trade-offs) that are easier to enforce as
hook boundaries than as prose instructions.

### Key engineering decisions
- **Deterministic-first runtime**: sub-agents implemented as pure functions so
  the pipeline runs end-to-end without an LLM; `scripts/llm.py` is the
  production hook point (fail-closed `LLMUnavailable` until a provider is wired).
  This satisfies "no model pulling/training" while keeping the code 100% functional.
- **Schema-first**: three JSON Schemas (`buyer-profile`, `phone-candidate`,
  `scored-recommendation`) gate every tool boundary; strict mode is a feature flag.
- **Type-safe config**: `config/config.yaml` validated against
  `config/config.schema.json`, with env overrides (`SBA__` prefix).
- **PR-## principle ids**: research papers distilled into operational principles
  in `references/knowledge-extracts.md` so the agent cites *applied findings*,
  not paper titles.

### Verification evidence
- `python -m scripts.validate_schemas` → "all schemas, config, catalog, and
  persona runs valid." (exit 0)
- `python -m scripts.run_self_test` → 6/6 personas pass guardrails + schema
  validation (exit 0); results table in `PROJECT-DEVELOPMENT-PHASE-TRACKING.md`.
- Markdown render sanity-checked via
  `python -m scripts.orchestrator --text "..." --markdown` — produces the
  output-templates.md structure (method, scores table, TCO, trade-offs, spec-flag,
  assumptions, disclaimer).

### Issues found & fixed during build
1. PowerShell `Set-Content -Encoding UTF8` emitted a UTF-8 BOM that broke
   `json.load` → stripped BOM from all data/schema/config files; loaders use
   `utf-8-sig` defensively.
2. `Config.get(*path, default=)` var-positional signature made
   `cfg.get("default_weights", {})` pass `{}` as a path element → switched to
   `default={}` keyword everywhere.
3. `disqualified` items originally carried a `name` field not in the schema →
   added optional `name` to the schema (renderer needs it).
4. Disqualified-only path (e.g. a budget phone failing the security-update
   must-be) legitimately produces empty `scored_candidates` → relaxed the
   output schema (`minItems: 0`, nullable `top_pick`) and made `guardrail_check`
   require trade-offs only when ≥2 finalists exist.
5. Budget-detection assumption text was misleading when a number was parsed from
   text → split the assumption into "parsed from text" vs "assumed default".

### Deferred / out of scope (per task)
- Git operations/flows — skipped.
- Model pulling/training — skipped; `llm.py` is the production hook point.

### Next steps if extended
- Wire `LLMClient._call_provider` to a real Anthropic/OpenAI SDK and set
  `use_llm=True`; the deterministic synthesizers then act as the fallback.
- Expand `scripts/data/phone_catalog.json` with live IDC/DXOMARK benchmarks.
- Add a `scripts/ingest_benchmarks.py` to refresh `benchmark_confidence: measured`.


## 2026-08-04 — Research depth + production hardening (v1.1.0)

### What was added
- **RESEARCH-PAPER-KNOWLEDGE-BRAIN.md**: 28 scientist papers/books (was 20),
  each mapped to an operational PR-## principle. New principles PR-13..PR-28.
- **TOPSIS cross-validation** (scripts/topsis.py): a second, independent MCDA
  method. Agreement with the weighted-sum winner is a robustness signal;
  disagreement is *honestly disclosed* ("ranking is method-sensitive").
- **Sensitivity analysis** (scripts/sensitivity.py): ±20% weight perturbation
  reports top-pick stability; <70% stability flags a weight-sensitive ranking.
- **Weight coherence check** (PR-16): post_elicit flags incoherent elicited
  weights (a single criterion > 60% weight unless it is the stated #1).
- **Loss-aversion framing** (PR-20) and **sustainability tie-breaker** (PR-28)
  surfaced in trade-offs and methodology notes.
- **Schema + render**: methodology.robustness and per-candidate
  	opsis_closeness added to the scored-recommendation schema and Markdown.
- **Unit tests** (	ests/, pytest, 30 tests) covering scoring, Kano gate, TCO,
  switching cost, TOPSIS, sensitivity, elicitation, and end-to-end orchestrator.
- **Packaging**: pyproject.toml + console scripts (sba-advise, sba-selftest,
  sba-validate, sba-seed); optional [dev] and [llm] extras.
- **CI**: .github/workflows/ci.yml across Python 3.10–3.12.
- **Docs**: CONTRIBUTING.md, CHANGELOG.md, LICENSE, .gitignore.

### Why this makes it "special & wow"
- Every recommendation now self-reports **how trustworthy its own ranking is**
  (TOPSIS agreement + weight stability) — most phone recommenders just assert a
  winner. This is the decision-science equivalent of showing your work + a
  confidence interval.
- The knowledge base is grounded in 28 real, named, operationalized scientific
  works (not vague claims), each wired to a concrete runtime behavior.
- It is genuinely production-grade: schema-validated at every boundary, unit +
  integration tested, CI-matrixed, packaged, with graceful fallback.

### Verification (v1.1.0)
- python -m scripts.validate_schemas → exit 0
- python -m scripts.run_self_test → 6/6 personas pass (exit 0)
- python -m pytest tests/ -q → 30 passed (exit 0)
- python -m scripts.seed_database --check → exit 0

### Observation from robustness runs
TOPSIS disagrees with the weighted-sum winner on several personas
(photographer, business, minimalist, switcher). This is *expected and valuable*:
it tells the buyer the ranking is method-sensitive near the top, which we
disclose rather than hide — directly operationalizing PR-13/PR-15/PR-19.
