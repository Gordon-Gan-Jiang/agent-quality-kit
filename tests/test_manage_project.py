from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from manage_project import (  # noqa: E402
    BEGIN_MARKER,
    END_MARKER,
    KitError,
    GLOBAL_FRAGMENT_REL,
    LEGACY_SKILL_REL,
    PLUGIN_SKILL_REL,
    PROJECT_FRAGMENT_REL,
    SKILL_REL,
    doctor_project,
    init_project,
    load_manifest,
    sync_project,
    uninstall_project,
)


def make_kit_root(base: Path) -> Path:
    kit = base / "kit"
    shutil.copytree(ROOT / PLUGIN_SKILL_REL, kit / PLUGIN_SKILL_REL)
    fragment = kit / PROJECT_FRAGMENT_REL
    fragment.parent.mkdir(parents=True)
    shutil.copy2(ROOT / PROJECT_FRAGMENT_REL, fragment)
    shutil.copy2(ROOT / GLOBAL_FRAGMENT_REL, kit / GLOBAL_FRAGMENT_REL)
    (kit / "pyproject.toml").write_text(
        '[project]\nname = "agent-quality-kit"\nversion = "0.2.1"\n',
        encoding="utf-8",
    )
    return kit


def make_project(base: Path, agents: str = "# Project rules\n\nKeep this.\n") -> Path:
    project = base / "project"
    project.mkdir()
    (project / "AGENTS.md").write_text(agents, encoding="utf-8")
    return project


