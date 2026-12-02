# Changelog

## v0.2.1 — 2026-12-02

- Simplified the chat rendering contract: lead with one bold conclusion, use inline code for exact technical tokens, and reserve tables for comparisons.
- Made explicit that Codex chat should not use text color, HTML, or decorative symbols for emphasis.
- Folded the chat rendering reference into the main skill so there is one shorter, more enforceable rule set.

## v0.2.0 — 2026-12-02

- **Breaking:** renamed the explicit skill command from `$technical-communication` to `$tech-comm`.
- Renamed the distributable skill directory to `plugins/engineering-communication/skills/tech-comm/`.
- Added automatic migration for existing project installs, including conflict detection, `--force` backups, legacy-file cleanup, and preservation of user-created files.
- Added global-install migration that backs up a legacy `technical-communication` skill before installing `tech-comm`.
- Updated plugin manifests, defaults, evaluation cases, docs, and version references.

## v0.1.3 — 2026-12-02

- Added a project-level lifecycle: `init`, `sync`, `doctor`, and `uninstall`.
- Added `.agent-quality-kit/install.json` with version, managed-file hashes, and `AGENTS.md` block hashes.
- Added independent `<!-- BEGIN agent-quality-kit-project -->` managed blocks containing both the global contract and project-specific rules; specflow blocks can coexist.
- Added dry-run defaults, local-modification detection, conflict refusal, `--force` backups, and safe uninstall.
- Added project installation tests and version-consistency validation.
- Documented the project-asset path as the recommended workflow and kept Codex plugin installation as an optional discovery path.

## v0.1.2 — 2026-12-02

- Added a repo marketplace so the plugin can be discovered and installed from the Codex Plugins Directory.
- Moved distributable plugin files into `plugins/engineering-communication/` to follow the common Codex plugin layout.
- Added project-scoped plugin enablement through `.codex/config.toml`.
- Added marketplace structure, path containment, identity, and policy validation with unit tests.
- Documented project-local installation, self-contained project distribution, and CLI fallback.

## v0.1.1 — 2026-12-02

- Added explicit chat rendering guidance for minimal bold, inline code, tables, and warnings.
- Added a chat rendering reference and a dedicated evaluation case.
- Added capability-testing matrix documenting what is automated, integrated, or still unverified.
- Expanded unit tests for full installation, skill backup, invalid manifests, required categories, and strict preservation checks.

## v0.1.0 — 2026-12-02

- Added a thin global communication contract and project-level fragment.
- Added the `technical-communication` skill with four task-specific references.
- Added deterministic preservation checks for rewrites.
- Added repository, manifest, and eval-case validation.
- Added a dry-run-first installer with managed global `AGENTS.md` updates.
- Added 19 evaluation cases and quality thresholds.
- Added portable and Codex compatibility plugin manifests with local icon assets.
- Added local and CI quality gates.
