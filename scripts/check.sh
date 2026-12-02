#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python3 scripts/validate_kit.py
python3 -m unittest discover -s tests -v
python3 scripts/check_preservation.py \
  --before tests/fixtures/before.md \
  --after tests/fixtures/after.md \
  --strict
python3 -m compileall -q scripts tests

if [[ "${CHECK_AGNIX:-0}" == "1" ]]; then
  npx --yes agnix@0.62.0 --target codex .
fi

echo "OK: all local quality gates passed."
