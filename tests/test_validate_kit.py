from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_kit import load_cases, validate_repo  # noqa: E402


class ValidateKitTests(unittest.TestCase):
    def test_repository_is_valid(self) -> None:
        errors, _warnings = validate_repo(ROOT)
        self.assertEqual(errors, [])

    def test_eval_cases_have_unique_ids(self) -> None:
        cases = load_cases(ROOT / "evals" / "cases" / "core.jsonl")
        ids = [case["id"] for case in cases]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(cases), 15)

    def test_plugin_manifests_share_identity(self) -> None:
        portable = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        compatibility = json.loads(
            (ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8")
        )
        self.assertEqual(portable["name"], compatibility["name"])
        self.assertEqual(portable["version"], compatibility["version"])
        self.assertLessEqual(
            len(portable["extensions"]["com.openai"]["interface"]["shortDescription"]),
            30,
        )


if __name__ == "__main__":
    unittest.main()
