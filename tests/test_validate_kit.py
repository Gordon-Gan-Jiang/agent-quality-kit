from __future__ import annotations

import json
import shutil
import sys
import tempfile
import tomllib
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
        self.assertGreaterEqual(len(cases), 20)

    def test_plugin_manifests_share_identity(self) -> None:
        plugin_root = ROOT / "plugins" / "engineering-communication"
        portable = json.loads((plugin_root / "plugin.json").read_text(encoding="utf-8"))
        compatibility = json.loads(
            (plugin_root / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8")
        )
        self.assertEqual(portable["name"], compatibility["name"])
        self.assertEqual(portable["version"], compatibility["version"])
        self.assertLessEqual(
            len(portable["extensions"]["com.openai"]["interface"]["shortDescription"]),
            30,
        )

    def test_repo_marketplace_matches_plugin_and_enables_project(self) -> None:
        marketplace = json.loads(
            (ROOT / ".agents" / "plugins" / "marketplace.json").read_text(encoding="utf-8")
        )
        plugin = json.loads(
            (
                ROOT
                / "plugins"
                / "engineering-communication"
                / "plugin.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(marketplace["name"], "agent-quality-kit")
        self.assertEqual(marketplace["plugins"][0]["name"], plugin["name"])
        self.assertEqual(
            marketplace["plugins"][0]["source"]["path"],
            "./plugins/engineering-communication",
        )

        config = tomllib.loads((ROOT / ".codex" / "config.toml").read_text(encoding="utf-8"))
        plugin_key = f"{plugin['name']}@{marketplace['name']}"
        self.assertIs(config["plugins"][plugin_key]["enabled"], True)

    def test_marketplace_rejects_source_outside_repository(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo = Path(temp_dir) / "repo"
            shutil.copytree(
                ROOT,
                repo,
                ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "results"),
            )
            marketplace_path = repo / ".agents" / "plugins" / "marketplace.json"
            marketplace = json.loads(marketplace_path.read_text(encoding="utf-8"))
            marketplace["plugins"][0]["source"]["path"] = "./../outside"
            marketplace_path.write_text(json.dumps(marketplace), encoding="utf-8")
            errors, _warnings = validate_repo(repo)
            self.assertTrue(any("inside the repository" in error for error in errors), errors)

    def test_marketplace_plugin_identity_must_match_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo = Path(temp_dir) / "repo"
            shutil.copytree(
                ROOT,
                repo,
                ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "results"),
            )
            marketplace_path = repo / ".agents" / "plugins" / "marketplace.json"
            marketplace = json.loads(marketplace_path.read_text(encoding="utf-8"))
            marketplace["plugins"][0]["name"] = "different-name"
            marketplace_path.write_text(json.dumps(marketplace), encoding="utf-8")
            errors, _warnings = validate_repo(repo)
            self.assertTrue(any("does not match plugin.json" in error for error in errors), errors)

    def test_pyproject_version_must_match_plugin_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo = Path(temp_dir) / "repo"
            shutil.copytree(
                ROOT,
                repo,
                ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "results"),
            )
            pyproject_path = repo / "pyproject.toml"
            pyproject_path.write_text(
                pyproject_path.read_text(encoding="utf-8").replace(
                    'version = "0.1.3"',
                    'version = "9.9.9"',
                ),
                encoding="utf-8",
            )
            errors, _warnings = validate_repo(repo)
            self.assertTrue(
                any("version does not match" in error for error in errors),
                errors,
            )

    def test_short_description_limit_is_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo = Path(temp_dir) / "repo"
            shutil.copytree(
                ROOT,
                repo,
                ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "results"),
            )
            manifest_path = repo / "plugins" / "engineering-communication" / "plugin.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["extensions"]["com.openai"]["interface"]["shortDescription"] = "x" * 31
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            errors, _warnings = validate_repo(repo)
            self.assertTrue(any("shortDescription" in error for error in errors), errors)

    def test_required_eval_categories_are_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo = Path(temp_dir) / "repo"
            shutil.copytree(
                ROOT,
                repo,
                ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "results"),
            )
            thresholds_path = repo / "evals" / "thresholds.toml"
            thresholds = thresholds_path.read_text(encoding="utf-8")
            thresholds_path.write_text(
                thresholds.replace(
                    '  "chat_rendering",',
                    '  "chat_rendering",\n  "missing_category",',
                ),
                encoding="utf-8",
            )
            errors, _warnings = validate_repo(repo)
            self.assertTrue(any("missing required categories" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
