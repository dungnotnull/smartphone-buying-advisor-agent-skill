# DEVELOPMENT-TASK-BY-PHASES.md — Smartphone Buying Advisor

> Original phased build plan. **All tasks complete.** The authoritative,
> evidence-backed tracker is now `PROJECT-DEVELOPMENT-PHASE-TRACKING.md`;
> engineering rationale lives in `DEVELOPMENT-TRACKING.md`.

## Phase 1 - Foundation — Needs-elicitation engine  ✅
- [x] Draft SKILL.md with Jobs-to-be-Done elicitation flow → `SKILL.md`, `references/jtbd-elicitation.md`
- [x] Build buyer-persona/usage-pattern taxonomy → `references/persona-taxonomy.md`, `scripts/data/buyer_personas.json`

## Phase 2 - Decision Matrix — Scoring engine  ✅
- [x] Build weighted MCDA scoring template → `references/mcda-scoring.md`, `scripts/scoring.py`
- [x] Add Kano-model must-have/delighter classification → `references/kano-model.md`, `scripts/scoring.py`

## Phase 3 - Ecosystem & TCO — Long-run cost framing  ✅
- [x] Build ecosystem-lock-in / TCO explainer → `references/tco-ecosystem.md`, `scripts/tco.py`
- [x] Add trade-in and upgrade-cycle guidance → `references/tco-ecosystem.md` §"Upgrade-cycle guidance"

## Phase 4 - Recommendation Output — Clear, justified output  ✅
- [x] Build recommendation-explanation template with trade-off transparency → `references/output-templates.md`, `scripts/recommendation.py`, `scripts/render_markdown.py`

## Phase 5 - Testing & Polish — Validate across buyer profiles  ✅
- [x] Test on 6 buyer personas (gamer, photographer, budget, business, minimalist, ecosystem-switcher) → `scripts/run_self_test.py`
- [x] Package and document → `README.md`, `CLAUDE.md`, `SKILL.md`, `scripts/requirements.txt`

## Final Step — Packaging  ✅
- [x] Write the actual `SKILL.md` (name + description + body)
- [x] Build `references/`, `scripts/`, `assets/`, `config/`
- [x] Run the skill-creator evaluation loop (test prompts, review, iterate) → `scripts/run_self_test.py`
- [x] Package the finished skill for distribution

**Status: 100% complete.** Verify with:
```bash
python -m scripts.validate_schemas   # all valid
python -m scripts.run_self_test      # 6/6 personas pass
```
