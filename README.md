# Smartphone Buying Advisor

> Needs-based, decision-science smartphone recommendation skill: MCDA weighted
> scoring + Kano must-be gating + Jobs-to-be-Done elicitation + Total-Cost-of-
> Ownership framing, with a transparent, trade-off-aware output.

**Category:** Consumer Technology Advisory · **Status:** Production-ready (v1.0.0)

## What it does
Helps a buyer choose the right smartphone by matching device specs and ecosystem
factors to the buyer's needs, usage, budget, and ownership plan — **not** generic
"best phones" lists. It:
- Elicits the *job* the phone is being hired to do (JTBD).
- Disqualifies phones that fail must-have requirements (Kano).
- Scores survivors with a **weighted MCDA** model across 7 criteria.
- Computes **ecosystem switching cost + TCO** (incl. trade-in / annualized cost).
- Flags when the "best spec" phone is **not** the best fit.
- Renders a top-k recommendation with **symmetric trade-offs** + assumptions + disclaimer.

## Research brain
`RESEARCH-PAPER-KNOWLEDGE-BRAIN.md` catalogs **28 scientist papers/books** (MCDA,
Kano, JTBD, prospect theory, switching costs, TAM/UTAUT, recommender systems,
brand trust, sustainability) and maps each to an operational `PR-##` principle.
`PR-13..PR-28` are wired into the runtime: **TOPSIS cross-validation**,
**weight-perturbation sensitivity analysis**, **loss-aversion framing**, and a
**sustainability tie-breaker** ? so every recommendation reports its own
ranking robustness, not just a score.

## Methodologies (operationalized in `references/`)
Multi-Criteria Decision Analysis (Saaty AHP / Hwang & Yoon) · Kano model ·
Jobs-to-be-Done (Christensen) · Switching-cost & TCO (Farrell & Klemperer;
Shapiro & Varian) · QFD House of Quality · Choice architecture (Schwartz;
Thaler & Sunstein) · Adoption profiles (Rogers). See
`SECOND-BRAIN-KNOWLEDGE-PAPER.md` for sources and `references/knowledge-extracts.md`
for the distilled, operationalized PR-## principles.

## Project layout
```
smartphone-buying-advisor/
├── SKILL.md                       # Skill registry + orchestration contract (read first)
├── CLAUDE.md                      # Operating instructions for the agent
├── README.md                      # This file
├── PROJECT-detail.md              # Functional & technical specification
├── SECOND-BRAIN-KNOWLEDGE-PAPER.md# Research source list
├── PROJECT-DEVELOPMENT-PHASE-TRACKING.md  # Phase tracking (all phases complete)
├── DEVELOPMENT-TRACKING.md        # Build memory log
├── config/                        # Type-safe config (YAML + JSON schema)
│   ├── config.yaml
│   └── config.schema.json
├── references/                    # Domain knowledge & agent grounding
│   ├── knowledge-extracts.md  jtbd-elicitation.md  mcda-scoring.md
│   ├── kano-model.md  tco-ecosystem.md  persona-taxonomy.md
│   ├── tradeoff-explainers.md  output-templates.md  guardrails.md
│   └── hooks-and-tools.md
├── assets/
│   ├── schemas/                   # buyer-profile, phone-candidate, scored-recommendation
│   └── diagrams/                  # architecture.mmd.md (Mermaid)
└── scripts/                       # Functional runtime + automation
    ├── config.py schemas.py catalog.py scoring.py tco.py
    ├── elicitation.py recommendation.py render_markdown.py
    ├── hooks.py tools.py orchestrator.py llm.py
    ├── seed_database.py validate_schemas.py run_self_test.py
    ├── requirements.txt
    └── data/                      # phone_catalog.json, buyer_personas.json
```

## Quick start
```bash
pip install -r scripts/requirements.txt          # jsonschema + PyYAML
pip install -e .[dev]                            # optional: pytest + console scripts
python -m scripts.validate_schemas               # validate everything
python -m scripts.run_self_test                  # 6-persona self-test
python -m pytest tests/ -q                       # 30 unit tests
python -m scripts.orchestrator --text "camera phone under \$1000" --markdown
# or, after `pip install -e .`:
sba-selftest && sba-advise --text "camera phone under \$1000" --markdown
```

## Testing & CI
- `tests/` ? pytest unit suite (scoring, Kano gate, TCO, switching cost, TOPSIS,
  sensitivity, elicitation, end-to-end orchestrator).
- `.github/workflows/ci.yml` ? runs validate/self-test/seed/pytest across
  Python 3.10?3.12 on every push/PR.

## Configuration
`config/config.yaml` is validated against `config/config.schema.json`. Override
via env with the `SBA__` prefix and `__` path separator, e.g.
`SBA__llm__temperature=0.3`. Feature flags gate the TCO block, Kano
classification, spec-flagging, and strict schema validation.

## Architecture
Router → Elicitation → Scoring (Kano gate + MCDA) → Ecosystem/TCO → Recommendation,
with lifecycle **hooks** at every boundary and a **tool registry** for agent-invocable
capabilities. See `assets/diagrams/architecture.mmd.md` and `SKILL.md` §2.

## Status & tracking
All five build phases complete — see `PROJECT-DEVELOPMENT-PHASE-TRACKING.md`.
The deterministic runtime produces valid, guardrail-passing recommendations for
all six buyer personas (gamer, photographer, budget, business, minimalist,
ecosystem-switcher).
