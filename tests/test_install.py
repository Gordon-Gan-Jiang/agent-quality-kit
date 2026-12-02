from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from install import END_MARKER, main, merge_managed_block  # noqa: E402


class InstallTests(unittest.TestCase):
    def test_managed_block_preserves_user_content(self) -> None:
        existing = "# User rules\n\nKeep this.\n"
        fragment = "## Managed\n\n- Rule A\n"
        merged = merge_managed_block(existing, fragment)
        self.assertIn("Keep this.", merged)
        self.assertIn("- Rule A", merged)
        self.assertIn(END_MARKER, merged)

    def test_managed_block_is_replaced_not_duplicated(self) -> None:
        fragment_one = "## Managed\n\n- Rule A\n"
        fragment_two = "## Managed\n\n- Rule B\n"
        merged = merge_managed_block("# User rules\n", fragment_one)
        updated = merge_managed_block(merged, fragment_two)
        self.assertEqual(updated.count("BEGIN agent-quality-kit"), 1)
        self.assertIn("- Rule B", updated)
        self.assertNotIn("- Rule A", updated)

    def test_print_mode_does_not_modify_target(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target_home = Path(temp_dir)
            with contextlib.redirect_stdout(io.StringIO()):
                result = main(["--target-home", str(target_home), "--print"])
            self.assertEqual(result, 0)
            self.assertFalse((target_home / "skills").exists())
            self.assertFalse((target_home / "AGENTS.md").exists())

    def test_apply_can_install_only_the_skill(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target_home = Path(temp_dir)
            with contextlib.redirect_stdout(io.StringIO()):
                result = main(["--target-home", str(target_home), "--apply", "--no-agents"])
            installed = target_home / "skills" / "tech-comm"
            self.assertEqual(result, 0)
            self.assertTrue(installed.is_symlink())
            self.assertFalse((target_home / "AGENTS.md").exists())

    def test_apply_installs_managed_block_with_existing_user_content(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target_home = Path(temp_dir)
            agents_path = target_home / "AGENTS.md"
            agents_path.write_text("# User rules\n\nKeep this.\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                result = main(["--target-home", str(target_home), "--apply"])
            text = agents_path.read_text(encoding="utf-8")
            self.assertEqual(result, 0)
            self.assertIn("Keep this.", text)
            self.assertIn("BEGIN agent-quality-kit", text)
            self.assertIn("Global technical communication contract", text)

    def test_existing_skill_is_backed_up_before_replacement(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target_home = Path(temp_dir)
            existing = target_home / "skills" / "tech-comm"
            existing.mkdir(parents=True)
            (existing / "old.txt").write_text("old skill", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                result = main(["--target-home", str(target_home), "--apply", "--no-agents"])
            backups = list((target_home / "skills").glob("tech-comm.bak.*"))
            self.assertEqual(result, 0)
            self.assertEqual(len(backups), 1)
            self.assertEqual((backups[0] / "old.txt").read_text(encoding="utf-8"), "old skill")
            self.assertTrue(existing.is_symlink())

    def test_legacy_skill_is_backed_up_during_migration(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target_home = Path(temp_dir)
            legacy = target_home / "skills" / "technical-communication"
            legacy.mkdir(parents=True)
            (legacy / "old.txt").write_text("legacy skill", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                result = main(["--target-home", str(target_home), "--apply", "--no-agents"])
            backups = list(
                (target_home / "skills").glob("technical-communication.bak.*")
            )
            self.assertEqual(result, 0)
            self.assertFalse(legacy.exists())
            self.assertEqual(len(backups), 1)
            self.assertEqual(
                (backups[0] / "old.txt").read_text(encoding="utf-8"),
                "legacy skill",
            )
            self.assertTrue((target_home / "skills" / "tech-comm").is_symlink())


if __name__ == "__main__":
    unittest.main()
