#!/usr/bin/env python3
"""Validate the communication kit's structure, skill metadata, and eval cases."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ALLOWED_MODES = {"direct", "answer", "diagnose", "design", "deliver", "polish", "doc"}
CODEX_SHORT_DESCRIPTION_LIMIT = 30
MANIFEST_INTERFACE_KEYS = ("displayName", "shortDescription", "longDescription", "category")
REQUIRED_CASE_FIELDS = {
    "id",
    "category",
    "prompt",
    "expected_mode",
    "should_load",
    "explicit_skill",
    "must_include",
    "must_not",
    "hard_fail",
}


def read_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end == -1:
        return {}
    result: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        result[key.strip()] = value.strip().strip('"').strip("'")
    return result


def load_cases(path: Path) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            cases.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
    return cases


def load_manifest(path: Path, errors: list[str]) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"{path.name} is invalid JSON: {exc}")
        return {}
    if not isinstance(value, dict):
        errors.append(f"{path.name} must contain a JSON object")
        return {}
    return value


def validate_interface(root: Path, interface: dict[str, Any], label: str, errors: list[str]) -> None:
    for key in MANIFEST_INTERFACE_KEYS:
        if not isinstance(interface.get(key), str) or not interface[key].strip():
            errors.append(f"{label} interface is missing a non-empty {key}")

    short_description = interface.get("shortDescription")
    if isinstance(short_description, str) and len(short_description) > CODEX_SHORT_DESCRIPTION_LIMIT:
        errors.append(
            f"{label} interface.shortDescription has {len(short_description)} characters; "
            f"the public limit is {CODEX_SHORT_DESCRIPTION_LIMIT}"
        )

    for key in ("composerIcon", "logo"):
        value = interface.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{label} interface is missing {key}")
            continue
        target = (root / value).resolve()
        try:
            target.relative_to(root.resolve())
        except ValueError:
            errors.append(f"{label} interface.{key} must stay inside the repository")
            continue
        if not target.exists():
            errors.append(f"{label} interface.{key} points to a missing file: {value}")


def validate_manifest(root: Path, path: Path, portable: bool, errors: list[str]) -> dict[str, Any]:
    if not path.exists():
        return {}
    manifest = load_manifest(path, errors)
    if not manifest:
        return manifest

    required = ["name", "version", "description", "author"]
    if portable:
        required.append("$schema")
    else:
        required.extend(["skills", "interface"])
    for key in required:
        if not manifest.get(key):
            errors.append(f"{path.name} manifest missing field: {key}")

    if portable:
        extensions = manifest.get("extensions")
        openai = extensions.get("com.openai") if isinstance(extensions, dict) else None
        interface = openai.get("interface") if isinstance(openai, dict) else None
        if not isinstance(interface, dict):
            errors.append("portable plugin.json must define extensions.com.openai.interface")
        else:
            validate_interface(root, interface, "portable plugin.json", errors)
    else:
        interface = manifest.get("interface")
        if not isinstance(interface, dict):
            errors.append(".codex-plugin/plugin.json must define interface")
        else:
            validate_interface(root, interface, ".codex-plugin/plugin.json", errors)
        skill_dir = root / str(manifest.get("skills", ""))
        if manifest.get("skills") and not skill_dir.exists():
            errors.append(f".codex-plugin/plugin.json skills path does not exist: {manifest.get('skills')}")

    author = manifest.get("author")
    if author is not None and (not isinstance(author, dict) or not author.get("name")):
        errors.append(f"{path.name} author must contain a name")
    return manifest


def validate_repo(root: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    required = [
        root / "plugin.json",
        root / ".codex-plugin" / "plugin.json",
        root / "assets" / "composer-icon.svg",
        root / "assets" / "logo.svg",
        root / "core" / "AGENTS.fragment.md",
        root / "core" / "project-AGENTS.fragment.md",
        root / "skills" / "technical-communication" / "SKILL.md",
        root / "skills" / "technical-communication" / "agents" / "openai.yaml",
        root / "evals" / "cases" / "core.jsonl",
        root / "evals" / "thresholds.toml",
        root / "scripts" / "install.py",
        root / "scripts" / "check_preservation.py",
    ]
    for path in required:
        if not path.exists():
            errors.append(f"missing required file: {path.relative_to(root)}")

    skill_path = root / "skills" / "technical-communication" / "SKILL.md"
    if skill_path.exists():
        frontmatter = read_frontmatter(skill_path)
        name = frontmatter.get("name", "")
        description = frontmatter.get("description", "")
        if not NAME_RE.fullmatch(name):
            errors.append("SKILL.md name must use lowercase letters, digits, and hyphens")
        if len(description) < 40:
            errors.append("SKILL.md description is too short to support reliable routing")
        if len(description) > 600:
            errors.append("SKILL.md description is too long; keep trigger metadata concise")
        text = skill_path.read_text(encoding="utf-8")
        if "TODO" in text or "[TODO" in text:
            errors.append("SKILL.md still contains TODO placeholders")
        for ref in re.findall(r"\]\((references/[^)]+\.md)\)", text):
            if not (skill_path.parent / ref).exists():
                errors.append(f"SKILL.md references missing file: {ref}")

    portable = validate_manifest(root, root / "plugin.json", portable=True, errors=errors)
    compatibility = validate_manifest(
        root,
        root / ".codex-plugin" / "plugin.json",
        portable=False,
        errors=errors,
    )
    if portable and compatibility:
        for key in ("name", "version"):
            if portable.get(key) != compatibility.get(key):
                errors.append(f"plugin manifests disagree on {key}")

    cases_path = root / "evals" / "cases" / "core.jsonl"
    cases: list[dict[str, Any]] = []
    if cases_path.exists():
        try:
            cases = load_cases(cases_path)
        except ValueError as exc:
            errors.append(str(exc))
        else:
            ids: set[str] = set()
            for index, case in enumerate(cases, 1):
                missing = REQUIRED_CASE_FIELDS - case.keys()
                if missing:
                    errors.append(f"case {index} missing fields: {sorted(missing)}")
                    continue
                if case["id"] in ids:
                    errors.append(f"duplicate case id: {case['id']}")
                ids.add(case["id"])
                if case["expected_mode"] not in ALLOWED_MODES:
                    errors.append(f"case {case['id']} has invalid expected_mode: {case['expected_mode']}")
                if not isinstance(case["should_load"], bool):
                    errors.append(f"case {case['id']} should_load must be boolean")
                structured_modes = {"answer", "diagnose", "design", "deliver"}
                if case["should_load"] != (case["expected_mode"] in structured_modes):
                    errors.append(
                        f"case {case['id']} should_load must match whether expected_mode uses the skill"
                    )
                if not isinstance(case["must_include"], list) or not isinstance(case["must_not"], list):
                    errors.append(f"case {case['id']} must_include/must_not must be lists")
                if not isinstance(case["hard_fail"], list):
                    errors.append(f"case {case['id']} hard_fail must be a list")

    thresholds_path = root / "evals" / "thresholds.toml"
    if thresholds_path.exists():
        try:
            thresholds = tomllib.loads(thresholds_path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            errors.append(f"thresholds.toml is invalid: {exc}")
        else:
            minimum_cases = thresholds.get("coverage", {}).get("minimum_cases")
            if isinstance(minimum_cases, int) and len(cases) < minimum_cases:
                errors.append(f"only {len(cases)} eval cases; minimum is {minimum_cases}")
            required_categories = thresholds.get("coverage", {}).get("required_categories", [])
            if not isinstance(required_categories, list):
                errors.append("thresholds.toml coverage.required_categories must be a list")
            else:
                present = {case["category"] for case in cases if "category" in case}
                missing = sorted(set(required_categories) - present)
                if missing:
                    errors.append(f"eval cases missing required categories: {', '.join(missing)}")

    core_path = root / "core" / "AGENTS.fragment.md"
    if core_path.exists():
        core = core_path.read_text(encoding="utf-8")
        if len(core) > 5000:
            errors.append("global AGENTS fragment is too long; keep it under 5000 characters")
        if core.count("\n") > 80:
            warnings.append("global AGENTS fragment is getting long; review context budget")

    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    errors, warnings = validate_repo(args.root)
    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors, "warnings": warnings}, ensure_ascii=False, indent=2))
    else:
        for warning in warnings:
            print(f"warning: {warning}")
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        if not errors:
            print("OK: kit structure, skill metadata, and eval cases are valid.")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