def quiet(callable_obj, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return callable_obj(*args, **kwargs)


def downgrade_install_to_legacy(project: Path) -> Path:
    manifest_file = project / ".agent-quality-kit" / "install.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    new_prefix = SKILL_REL.as_posix() + "/"
    legacy_prefix = LEGACY_SKILL_REL.as_posix() + "/"
    manifest["managed_files"] = {
        legacy_prefix + relative[len(new_prefix) :]: digest
        for relative, digest in manifest["managed_files"].items()
    }
    manifest["skill"] = LEGACY_SKILL_REL.as_posix()
    manifest_file.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    legacy_skill = project / LEGACY_SKILL_REL
    legacy_skill.parent.mkdir(parents=True, exist_ok=True)
    (project / SKILL_REL).rename(legacy_skill)
    return legacy_skill


class ManageProjectTests(unittest.TestCase):
    def test_init_dry_run_does_not_modify_project(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            result = quiet(init_project, project, apply=False, force=False, kit_root=kit)
            self.assertEqual(result, 0)
            self.assertFalse((project / ".agent-quality-kit").exists())
            self.assertFalse((project / ".agents").exists())
            self.assertNotIn(BEGIN_MARKER, (project / "AGENTS.md").read_text(encoding="utf-8"))

    def test_init_installs_skill_agents_block_and_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            result = quiet(init_project, project, apply=True, force=False, kit_root=kit)
            self.assertEqual(result, 0)
            target_skill = project / ".agents" / "skills" / "tech-comm"
            self.assertEqual(
                (target_skill / "SKILL.md").read_text(encoding="utf-8"),
                (kit / PLUGIN_SKILL_REL / "SKILL.md").read_text(encoding="utf-8"),
            )
            agents = (project / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("Keep this.", agents)
            self.assertIn(BEGIN_MARKER, agents)
            self.assertIn(END_MARKER, agents)
            self.assertIn("Global technical communication contract", agents)
            self.assertIn("Technical expression", agents)
            manifest = load_manifest(project)
            self.assertIsNotNone(manifest)
            assert manifest is not None
            self.assertEqual(manifest["kit"]["version"], "0.2.1")
            self.assertEqual(len(manifest["managed_files"]), 6)

    def test_init_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            quiet(init_project, project, apply=True, force=False, kit_root=kit)
            before = (project / "AGENTS.md").read_text(encoding="utf-8")
            result = quiet(init_project, project, apply=True, force=False, kit_root=kit)
            after = (project / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(result, 0)
            self.assertEqual(before, after)

    def test_init_requires_force_for_existing_skill(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            existing = project / ".agents" / "skills" / "tech-comm"
            existing.mkdir(parents=True)
            (existing / "old.txt").write_text("old skill", encoding="utf-8")
            with self.assertRaises(KitError):
                quiet(init_project, project, apply=True, force=False, kit_root=kit)
            self.assertFalse((project / ".agent-quality-kit").exists())
            result = quiet(init_project, project, apply=True, force=True, kit_root=kit)
            self.assertEqual(result, 0)
            backups = list(
                (project / ".agent-quality-kit" / "backups").glob(
                    "init-*/.agents/skills/tech-comm/old.txt"
                )
            )
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(encoding="utf-8"), "old skill")

    def test_sync_updates_changed_source_file_and_version(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            quiet(init_project, project, apply=True, force=False, kit_root=kit)
            source_skill = kit / PLUGIN_SKILL_REL / "SKILL.md"
            source_skill.write_text(
                source_skill.read_text(encoding="utf-8") + "\nUpstream change.\n",
                encoding="utf-8",
            )
            (kit / "pyproject.toml").write_text(
                '[project]\nname = "agent-quality-kit"\nversion = "0.2.2"\n',
                encoding="utf-8",
            )
            result = quiet(sync_project, project, apply=True, force=False, kit_root=kit)
            self.assertEqual(result, 0)
            target_skill = project / ".agents" / "skills" / "tech-comm" / "SKILL.md"
            self.assertIn("Upstream change.", target_skill.read_text(encoding="utf-8"))
            manifest = load_manifest(project)
            assert manifest is not None
            self.assertEqual(manifest["kit"]["version"], "0.2.2")
            self.assertEqual(quiet(doctor_project, project, kit_root=kit), 0)

    def test_sync_adds_and_removes_upstream_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            quiet(init_project, project, apply=True, force=False, kit_root=kit)
            removed = kit / PLUGIN_SKILL_REL / "references" / "answer.md"
            removed.unlink()
            added = kit / PLUGIN_SKILL_REL / "references" / "new-reference.md"
            added.write_text("new reference\n", encoding="utf-8")
            result = quiet(sync_project, project, apply=True, force=False, kit_root=kit)
            self.assertEqual(result, 0)
            target_root = project / ".agents" / "skills" / "tech-comm"
            self.assertFalse((target_root / "references" / "answer.md").exists())
            self.assertEqual(
                (target_root / "references" / "new-reference.md").read_text(encoding="utf-8"),
                "new reference\n",
            )
            manifest = load_manifest(project)
            assert manifest is not None
            self.assertNotIn(
                ".agents/skills/tech-comm/references/answer.md",
                manifest["managed_files"],
            )
            self.assertIn(
                ".agents/skills/tech-comm/references/new-reference.md",
                manifest["managed_files"],
            )

    def test_sync_keeps_local_modification_when_upstream_is_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            quiet(init_project, project, apply=True, force=False, kit_root=kit)
            target = project / ".agents" / "skills" / "tech-comm" / "SKILL.md"
            target.write_text(target.read_text(encoding="utf-8") + "\nLocal change.\n", encoding="utf-8")
            result = quiet(sync_project, project, apply=True, force=False, kit_root=kit)
            self.assertEqual(result, 0)
            self.assertIn("Local change.", target.read_text(encoding="utf-8"))
            self.assertEqual(quiet(doctor_project, project, kit_root=kit), 1)

    def test_sync_conflict_requires_force_and_backs_up_local_content(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            quiet(init_project, project, apply=True, force=False, kit_root=kit)
            target = project / ".agents" / "skills" / "tech-comm" / "SKILL.md"
            target.write_text(target.read_text(encoding="utf-8") + "\nLocal change.\n", encoding="utf-8")
            source = kit / PLUGIN_SKILL_REL / "SKILL.md"
            source.write_text(source.read_text(encoding="utf-8") + "\nUpstream change.\n", encoding="utf-8")
            result = quiet(sync_project, project, apply=True, force=False, kit_root=kit)
            self.assertEqual(result, 1)
            self.assertIn("Local change.", target.read_text(encoding="utf-8"))
            result = quiet(sync_project, project, apply=True, force=True, kit_root=kit)
            self.assertEqual(result, 0)
            self.assertIn("Upstream change.", target.read_text(encoding="utf-8"))
            self.assertNotIn("Local change.", target.read_text(encoding="utf-8"))
            backups = list(
                (project / ".agent-quality-kit" / "backups").glob(
                    "sync-*/.agents/skills/tech-comm/SKILL.md"
                )
            )
            self.assertEqual(len(backups), 1)
            self.assertIn("Local change.", backups[0].read_text(encoding="utf-8"))

    def test_doctor_detects_missing_managed_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            quiet(init_project, project, apply=True, force=False, kit_root=kit)
            (project / ".agents/skills/tech-comm/references/answer.md").unlink()
            result = quiet(doctor_project, project, kit_root=kit)
            self.assertEqual(result, 1)

    def test_uninstall_removes_managed_assets_and_preserves_user_content(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(
                base,
                agents="# Project rules\n\nKeep this.\n\n# specflow\n\nKeep specflow.\n",
            )
            quiet(init_project, project, apply=True, force=False, kit_root=kit)
            user_file = project / ".agents/skills/tech-comm/notes.txt"
            user_file.write_text("user-owned", encoding="utf-8")
            result = quiet(uninstall_project, project, apply=True, force=False)
            self.assertEqual(result, 0)
            self.assertTrue(user_file.exists())
            agents = (project / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("Keep this.", agents)
            self.assertIn("Keep specflow.", agents)
            self.assertNotIn(BEGIN_MARKER, agents)
            self.assertNotIn(END_MARKER, agents)
            self.assertFalse((project / ".agent-quality-kit/install.json").exists())
            self.assertFalse((project / ".agent-quality-kit/backups").exists())

    def test_uninstall_requires_force_for_modified_managed_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            quiet(init_project, project, apply=True, force=False, kit_root=kit)
            target = project / ".agents" / "skills" / "tech-comm" / "SKILL.md"
            target.write_text(target.read_text(encoding="utf-8") + "\nLocal change.\n", encoding="utf-8")
            result = quiet(uninstall_project, project, apply=True, force=False)
            self.assertEqual(result, 1)
            self.assertTrue(target.exists())
            result = quiet(uninstall_project, project, apply=True, force=True)
            self.assertEqual(result, 0)
            self.assertFalse(target.exists())
            backups = list(
                (project / ".agent-quality-kit" / "backups").glob(
                    "uninstall-*/.agents/skills/tech-comm/SKILL.md"
                )
            )
            self.assertEqual(len(backups), 1)
            self.assertIn("Local change.", backups[0].read_text(encoding="utf-8"))

    def test_uninstall_force_backs_up_modified_agents_block(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            quiet(init_project, project, apply=True, force=False, kit_root=kit)
            agents_path = project / "AGENTS.md"
            agents_path.write_text(
                agents_path.read_text(encoding="utf-8").replace(
                    "Technical expression",
                    "Locally edited expression",
                ),
                encoding="utf-8",
            )
            result = quiet(uninstall_project, project, apply=True, force=False)
            self.assertEqual(result, 1)
            self.assertIn(BEGIN_MARKER, agents_path.read_text(encoding="utf-8"))
            result = quiet(uninstall_project, project, apply=True, force=True)
            self.assertEqual(result, 0)
            agents = agents_path.read_text(encoding="utf-8")
            self.assertIn("Keep this.", agents)
            self.assertNotIn(BEGIN_MARKER, agents)
            backups = list(
                (project / ".agent-quality-kit" / "backups").glob("uninstall-*/AGENTS.md")
            )
            self.assertEqual(len(backups), 1)
            self.assertIn("Locally edited expression", backups[0].read_text(encoding="utf-8"))

    def test_sync_migrates_legacy_skill_and_preserves_user_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            quiet(init_project, project, apply=True, force=False, kit_root=kit)
            legacy_skill = downgrade_install_to_legacy(project)
            user_file = legacy_skill / "notes.txt"
            user_file.write_text("user-owned", encoding="utf-8")

            result = quiet(sync_project, project, apply=True, force=False, kit_root=kit)

            self.assertEqual(result, 0)
            self.assertTrue((project / SKILL_REL / "SKILL.md").exists())
            self.assertFalse((legacy_skill / "SKILL.md").exists())
            self.assertTrue(user_file.exists())
            manifest = load_manifest(project)
            assert manifest is not None
            self.assertEqual(manifest["skill"], SKILL_REL.as_posix())
            self.assertTrue(
                all(
                    relative.startswith(SKILL_REL.as_posix() + "/")
                    for relative in manifest["managed_files"]
                )
            )
            self.assertEqual(quiet(doctor_project, project, kit_root=kit), 0)

    def test_sync_requires_force_when_legacy_skill_was_modified(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            kit = make_kit_root(base)
            project = make_project(base)
            quiet(init_project, project, apply=True, force=False, kit_root=kit)
            legacy_skill = downgrade_install_to_legacy(project)
            legacy_supported = legacy_skill / "SKILL.md"
            legacy_supported.write_text(
                legacy_supported.read_text(encoding="utf-8") + "\nLocal change.\n",
                encoding="utf-8",
            )

            result = quiet(sync_project, project, apply=True, force=False, kit_root=kit)

            self.assertEqual(result, 1)
            self.assertFalse((project / SKILL_REL).exists())
            self.assertTrue(legacy_supported.exists())
            result = quiet(sync_project, project, apply=True, force=True, kit_root=kit)
            self.assertEqual(result, 0)
            self.assertTrue((project / SKILL_REL / "SKILL.md").exists())
            self.assertFalse(legacy_supported.exists())
            backups = list(
                (project / ".agent-quality-kit" / "backups").glob(
                    "sync-*/.agents/skills/technical-communication/SKILL.md"
                )
            )
            self.assertEqual(len(backups), 1)
            self.assertIn("Local change.", backups[0].read_text(encoding="utf-8"))

    def test_manifest_rejects_managed_file_outside_project_skill(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project = Path(temp_dir) / "project"
            project.mkdir()
            manifest_path = project / ".agent-quality-kit" / "install.json"
            manifest_path.parent.mkdir()
            manifest_path.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "skill": ".agents/skills/tech-comm",
                        "managed_files": {"AGENTS.md": "deadbeef"},
                        "agents": {"path": "AGENTS.md", "sha256": "deadbeef"},
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaises(KitError):
                load_manifest(project)

    def test_manifest_rejects_path_escape(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project = Path(temp_dir) / "project"
            project.mkdir()
            manifest_path = project / ".agent-quality-kit" / "install.json"
            manifest_path.parent.mkdir()
            manifest_path.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "managed_files": {"../outside.md": "deadbeef"},
                        "agents": {"path": "AGENTS.md", "sha256": "deadbeef"},
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaises(KitError):
                load_manifest(project)


if __name__ == "__main__":
    unittest.main()
