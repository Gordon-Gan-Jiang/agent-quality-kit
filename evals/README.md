# Evaluation suite

`cases/core.jsonl` is a portable case set. It is intentionally simple so it can be transformed into the format required by Caliper, skillfit, promptfoo, or a local harness.

## Case schema

Required fields:

- `id`: stable unique identifier.
- `category`: failure class or task family.
- `prompt`: the user request.
- `expected_mode`: `direct`, `answer`, `diagnose`, `design`, `deliver`, `polish`, or `doc`.
- `should_load`: whether `technical-communication` should be loaded.
- `explicit_skill`: optional specialized skill that should be explicitly selected.
- `must_include`: terms or facts that should survive in a correct answer.
- `must_not`: unsupported or forbidden claims.
- `hard_fail`: hard-failure categories.
- `notes`: why the case exists.

`must_include` is a weak signal, not a complete grader. A correct answer can use different wording. Use deterministic assertions for facts and a rubric for prose quality.

## Suggested harnesses

- **Caliper**: best first choice for Codex skill activation, repeated runs, and ablation.
- **skillfit**: compare two versions of the skill on the same tasks, including token and elapsed-time changes.
- **promptfoo**: use when you need a broader model matrix, CI integration, or red-team checks.
- **Local harness**: for a quick manual baseline before invoking a model.

## Baseline protocol

1. Run with the current user configuration but without the skill.
2. Run with the global policy only.
3. Run with the global policy and `technical-communication`.
4. Run with multiple skills to measure trigger interference.
5. Repeat each task at least 3 times; use 5 for noisy tasks.
6. Record hard failures separately from average quality.

See [rubrics.md](rubrics.md) and [thresholds.toml](thresholds.toml).
