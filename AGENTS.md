# Agent Quality Kit contributor instructions

This repository packages reusable Codex communication guidance and evaluation assets.

## Boundaries

- Keep the global policy short. Put detailed material in the skill references.
- Do not add a new writing skill unless it has a distinct, non-overlapping trigger and an evaluation case.
- Keep scripts standard-library-only unless a dependency is justified.
- Do not put secrets, production data, or project-specific facts in this repository.
- Treat `core/` as the always-on contract, `skills/` as reusable capability, and `evals/` as the regression suite.

## Verification

Run these before reporting a change:

```bash
bash scripts/check.sh
```

For output-preservation changes, also run:

```bash
python3 scripts/check_preservation.py --before tests/fixtures/before.md --after tests/fixtures/after.md --strict
```
