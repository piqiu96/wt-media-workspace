#!/usr/bin/env python3
"""Verify WT Media skill source files.

This script intentionally uses only the Python standard library.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[2]
SKILL_NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")
PACKAGE_REF = re.compile(
    r'\]\(\s*(?:<([^>]+)>|([^\s)]+))(?:\s+"[^"]*")?\s*\)'
    r'|`([^`\n]+)`'
    r'|(?<![\w./-])((?:\./)?(?:references|templates)/[^\s`，。；、,;)]+)'
)
EXAMPLE_PREFIX = re.compile(r"(?:\bexamples?|\bfor example|\be\.g\.|示例|例如)\s*[:,：，]?\s*$", re.I)


def parse_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("missing frontmatter start")
    try:
        end = lines[1:].index("---") + 1
    except ValueError as exc:
        raise ValueError("missing frontmatter end") from exc

    data: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError(f"invalid frontmatter line: {line}")
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip().strip('"')
    return data


def package_file_errors(path: Path, rel: Path) -> list[str]:
    errors = []
    fence = ""
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            if not fence:
                fence = marker[1]
            elif marker[1].startswith(fence):
                fence = ""
            continue
        if fence:
            continue
        for match in PACKAGE_REF.finditer(line):
            if (match[3] or match[4]) and EXAMPLE_PREFIX.search(line[:match.start()]):
                continue
            target = next(value for value in match.groups() if value is not None)
            if match[4]:
                target = target.rstrip(".")
            target = unquote(target.partition("#")[0]).removeprefix("./")
            if not target.startswith(("references/", "templates/")):
                continue
            if any(char in target for char in "<>*?[]{}") or target.endswith("/"):
                continue
            file = path.parent / target
            if not file.resolve().is_relative_to(path.parent.resolve()) or not file.is_file():
                errors.append(f"{rel}:{lineno}: {target} missing from skill package")
    return errors


def main(root: Path = ROOT) -> int:
    errors: list[str] = []
    skill_files = sorted((root / "skills").glob("*/*/SKILL.md"))
    if not skill_files:
        errors.append("no skill source files found")

    names: set[str] = set()
    for path in skill_files:
        rel = path.relative_to(root)
        errors.extend(package_file_errors(path, rel))
        try:
            meta = parse_frontmatter(path)
        except ValueError as exc:
            errors.append(f"{rel}: {exc}")
            continue

        name = meta.get("name", "")
        description = meta.get("description", "")
        if not name:
            errors.append(f"{rel}: missing name")
        elif not SKILL_NAME_RE.match(name):
            errors.append(f"{rel}: invalid name {name!r}")
        elif name in names:
            errors.append(f"{rel}: duplicate name {name!r}")
        else:
            names.add(name)

        if not description:
            errors.append(f"{rel}: missing description")

        expected_dir = path.parent.name
        if name and name != expected_dir:
            errors.append(f"{rel}: name must match directory {expected_dir!r}")

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(f"verified {len(skill_files)} skill source files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
