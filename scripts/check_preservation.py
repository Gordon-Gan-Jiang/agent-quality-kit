#!/usr/bin/env python3
"""Guard against technical facts being lost or changed during rewriting."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Iterable

BACKTICK_RE = re.compile(r"`([^`\n]+)`")
NUMBER_RE = re.compile(
    r"(?<![\w.])[-+]?(?:\d+(?:\.\d+)?|\.\d+)"
    r"(?:%|ms|s|m|h|d|KB|MB|GB|TB|元|万元|亿元|倍|个|次|天|日|月|年|分钟|秒|小时)?"
    r"(?![\w.])"
)
PATH_RE = re.compile(r"(?<![\w])(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+")
FLAG_RE = re.compile(r"(?<![\w])--?[A-Za-z][\w-]*")
IDENT_RE = re.compile(
    r"\b(?:[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+|[a-z]+(?:[A-Z][A-Za-z0-9]*)+)\b"
)
ENV_RE = re.compile(r"\b[A-Z][A-Z0-9_]{2,}\b")

CONSTRAINT_TERMS = (
    "不得",
    "禁止",
    "必须",
    "仅",
    "只有",
    "除非",
    "否则",
    "至少",
    "最多",
    "不能",
    "不要",
    "避免",
    "前提",
    "限制",
)
NEGATION_TERMS = ("不", "没有", "未", "无", "非", "不能", "不得", "禁止")


def _without_backticks(text: str) -> str:
    return BACKTICK_RE.sub(" ", text)


def extract_critical_tokens(text: str) -> Counter[str]:
    """Extract tokens whose disappearance or mutation changes technical meaning."""
    tokens: Counter[str] = Counter()
    for span in BACKTICK_RE.findall(text):
        tokens[f"`{span.strip()}`"] += 1

    plain = _without_backticks(text)
    for pattern in (NUMBER_RE, PATH_RE, FLAG_RE, IDENT_RE, ENV_RE):
        for token in pattern.findall(plain):
            tokens[token] += 1
    return tokens


def extract_terms(text: str, terms: Iterable[str]) -> Counter[str]:
    return Counter({term: text.count(term) for term in terms if term in text})


def compare_preservation(before: str, after: str, strict: bool = False) -> dict[str, object]:
    before_tokens = extract_critical_tokens(before)
    after_tokens = extract_critical_tokens(after)
    missing = sorted((before_tokens - after_tokens).elements())
    added = sorted((after_tokens - before_tokens).elements())
    missing_constraints = sorted(
        (extract_terms(before, CONSTRAINT_TERMS) - extract_terms(after, CONSTRAINT_TERMS)).elements()
    )
    missing_negations = sorted(
        (extract_terms(before, NEGATION_TERMS) - extract_terms(after, NEGATION_TERMS)).elements()
    )
    ok = not missing and not (strict and (added or missing_constraints or missing_negations))
    return {
        "ok": ok,
        "missing_critical": missing,
        "added_critical": added,
        "missing_constraints": missing_constraints,
        "missing_negations": missing_negations,
        "critical_token_count": sum(before_tokens.values()),
    }


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", required=True, type=Path, help="Original technical text")
    parser.add_argument("--after", required=True, type=Path, help="Rewritten technical text")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable output")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Also fail on added protected tokens and missing constraint/negation terms",
    )
    args = parser.parse_args(argv)

    try:
        result = compare_preservation(_read(args.before), _read(args.after), strict=args.strict)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if result["ok"]:
            print(f"OK: preserved {result['critical_token_count']} protected tokens.")
        else:
            print("FAIL: technical facts or constraints may have changed.")
        for key, label in (
            ("missing_critical", "Missing critical tokens"),
            ("added_critical", "Added critical tokens"),
            ("missing_constraints", "Missing constraint terms"),
            ("missing_negations", "Missing negation terms"),
        ):
            values = result[key]
            if values:
                print(f"{label}: {', '.join(values)}")

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
