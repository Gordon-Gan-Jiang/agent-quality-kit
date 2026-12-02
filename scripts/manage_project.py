#!/usr/bin/env python3
"""Install and maintain agent-quality-kit assets inside a project."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tomllib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BEGIN_MARKER = "<!-- BEGIN agent-quality-kit-project -->"
END_MARKER = "<!-- END agent-quality-kit-project -->"
SCHEMA_VERSION = 1
DEFAULT_KIT_VERSION = "0.2.1"

MANIFEST_REL = Path(".agent-quality-kit/install.json")
LEGACY_SKILL_REL = Path(".agents/skills/technical-communication")
SKILL_REL = Path(".agents/skills/tech-comm")
PLUGIN_SKILL_REL = Path("plugins/engineering-communication/skills/tech-comm")
GLOBAL_FRAGMENT_REL = Path("core/AGENTS.fragment.md")
PROJECT_FRAGMENT_REL = Path("core/project-AGENTS.fragment.md")


class KitError(Exception):
    """A user-actionable project installation error."""


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_text(value: str) -> str:
    return sha256_bytes(value.encode("utf-8"))


def sha256_path(path: Path) -> str | None:
    if not path.exists() or path.is_dir():
        return None
    return sha256_bytes(path.read_bytes())


def safe_project_path(project_root: Path, relative: str | Path) -> Path:
    candidate = (project_root / relative).resolve()
    root = project_root.resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise KitError(f"managed path escapes project root: {relative}") from exc
    return candidate


def read_kit_version(kit_root: Path) -> str:
    pyproject = kit_root / "pyproject.toml"
    if pyproject.exists():
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError:
            return DEFAULT_KIT_VERSION
        version = data.get("project", {}).get("version")
        if isinstance(version, str) and version:
            return version
    return DEFAULT_KIT_VERSION


def iter_skill_files(skill_root: Path) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for path in sorted(skill_root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(skill_root)
        if any(part in {"__pycache__", ".git"} for part in relative.parts):
            continue
        if path.name == ".DS_Store" or path.suffix == ".pyc":
            continue
        files[relative.as_posix()] = path.read_bytes()
    return files


@dataclass(frozen=True)
class SourceBundle:
    root: Path
    version: str
    skill_root: Path
    agents_fragment: str
    skill_files: dict[str, bytes]

    @classmethod
    def load(cls, kit_root: Path) -> "SourceBundle":
        skill_root = kit_root / PLUGIN_SKILL_REL
        global_fragment_path = kit_root / GLOBAL_FRAGMENT_REL
        project_fragment_path = kit_root / PROJECT_FRAGMENT_REL
        if not skill_root.is_dir():
            raise KitError(f"skill source is missing: {skill_root}")
        if not global_fragment_path.is_file():
            raise KitError(f"global AGENTS fragment is missing: {global_fragment_path}")
        if not project_fragment_path.is_file():
            raise KitError(
                f"project AGENTS fragment is missing: {project_fragment_path}"
            )
        agents_fragment = (
            global_fragment_path.read_text(encoding="utf-8").rstrip()
            + "\n\n"
            + project_fragment_path.read_text(encoding="utf-8").strip()
        )
        return cls(
            root=kit_root,
            version=read_kit_version(kit_root),
            skill_root=skill_root,
            agents_fragment=agents_fragment,
            skill_files=iter_skill_files(skill_root),
        )


@dataclass
class AssetChange:
    action: str
    relative: str
    target: Path
    content: bytes | None = None


@dataclass
class ProjectPlan:
    changes: list[AssetChange]
    conflicts: list[str]
    warnings: list[str]
    agents_action: str
    agents_content: str | None


def build_managed_block(fragment: str) -> str:
    return f"{BEGIN_MARKER}\n{fragment.rstrip()}\n{END_MARKER}"


def extract_managed_block(text: str) -> str | None:
    starts = text.count(BEGIN_MARKER)
    ends = text.count(END_MARKER)
    if starts == 0 and ends == 0:
        return None
    if starts != 1 or ends != 1:
        raise KitError("project AGENTS.md managed block markers must appear exactly once")
    start = text.index(BEGIN_MARKER)
    end = text.index(END_MARKER)
    if end < start:
        raise KitError("project AGENTS.md managed block end marker appears before start marker")
    return text[start : end + len(END_MARKER)]


def upsert_managed_block(existing: str, fragment: str) -> str:
    block = build_managed_block(fragment)
    current = extract_managed_block(existing)
    if current is not None:
        start = existing.index(BEGIN_MARKER)
        end = existing.index(END_MARKER) + len(END_MARKER)
        return existing[:start] + block + existing[end:]
    if existing and not existing.endswith("\n"):
        existing += "\n"
    separator = "\n" if existing.strip() else ""
    return f"{existing}{separator}{block}\n"


def remove_managed_block(existing: str) -> tuple[str, bool]:
    current = extract_managed_block(existing)
    if current is None:
        return existing, False
    start = existing.index(BEGIN_MARKER)
    end = existing.index(END_MARKER) + len(END_MARKER)
    before = existing[:start].rstrip("\n")
    after = existing[end:].lstrip("\n")
    if before and after:
        return f"{before}\n\n{after}\n", True
    if before:
        return f"{before}\n", True
    if after:
        return f"{after}\n", True
    return "", True


def manifest_path(project_root: Path) -> Path:
    return safe_project_path(project_root, MANIFEST_REL)


def load_manifest(project_root: Path) -> dict[str, Any] | None:
    path = manifest_path(project_root)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise KitError(f"invalid install manifest: {exc}") from exc
    if not isinstance(data, dict):
        raise KitError("install manifest must contain a JSON object")
    if data.get("schema_version") != SCHEMA_VERSION:
        raise KitError(
            f"unsupported install manifest schema: {data.get('schema_version')!r}"
        )
    managed = data.get("managed_files")
    if not isinstance(managed, dict):
        raise KitError("install manifest managed_files must be an object")
    skill_value = data.get("skill")
    if skill_value is None:
        skill_value = SKILL_REL.as_posix()
    if skill_value not in (SKILL_REL.as_posix(), LEGACY_SKILL_REL.as_posix()):
        raise KitError("install manifest skill path is unsupported")
    skill_prefix = str(skill_value) + "/"
    for relative, digest in managed.items():
        if not isinstance(relative, str) or not isinstance(digest, str):
            raise KitError("install manifest managed_files must map paths to hashes")
        if not relative.startswith(skill_prefix):
            raise KitError(f"managed file is outside the project skill: {relative}")
        safe_project_path(project_root, relative)
    agents = data.get("agents")
    if agents is not None:
        if not isinstance(agents, dict) or not isinstance(agents.get("sha256"), str):
            raise KitError("install manifest agents entry is invalid")
        if agents.get("path") != "AGENTS.md":
            raise KitError("install manifest agents.path must be AGENTS.md")
        safe_project_path(project_root, "AGENTS.md")
    return data


def write_manifest(project_root: Path, manifest: dict[str, Any]) -> None:
    path = manifest_path(project_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def manifest_for_source(
    source: SourceBundle,
    *,
    installed_at: str,
    last_sync_at: str,
) -> dict[str, Any]:
    managed_files = {
        (SKILL_REL / relative).as_posix(): sha256_bytes(content)
        for relative, content in source.skill_files.items()
    }
    agents_block = build_managed_block(source.agents_fragment)
    return {
        "schema_version": SCHEMA_VERSION,
        "kit": {
            "name": "agent-quality-kit",
            "version": source.version,
        },
        "skill": SKILL_REL.as_posix(),
        "managed_files": managed_files,
        "agents": {
            "path": "AGENTS.md",
            "begin_marker": BEGIN_MARKER,
            "end_marker": END_MARKER,
            "sha256": sha256_text(agents_block),
        },
        "installed_at": installed_at,
        "last_sync_at": last_sync_at,
    }


def backup_target(project_root: Path, target: Path, label: str) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    relative = target.relative_to(project_root.resolve())
    backup_root = safe_project_path(
        project_root,
        Path(".agent-quality-kit") / "backups" / f"{label}-{stamp}",
    )
    destination = backup_root / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    if target.is_dir() and not target.is_symlink():
        shutil.copytree(target, destination)
    else:
        shutil.copy2(target, destination, follow_symlinks=False)
    return destination


def remove_empty_parents(path: Path, stop: Path) -> None:
    current = path
    while current != stop and current.exists():
        try:
            current.rmdir()
        except OSError:
            break
        current = current.parent


def skill_target(project_root: Path, relative: str) -> Path:
    return safe_project_path(project_root, Path(SKILL_REL) / relative)


def init_project(
    project_root: Path,
    *,
    apply: bool,
    force: bool,
    kit_root: Path | None = None,
) -> int:
    source = SourceBundle.load(kit_root or Path(__file__).resolve().parents[1])
    project_root = project_root.resolve()
    if not project_root.is_dir():
        raise KitError(f"project directory does not exist: {project_root}")
    existing_manifest = load_manifest(project_root)
    if existing_manifest is not None:
        print(f"already initialized: {manifest_path(project_root)}")
        print("use `sync --apply` to update managed assets")
        return 0

    target_skill = safe_project_path(project_root, SKILL_REL)
    if target_skill.exists() or target_skill.is_symlink():
        if not force:
            raise KitError(
                f"skill path already exists without an install manifest: {target_skill}; "
                "use --force to back it up and replace it"
            )

    agents_path = safe_project_path(project_root, "AGENTS.md")
    existing_agents = agents_path.read_text(encoding="utf-8") if agents_path.exists() else ""
    extract_managed_block(existing_agents)

    changes = [
        AssetChange(
            "add",
            (SKILL_REL / relative).as_posix(),
            skill_target(project_root, relative),
            content,
        )
        for relative, content in source.skill_files.items()
    ]
    agents_content = upsert_managed_block(existing_agents, source.agents_fragment)
    agents_action = "add" if not existing_agents else "update"

    print(f"project: {project_root}")
    print(f"kit:     {source.version}")
    print(f"skill:   {SKILL_REL.as_posix()} ({len(changes)} files)")
    print(f"agents:  {agents_path} ({agents_action})")
    if not apply:
        print("dry run: pass --apply to install")
        return 0

    if target_skill.exists() or target_skill.is_symlink():
        backup = backup_target(project_root, target_skill, "init")
        print(f"backed up existing skill to {backup}")
        if target_skill.is_dir() and not target_skill.is_symlink():
            shutil.rmtree(target_skill)
        else:
            target_skill.unlink()
    target_skill.mkdir(parents=True, exist_ok=True)
    for change in changes:
        assert change.content is not None
        change.target.parent.mkdir(parents=True, exist_ok=True)
        change.target.write_bytes(change.content)
    agents_path.parent.mkdir(parents=True, exist_ok=True)
    agents_path.write_text(agents_content, encoding="utf-8")

    now = utc_now()
    manifest = manifest_for_source(source, installed_at=now, last_sync_at=now)
    write_manifest(project_root, manifest)
    print(f"installed {len(changes)} managed files")
    return 0


def plan_sync(
    project_root: Path,
    source: SourceBundle,
    manifest: dict[str, Any],
) -> ProjectPlan:
    changes: list[AssetChange] = []
    conflicts: list[str] = []
    warnings: list[str] = []
    old_managed = manifest["managed_files"]
    if manifest.get("skill") == LEGACY_SKILL_REL.as_posix():
        warnings.append(
            f"legacy skill migration: {LEGACY_SKILL_REL.as_posix()} -> "
            f"{SKILL_REL.as_posix()}"
        )
    source_targets = {
        (SKILL_REL / relative).as_posix(): content
        for relative, content in source.skill_files.items()
    }

    for relative, content in source.skill_files.items():
        target_relative = (SKILL_REL / relative).as_posix()
        target = skill_target(project_root, relative)
        current_hash = sha256_path(target)
        old_hash = old_managed.get(target_relative)
        new_hash = sha256_bytes(content)
        if current_hash is None:
            changes.append(AssetChange("add", target_relative, target, content))
        elif old_hash is None:
            if current_hash != new_hash:
                conflicts.append(f"unmanaged file exists: {target_relative}")
                changes.append(AssetChange("conflict", target_relative, target, content))
        elif current_hash == old_hash:
            if new_hash != old_hash:
                changes.append(AssetChange("update", target_relative, target, content))
        elif current_hash == new_hash:
            continue
        elif new_hash == old_hash:
            warnings.append(f"local modification kept: {target_relative}")
        else:
            conflicts.append(f"local modification conflicts with upstream: {target_relative}")
            changes.append(AssetChange("conflict", target_relative, target, content))

    for target_relative, old_hash in old_managed.items():
        if target_relative in source_targets:
            continue
        target = safe_project_path(project_root, target_relative)
        current_hash = sha256_path(target)
        if current_hash is None:
            continue
        if current_hash == old_hash:
            changes.append(AssetChange("remove", target_relative, target))
        else:
            conflicts.append(f"removed upstream but modified locally: {target_relative}")
            changes.append(AssetChange("conflict", target_relative, target))

    agents_path = safe_project_path(project_root, "AGENTS.md")
    existing_agents = agents_path.read_text(encoding="utf-8") if agents_path.exists() else ""
    try:
        current_block = extract_managed_block(existing_agents)
    except KitError as exc:
        conflicts.append(str(exc))
        agents_action = "conflict"
        agents_content = None
    else:
        old_sha = manifest.get("agents", {}).get("sha256")
        new_block = build_managed_block(source.agents_fragment)
        new_sha = sha256_text(new_block)
        current_sha = sha256_text(current_block) if current_block is not None else None
        if current_block is None:
            agents_action = "add"
            agents_content = upsert_managed_block(existing_agents, source.agents_fragment)
        elif current_sha == old_sha:
            if new_sha != old_sha:
                agents_action = "update"
                agents_content = upsert_managed_block(existing_agents, source.agents_fragment)
            else:
                agents_action = "none"
                agents_content = None
        elif current_sha == new_sha:
            agents_action = "none"
            agents_content = None
        elif new_sha == old_sha:
            agents_action = "none"
            agents_content = None
            warnings.append("local AGENTS.md managed block modification kept")
        else:
            agents_action = "conflict"
            agents_content = upsert_managed_block(existing_agents, source.agents_fragment)
            conflicts.append("local AGENTS.md managed block conflicts with upstream")

    return ProjectPlan(changes, conflicts, warnings, agents_action, agents_content)


def print_plan(plan: ProjectPlan, *, applied: bool) -> None:
    verb = "apply" if applied else "planned"
    for change in plan.changes:
        if change.action == "conflict":
            label = "conflict"
        elif change.action == "remove":
            label = "remove"
        else:
            label = change.action
        print(f"{verb} {label:8} {change.relative}")
    if plan.agents_action != "none":
        print(f"{verb} agents   AGENTS.md ({plan.agents_action})")
    for warning in plan.warnings:
        print(f"warning: {warning}")
    for conflict in plan.conflicts:
        print(f"conflict: {conflict}", file=sys.stderr)


def apply_plan(
    project_root: Path,
    source: SourceBundle,
    manifest: dict[str, Any],
    plan: ProjectPlan,
    *,
    force: bool,
) -> int:
    if plan.conflicts and not force:
        print_plan(plan, applied=False)
        print("sync aborted; resolve conflicts or pass --force", file=sys.stderr)
        return 1

    for change in plan.changes:
        conflict = change.action == "conflict"
        if conflict and change.target.exists():
            backup = backup_target(project_root, change.target, "sync")
            print(f"backed up conflicting file to {backup}")
        if change.action == "remove" or (conflict and change.content is None):
            if change.target.exists():
                change.target.unlink()
                remove_empty_parents(change.target.parent, project_root)
            continue
        if change.action in {"add", "update", "conflict"}:
            assert change.content is not None
            change.target.parent.mkdir(parents=True, exist_ok=True)
            change.target.write_bytes(change.content)

    agents_path = safe_project_path(project_root, "AGENTS.md")
    if plan.agents_action in {"add", "update"} or (
        plan.agents_action == "conflict" and force
    ):
        if plan.agents_action == "conflict" and agents_path.exists():
            backup = backup_target(project_root, agents_path, "sync")
            print(f"backed up conflicting AGENTS.md to {backup}")
        if plan.agents_content is None:
            raise KitError(
                "cannot rewrite malformed AGENTS.md managed block; fix the markers and rerun sync"
            )
        agents_path.parent.mkdir(parents=True, exist_ok=True)
        agents_path.write_text(plan.agents_content, encoding="utf-8")

    now = utc_now()
    installed_at = manifest.get("installed_at", now)
    updated = manifest_for_source(
        source,
        installed_at=str(installed_at),
        last_sync_at=now,
    )
    write_manifest(project_root, updated)
    print_plan(plan, applied=True)
    return 0


def sync_project(
    project_root: Path,
    *,
    apply: bool,
    force: bool,
    kit_root: Path | None = None,
) -> int:
    project_root = project_root.resolve()
    if not project_root.is_dir():
        raise KitError(f"project directory does not exist: {project_root}")
    manifest = load_manifest(project_root)
    if manifest is None:
        raise KitError(
            f"project is not initialized: {manifest_path(project_root)}; run `init --apply` first"
        )
    source = SourceBundle.load(kit_root or Path(__file__).resolve().parents[1])
    plan = plan_sync(project_root, source, manifest)
    print(f"project: {project_root}")
    print(f"kit:     {source.version}")
    if not apply:
        print_plan(plan, applied=False)
        if plan.conflicts:
            print("dry run: conflicts require --force or manual resolution", file=sys.stderr)
            return 1
        print("dry run: pass --apply to update")
        return 0
    return apply_plan(project_root, source, manifest, plan, force=force)


def doctor_project(
    project_root: Path,
    *,
    as_json: bool = False,
    kit_root: Path | None = None,
) -> int:
    project_root = project_root.resolve()
    errors: list[str] = []
    warnings: list[str] = []
    try:
        manifest = load_manifest(project_root)
    except KitError as exc:
        manifest = None
        errors.append(str(exc))
    if manifest is None and not errors:
        errors.append("install manifest is missing; run `init --apply` first")

    if manifest is not None:
        for relative, expected in manifest["managed_files"].items():
            target = safe_project_path(project_root, relative)
            if not target.exists():
                errors.append(f"managed file is missing: {relative}")
                continue
            actual = sha256_path(target)
            if actual != expected:
                errors.append(f"managed file was modified: {relative}")

        agents_path = safe_project_path(project_root, "AGENTS.md")
        if not agents_path.exists():
            errors.append("AGENTS.md is missing")
        else:
            try:
                current_block = extract_managed_block(agents_path.read_text(encoding="utf-8"))
            except KitError as exc:
                errors.append(str(exc))
            else:
                expected_agents = manifest.get("agents", {}).get("sha256")
                if current_block is None:
                    errors.append("AGENTS.md managed block is missing")
                elif sha256_text(current_block) != expected_agents:
                    errors.append("AGENTS.md managed block was modified")

        current_version = read_kit_version(
            kit_root or Path(__file__).resolve().parents[1]
        )
        manifest_version = manifest.get("kit", {}).get("version")
        if manifest_version != current_version:
            warnings.append(
                f"project is on kit {manifest_version}; current kit is {current_version}; "
                "run `sync --apply`"
            )
        if manifest.get("skill") == LEGACY_SKILL_REL.as_posix():
            warnings.append(
                f"project uses legacy skill path {LEGACY_SKILL_REL.as_posix()}; "
                "run `sync --apply` to migrate"
            )

    config_path = safe_project_path(project_root, ".codex/config.toml")
    if config_path.exists():
        try:
            tomllib.loads(config_path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            errors.append(f".codex/config.toml is invalid: {exc}")

    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    global_skill = codex_home / "skills" / SKILL_REL.name
    if global_skill.exists():
        warnings.append(
            f"global skill also exists: {global_skill}; avoid relying on two copies of the same skill"
        )
    legacy_global_skill = codex_home / "skills" / LEGACY_SKILL_REL.name
    if legacy_global_skill.exists():
        warnings.append(
            f"legacy global skill also exists: {legacy_global_skill}; "
            "remove it or rerun the global installer to back it up"
        )

    result = {
        "ok": not errors,
        "project": str(project_root),
        "errors": errors,
        "warnings": warnings,
    }
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"project: {project_root}")
        for warning in warnings:
            print(f"warning: {warning}")
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        if not errors:
            print("OK: project assets are healthy.")
    return 0 if not errors else 1


def uninstall_project(project_root: Path, *, apply: bool, force: bool) -> int:
    project_root = project_root.resolve()
    manifest = load_manifest(project_root)
    if manifest is None:
        raise KitError(f"project is not initialized: {manifest_path(project_root)}")

    removals: list[Path] = []
    conflicts: list[str] = []
    for relative, expected in manifest["managed_files"].items():
        target = safe_project_path(project_root, relative)
        if not target.exists():
            continue
        if sha256_path(target) == expected:
            removals.append(target)
        else:
            conflicts.append(f"managed file was modified: {relative}")
            if force:
                removals.append(target)

    agents_path = safe_project_path(project_root, "AGENTS.md")
    agents_text: str | None = None
    managed_block_present = False
    agents_conflict = False
    if agents_path.exists():
        agents_text = agents_path.read_text(encoding="utf-8")
        try:
            current_block = extract_managed_block(agents_text)
        except KitError as exc:
            conflicts.append(str(exc))
            current_block = None
        if current_block is not None:
            managed_block_present = True
            expected_agents = manifest.get("agents", {}).get("sha256")
            if sha256_text(current_block) != expected_agents:
                agents_conflict = True
                conflicts.append("AGENTS.md managed block was modified")

    if conflicts and not force:
        for conflict in conflicts:
            print(f"conflict: {conflict}", file=sys.stderr)
        print("uninstall aborted; resolve conflicts or pass --force", file=sys.stderr)
        return 1

    print(f"project: {project_root}")
    for target in removals:
        print(f"remove {target.relative_to(project_root)}")
    if managed_block_present:
        print("remove AGENTS.md managed block")
    if not apply:
        print("dry run: pass --apply to uninstall")
        return 0

    skill_root = safe_project_path(
        project_root, manifest.get("skill") or SKILL_REL.as_posix()
    )
    for target in removals:
        if force and target.exists():
            backup = backup_target(project_root, target, "uninstall")
            print(f"backed up {target.relative_to(project_root)} to {backup}")
        if target.exists():
            target.unlink()
    if agents_text is not None and managed_block_present:
        if force and agents_conflict:
            backup = backup_target(project_root, agents_path, "uninstall")
            print(f"backed up modified AGENTS.md to {backup}")
        updated_agents, removed = remove_managed_block(agents_text)
        if removed:
            agents_path.write_text(updated_agents, encoding="utf-8")

    manifest_file = manifest_path(project_root)
    if manifest_file.exists():
        manifest_file.unlink()
    remove_empty_parents(skill_root, project_root)
    remove_empty_parents(manifest_file.parent, project_root)
    print("uninstalled project-managed assets")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {read_kit_version(Path(__file__).resolve().parents[1])}",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Install project-managed assets")
    init_parser.add_argument("--project", type=Path, default=Path("."))
    init_parser.add_argument("--apply", action="store_true", help="Make changes; default is dry-run")
    init_parser.add_argument(
        "--force", action="store_true", help="Back up and replace existing assets"
    )

    sync_parser = subparsers.add_parser("sync", help="Update project-managed assets")
    sync_parser.add_argument("--project", type=Path, default=Path("."))
    sync_parser.add_argument("--apply", action="store_true", help="Make changes; default is dry-run")
    sync_parser.add_argument(
        "--force", action="store_true", help="Back up and replace conflicts"
    )

    doctor_parser = subparsers.add_parser("doctor", help="Check project-managed assets")
    doctor_parser.add_argument("--project", type=Path, default=Path("."))
    doctor_parser.add_argument("--json", action="store_true", help="Emit machine-readable output")

    uninstall_parser = subparsers.add_parser("uninstall", help="Remove project-managed assets")
    uninstall_parser.add_argument("--project", type=Path, default=Path("."))
    uninstall_parser.add_argument(
        "--apply", action="store_true", help="Make changes; default is dry-run"
    )
    uninstall_parser.add_argument(
        "--force", action="store_true", help="Back up and remove modified assets"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "init":
            return init_project(args.project, apply=args.apply, force=args.force)
        if args.command == "sync":
            return sync_project(args.project, apply=args.apply, force=args.force)
        if args.command == "doctor":
            return doctor_project(args.project, as_json=args.json)
        if args.command == "uninstall":
            return uninstall_project(args.project, apply=args.apply, force=args.force)
    except KitError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
