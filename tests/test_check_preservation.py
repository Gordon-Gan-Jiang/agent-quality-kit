from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from check_preservation import compare_preservation  # noqa: E402


class PreservationTests(unittest.TestCase):
    def test_preserved_technical_facts(self) -> None:
        before = "在 `2026-11-30` 的回归测试中，`E1` 到 `E18` 的失败率为 `4.2%`，状态是 `degraded=True`。"
        after = "回归测试日期为 `2026-11-30`，覆盖 `E1` 到 `E18`，其中失败率是 `4.2%`；状态为 `degraded=True`。"
        result = compare_preservation(before, after)
        self.assertTrue(result["ok"], result)

    def test_detects_missing_number(self) -> None:
        before = "目标延迟是 120ms，失败率不超过 2%。"
        after = "目标延迟已经明显改善。"
        result = compare_preservation(before, after)
        self.assertFalse(result["ok"])
        self.assertIn("120ms", result["missing_critical"])
        self.assertIn("2%", result["missing_critical"])

    def test_detects_identifier_mutation(self) -> None:
        before = "运行 `uv run pytest tests/test_api.py -q`。"
        after = "运行测试即可。"
        result = compare_preservation(before, after)
        self.assertFalse(result["ok"])
        self.assertTrue(any("uv run pytest" in token for token in result["missing_critical"]))

    def test_added_tokens_are_warning_by_default(self) -> None:
        before = "失败率是 2%。"
        after = "失败率是 2%，覆盖 18 个用例。"
        result = compare_preservation(before, after)
        self.assertTrue(result["ok"])
        self.assertIn("18", result["added_critical"])

    def test_strict_mode_rejects_added_tokens(self) -> None:
        before = "失败率是 2%。"
        after = "失败率是 2%，覆盖 18 个用例。"
        result = compare_preservation(before, after, strict=True)
        self.assertFalse(result["ok"])
        self.assertIn("18", result["added_critical"])

    def test_strict_mode_detects_missing_negation(self) -> None:
        before = "不能把解析失败标记为无数据。"
        after = "把解析失败标记为无数据。"
        result = compare_preservation(before, after, strict=True)
        self.assertFalse(result["ok"])
        self.assertIn("不能", result["missing_negations"])


if __name__ == "__main__":
    unittest.main()
