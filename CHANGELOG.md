# Changelog

All notable changes to this project are documented here. Dates are in Asia/Saigon
time. This project adheres to Semantic Versioning.

## [1.1.0] — 2026-08-04
### Added
- `RESEARCH-PAPER-KNOWLEDGE-BRAIN.md`: 28 scientist papers/books with operational
  applications, expanding the knowledge brain from 20 to 28 sources.
- Extended principles `PR-13..PR-28` in `references/knowledge-extracts.md`.
- **TOPSIS cross-validation** (`scripts/topsis.py`, PR-13): a second MCDA method
  reports agreement/disagreement with the weighted-sum winner.
- **Sensitivity/robustness analysis** (`scripts/sensitivity.py`, PR-15/PR-19):
  ±20% weight perturbation reports top-pick stability.
- **Weight coherence check** (`scripts/scoring.validate_weights`, PR-16).
- `methodology.robustness` block + per-candidate `topsis_closeness` in the
  `scored_recommendation` schema and Markdown render.
- Loss-aversion framing (PR-20) and sustainability tie-breaker (PR-28) surfaced.
- Unit test suite (`tests/`, 30 tests, pytest).
- `pyproject.toml` (packaging + console scripts: `sba-advise`, `sba-selftest`,
  `sba-validate`, `sba-seed`).
- GitHub Actions CI (`.github/workflows/ci.yml`) across Python 3.10–3.12.
- `CONTRIBUTING.md`, `LICENSE`, `.gitignore`.

### Changed
- Methodology now cites PR-13/PR-15/PR-20/PR-26/PR-27 and discloses the
  additive-utility assumption.
- `post_elicit` hook runs the PR-16 weight coherence check.

## [1.0.0] — 2026-08-04
### Added
- Initial production build: router + 5 sub-agents + hook/tool registry.
- `SKILL.md` skill registry; `config/`, `references/`, `assets/`, `scripts/`.
- Weighted MCDA + Kano must-be gate + JTBD elicitation + TCO/switching-cost engine.
- 3 JSON schemas; type-safe config; 11-phone catalog; 6 buyer personas.
- `validate_schemas`, `run_self_test`, `seed_database`, orchestrator CLI,
  Markdown renderer, graceful `on_error` fallback, `LLMClient` abstraction.
- 6/6 personas pass guardrails + schema validation.
