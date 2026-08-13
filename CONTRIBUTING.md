# CONTRIBUTING — Smartphone Buying Advisor

Thank you for contributing! This is a decision-science smartphone recommendation
skill. The runtime is in `scripts/`; the agent contract is in `SKILL.md`.

## Development setup
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r scripts/requirements.txt
pip install -e .[dev]        # installs pytest + console scripts (sba-advise, sba-selftest, ...)
```

## Before opening a PR
1. `python -m scripts.validate_schemas` — all schemas/config/catalog/personas valid.
2. `python -m scripts.run_self_test` — 6/6 personas pass guardrails + schema.
3. `python -m scripts.seed_database --check` — catalog valid.
4. `python -m pytest tests/ -q` — unit tests green.
5. No `TODO`/`FIXME`/stubs/placeholders in code (scan: `grep -rni 'todo\|fixme\|stub\|placeholder' scripts/ tests/`).

## Adding a phone to the catalog
Edit `scripts/data/phone_catalog.json`; conform to
`assets/schemas/phone-candidate.schema.json`. Set `benchmark_confidence` to
`"estimated"` unless you cite a measured benchmark (PR-11).

## Adding a research principle
1. Add the paper to `RESEARCH-PAPER-KNOWLEDGE-BRAIN.md` with a `PR-##` id.
2. Operationalize it in `references/knowledge-extracts.md`.
3. Wire it into the runtime (hook/tool/scoring/render) and cite the id in output.
4. Add/extend a unit test.

## Style
- Pure functions for engines (scoring, tco, topsis, sensitivity) — no hidden state.
- Schema-validate at tool boundaries; never raise a raw traceback to the user
  (`on_error` hook returns a degraded result).
- Disclose assumptions (PR-08/PR-19); cite `PR-##` not paper titles in output.

## License
Contributions are licensed under the project MIT license (see `LICENSE`).
