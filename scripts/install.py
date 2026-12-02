#!/usr/bin/env python3
"""Safely install the thin global policy and the technical-communication skill."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

BEGIN_MARKER = "<!-- BEGIN agent-quality-kit -->"
END_MARKER = "<!-- END agent-quality-kit -->"


def merge_managed_block(existing: str, fragment: str) -> str:
    """Replace our managed block without touching other user content."""
    block = f"{BEGIN_MARKER}\n{fragment.rstrip()}\n{END_MARKER}\n"
    start = existing.find(BEGIN_MARKER)
    end = existing.find(END_MARKER)
    if start != -1 and end != -1 and end > start:
        end += len(END_MARKER)
        return existing[:start] + block.rstrip("\n") + existing[end:]
    if existing and not existing.endswith("\n"):
        existing += "\n"
    separator = "\n" if existing.strip() else ""
    return existing + separator + block


def install_skill(source: Path, target_home: Path) -> Path:
    skills_dir = target_home / "skills"
    skills_dir.mkdir(parents=True, exist_ok=True)
    target = skills_dir / source.name
    if target.exists() or target.is_symlink():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        backup = target.with_name(f"{target.name}.bak.{stamp}")
        target.rename(backup)
        print(f"backed up existing skill to {backup}")
    target.symlink_to(source, target_is_directory=True)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--target-home",
        type=Path,
        default=Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")),
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="Make changes; default is dry-run")
    mode.add_argument(
        "--print",
        "--dry-run",
        dest="dry_run",
        action="store_true",
        help="Preview the install without changing files (the default)",
    )
    parser.add_argument("--no-agents", action="store_true", help="Skip global AGENTS.md installation")
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parents[1]
    skill_source = (
        root / "plugins" / "engineering-communication" / "skills" / "technical-communication"
    )
    agents_fragment = root / "core" / "AGENTS.fragment.md"
    agents_target = args.target_home / "AGENTS.md"

    print(f"skill:  {skill_source} -> {args.target_home / 'skills' / skill_source.name}")
    if not args.no_agents:
        print(f"policy: {agents_fragment} -> managed block in {agents_target}")

    if not args.apply:
        print("dry run: pass --apply to install")
        return 0

    if not skill_source.exists() or not agents_fragment.exists():
        print("error: source files are missing", file=sys.stderr)
        return 2

    args.target_home.mkdir(parents=True, exist_ok=True)
    installed_skill = install_skill(skill_source, args.target_home)
    print(f"installed skill: {installed_skill}")

    if not args.no_agents:
        existing = agents_target.read_text(encoding="utf-8") if agents_target.exists() else ""
        updated = merge_managed_block(existing, agents_fragment.read_text(encoding="utf-8"))
        agents_target.write_text(updated, encoding="utf-8")
        print(f"updated policy: {agents_target}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
