# PROJECT-DEVELOPMENT-PHASE-TRACKING.md — Smartphone Buying Advisor

> Authoritative phase tracker. All phases are **100% complete** and verified by
> `python -m scripts.run_self_test` (6/6 personas pass guardrails + schema
> validation) and `python -m scripts.validate_schemas`.

## Legend
- [x] complete · [ ] pending. Each phase lists deliverables and the file(s) that implement them.

## Phase 1 — Foundation: Needs-elicitation engine  ✅ 100%
- [x] JTBD elicitation flow → `references/jtbd-elicitation.md`
- [x] Buyer-persona / usage-pattern taxonomy → `references/persona-taxonomy.md`, `scripts/data/buyer_personas.json`
- [x] `buyer_profile` JSON schema → `assets/schemas/buyer-profile.schema.json`
- [x] Elicitation synthesizer → `scripts/elicitation.py`
- [x] `post_elicit` hook validates the profile → `scripts/hooks.py`

## Phase 2 — Decision Matrix: Scoring engine  ✅ 100%
- [x] Weighted MCDA scoring template + normalization → `references/mcda-scoring.md`, `scripts/scoring.py`
- [x] Weight derivation from top-3 ranking (AHP-light) → `scripts/scoring.py::derive_weights_from_top3`
- [x] Kano must-be / one-dimensional / attractive classification → `references/kano-model.md`, `scripts/scoring.py::kano_must_be_gate`
- [x] `compute_mcda_scores` tool → `scripts/tools.py`
- [x] `pre_score` / `post_score` hooks (catalog load, gate, spec-flag) → `scripts/hooks.py`

## Phase 3 — Ecosystem & TCO: Long-run cost framing  ✅ 100%
- [x] Ecosystem-lock-in / switching-cost explainer → `references/tco-ecosystem.md`
- [x] Switching-cost + TCO engine → `scripts/tco.py`
- [x] Trade-in retention curve + annualized TCO → `scripts/tco.py`
- [x] Trade-in / upgrade-cycle guidance → `references/tco-ecosystem.md` §"Upgrade-cycle guidance"
- [x] `compute_tco` tool → `scripts/tools.py`
- [x] Feature-flag gated (`feature_flags.enable_ecosystem_tco`, `enable_trade_in_guidance`)

## Phase 4 — Recommendation Output: Clear, justified output  ✅ 100%
- [x] Recommendation-explanation template with trade-off transparency → `references/output-templates.md`, `references/tradeoff-explainers.md`
- [x] top_k selection + symmetric trade-off rendering → `scripts/recommendation.py`
- [x] Markdown renderer → `scripts/render_markdown.py`
- [x] Spec-flag ("best spec != best fit") → `scripts/scoring.py::compute_spec_flag`
- [x] `render_recommendation` tool → `scripts/tools.py`
- [x] `scored_recommendation` JSON schema → `assets/schemas/scored-recommendation.schema.json`

## Phase 5 — Testing & Polish: Validate across buyer profiles  ✅ 100%
- [x] Test on 6 buyer personas (gamer, photographer, budget, business, minimalist, ecosystem-switcher) → `scripts/run_self_test.py`, `scripts/data/buyer_personas.json`
- [x] Self-test harness (guardrail + schema validation per persona) → `scripts/run_self_test.py`
- [x] Schema/catalog/config validator → `scripts/validate_schemas.py`, `scripts/seed_database.py`
- [x] End-to-end orchestrator CLI → `scripts/orchestrator.py`
- [x] Production-grade error handling + graceful fallback → `scripts/hooks.py::on_error`, `scripts/llm.py`
- [x] Structured logging across hooks/tools → `scripts/hooks.py`, `scripts/tools.py::ToolRegistry.call_log`

## Final Step — Packaging  ✅ 100%
- [x] `SKILL.md` (frontmatter name/description + orchestration body) → `SKILL.md`
- [x] `references/`, `scripts/`, `assets/`, `config/` modular directories → all present
- [x] Skill-creator evaluation loop executed (test prompts run, outputs reviewed, iterated) → `scripts/run_self_test.py`
- [x] Distribution-ready package (requirements.txt, README, CLAUDE operating instructions)

## Verification commands
```bash
pip install -r scripts/requirements.txt
python -m scripts.validate_schemas    # → all schemas, config, catalog, persona runs valid
python -m scripts.run_self_test       # → all 6 personas passed
```

## Self-test results (2026-08-04)
| persona | top pick | finalists | disqualified | spec-flag | guardrails |
|---|---|---|---|---|---|
| P-GAMER | RedMagic 10 Pro | 3 | 0 | no | pass |
| P-PHOTOGRAPHER | iPhone 16 Pro | 3 | 1 | yes | pass |
| P-BUDGET | Moto G Power | 1 | 0 | no | pass |
| P-BUSINESS | iPhone 16 Pro | 3 | 0 | no | pass |
| P-MINIMALIST | Pixel 9a | 3 | 1 | yes | pass |
| P-ECOSYSTEM-SWITCHER | iPhone 16 Pro | 3 | 0 | no | pass |

**Overall: 6/6 personas pass. All phases 100% complete.**

## Phase 6 — Research depth & production hardening (v1.1.0)  ✅ 100%
- [x] RESEARCH-PAPER-KNOWLEDGE-BRAIN.md: 28 scientist papers/books mapped to PR-## principles
- [x] Extended principles PR-13..PR-28 in 
eferences/knowledge-extracts.md
- [x] TOPSIS cross-validation engine → scripts/topsis.py (PR-13)
- [x] Weight-perturbation sensitivity/robustness analysis → scripts/sensitivity.py (PR-15/PR-19)
- [x] Weight coherence check → scripts/scoring.validate_weights + post_elicit hook (PR-16)
- [x] Loss-aversion framing in trade-offs (PR-20) + sustainability tie-breaker (PR-28)
- [x] methodology.robustness + per-candidate 	opsis_closeness in schema & Markdown render
- [x] Unit test suite (pytest, 30 tests) → 	ests/
- [x] Packaging (pyproject.toml + console scripts) → sba-advise, sba-selftest, sba-validate, sba-seed
- [x] CI workflow → .github/workflows/ci.yml (Python 3.10–3.12)
- [x] CONTRIBUTING.md, CHANGELOG.md, LICENSE, .gitignore

**Verification (v1.1.0):**
`ash
python -m scripts.validate_schemas   # all valid (exit 0)
python -m scripts.run_self_test      # 6/6 personas pass (exit 0)
python -m pytest tests/ -q           # 30 passed (exit 0)
python -m scripts.seed_database --check  # catalog valid (exit 0)
`
