#!/usr/bin/env python3
"""Sync WT Media skill source files into generated tool directories.

The distribution targets and skill selections are declared in
`config/repository-map.yaml`; this script holds no copy of that list. Unknown
hand-written files in generated directories stop sync instead of being
overwritten; pass `--prune` to remove stale generated skill directories.
"""

from __future__ import annotations

import argparse
import importlib.util
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "repository-map.yaml"
SKILLS_ROOT = ROOT / "skills"
GENERATED_MARKER = "<!-- GENERATED FILE - DO NOT EDIT DIRECTLY -->"


def load_shared_library(name: str):
    """Load a shared library under scripts/lib by file path."""
    path = Path(__file__).resolve().parent / "lib" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


workspace_config = load_shared_library("workspace_config")


def execution_root(workspace: Path) -> Path:
    """Resolve the shared cross-repo root from a normal checkout or worktree."""
    for candidate in (workspace.parent, *workspace.parents):
        if (candidate / "wt-media-workspace").is_dir() and (
            candidate / "wt-media-cloud"
        ).is_dir():
            return candidate
    return workspace.parent


WORKSPACE_ROOT = execution_root(ROOT)


@dataclass(frozen=True)
class Target:
    name: str
    path: Path
    skills: tuple[str, ...]
    kind: str = "repository"


def resolve_target_path(declared: str, workspace_root: Path) -> Path:
    """Resolve a declared target path relative to the execution root."""
    declared_path = Path(declared)
    if declared_path.is_absolute():
        raise workspace_config.ConfigError(
            f"target path must be relative to the execution root: {declared}"
        )
    parts = [part for part in declared_path.parts if part != ".."]
    if not parts:
        return workspace_root
    return workspace_root.joinpath(*parts)


def available_skills(skills_root: Path | None = None) -> list[str]:
    root = SKILLS_ROOT if skills_root is None else skills_root
    if not root.is_dir():
        return []
    return sorted(
        entry.name
        for entry in root.iterdir()
        if entry.is_dir() and (entry / "SKILL.md").is_file()
    )


def load_targets(
    config_path: Path, workspace_root: Path
) -> tuple[dict[str, Target], tuple[str, ...]]:
    """Build the distribution targets and tools from `repository-map.yaml`."""
    document = workspace_config.read_document(config_path)
    targets: dict[str, Target] = {}
    for section, kind in (("repositories", "repository"), ("distributions", "distribution")):
        entries = document.get(section)
        if entries is None:
            if section == "repositories":
                raise workspace_config.ConfigError(f"{config_path}: missing section: repositories")
            continue
        if not isinstance(entries, dict):
            raise workspace_config.ConfigError(f"{config_path}: section '{section}' must be a mapping")
        for name, settings in entries.items():
            if not isinstance(settings, dict):
                raise workspace_config.ConfigError(
                    f"{config_path}: entry '{name}' in section '{section}' must be a mapping"
                )
            if name in targets:
                raise workspace_config.ConfigError(f"{config_path}: duplicate target name: {name}")
            declared = settings.get("path")
            skills = settings.get("skills")
            if not isinstance(declared, str):
                raise workspace_config.ConfigError(f"{config_path}: target '{name}' has no path")
            if skills is None or not isinstance(skills, list) or not skills:
                raise workspace_config.ConfigError(
                    f"{config_path}: target '{name}' declares no skills"
                )
            targets[name] = Target(
                name=name,
                path=resolve_target_path(declared, workspace_root),
                skills=tuple(str(item) for item in skills),
                kind=kind,
            )
    if not targets:
        raise workspace_config.ConfigError(f"{config_path}: no targets declared")
    return targets, tuple(workspace_config.read_sequence(config_path, "tools"))


TARGETS, TOOLS = load_targets(CONFIG_PATH, WORKSPACE_ROOT)


def expand_skill_names(selected: tuple[str, ...], skills_root: Path | None = None) -> list[str]:
    all_names = available_skills(skills_root)
    expanded: list[str] = []
    for item in selected:
        if item == "*":
            for name in all_names:
                if name not in expanded:
                    expanded.append(name)
        elif item not in expanded:
            expanded.append(item)
    return expanded


def skill_sources(selected: tuple[str, ...], skills_root: Path | None = None) -> dict[str, Path]:
    """Return every file in each selected skill directory, keyed by skill-relative path."""
    root = SKILLS_ROOT if skills_root is None else skills_root
    sources: dict[str, Path] = {}
    for name in expand_skill_names(selected, root):
        skill_dir = root / name
        if not skill_dir.is_dir() or not (skill_dir / "SKILL.md").is_file():
            continue
        for source in sorted(path for path in skill_dir.rglob("*") if path.is_file()):
            relative = source.relative_to(skill_dir).as_posix()
            sources[f"{skill_dir.name}/{relative}"] = source
    return sources


def target_tool_dir(target: Target, tool: str) -> Path:
    return target.path / f".{tool}" / "skills"


def generated_text(source: Path) -> str:
    text = source.read_text(encoding="utf-8")
    try:
        source_label = source.relative_to(ROOT)
    except ValueError:
        source_label = source
    lines = text.splitlines()
    if lines and lines[0] == "---":
        try:
            end = lines[1:].index("---") + 1
        except ValueError:
            end = -1
        if end > 0:
            header = [
                GENERATED_MARKER,
                f"<!-- Source: {source_label} -->",
                "",
            ]
            lines = lines[: end + 1] + header + lines[end + 1 :]
            return "\n".join(lines) + "\n"
    return f"{GENERATED_MARKER}\n<!-- Source: {source_label} -->\n\n{text}"


def expected_skill_dirs(sources: dict[str, Path]) -> set[str]:
    return {relative.split("/", 1)[0] for relative in sources}


def unknown_entries(target_dir: Path, expected: set[str]) -> list[Path]:
    if not target_dir.exists():
        return []
    return [
        entry
        for entry in sorted(target_dir.iterdir())
        if entry.name != ".gitkeep" and entry.name not in expected
    ]


def unknown_skill_files(target_dir: Path, expected: set[str]) -> list[Path]:
    if not target_dir.exists():
        return []
    return [
        path
        for path in sorted(target_dir.rglob("*"))
        if path.is_file()
        and path.name != ".gitkeep"
        and path.relative_to(target_dir).as_posix() not in expected
    ]


def is_generated_skill_dir(entry: Path) -> bool:
    skill_md = entry / "SKILL.md"
    return entry.is_dir() and skill_md.is_file() and GENERATED_MARKER in skill_md.read_text(
        encoding="utf-8"
    )


def check_target(target: Target, tool: str) -> list[str]:
    errors: list[str] = []
    sources = skill_sources(target.skills)
    target_dir = target_tool_dir(target, tool)
    for entry in unknown_entries(target_dir, expected_skill_dirs(sources)):
        errors.append(f"{target.name}/{tool}: unknown generated entry {entry}")
    for path in unknown_skill_files(target_dir, set(sources)):
        errors.append(f"{target.name}/{tool}: unknown generated file {path}")
    for relative, source in sources.items():
        dest = target_dir / relative
        if not dest.exists():
            errors.append(f"{target.name}/{tool}: missing {dest}")
            continue
        expected = (
            generated_text(source).encode("utf-8")
            if source.name == "SKILL.md"
            else source.read_bytes()
        )
        if dest.read_bytes() != expected:
            errors.append(f"{target.name}/{tool}: out of date {dest}")
    return errors


def sync_target(target: Target, tool: str, prune: bool = False) -> None:
    sources = skill_sources(target.skills)
    target_dir = target_tool_dir(target, tool)
    expected_dirs = expected_skill_dirs(sources)
    if prune and target_dir.is_dir():
        for entry in unknown_entries(target_dir, expected_dirs):
            if is_generated_skill_dir(entry):
                shutil.rmtree(entry)

    unknown = unknown_entries(target_dir, expected_dirs)
    unknown_files = unknown_skill_files(target_dir, set(sources))
    if unknown or unknown_files:
        details = ", ".join(str(path) for path in [*unknown, *unknown_files])
        raise RuntimeError(f"{target.name}/{tool}: unknown generated entries: {details}")

    for relative, source in sources.items():
        dest = target_dir / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        if source.name == "SKILL.md":
            dest.write_text(generated_text(source), encoding="utf-8")
        else:
            shutil.copy2(source, dest)


def selected_targets(name: str | None) -> list[Target]:
    if name:
        if name not in TARGETS:
            raise SystemExit(f"unknown target: {name}")
        return [TARGETS[name]]
    return list(TARGETS.values())


def unresolved_targets(targets: list[Target]) -> list[str]:
    return [
        f"{target.name}: target directory does not exist: {target.path}"
        for target in targets
        if not target.path.is_dir()
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["check", "diff", "sync"])
    parser.add_argument("--repo", choices=sorted(TARGETS), default=None)
    parser.add_argument("--tool", choices=TOOLS, default=None)
    parser.add_argument(
        "--prune",
        action="store_true",
        help="remove stale previously-generated skill directories before syncing",
    )
    args = parser.parse_args()

    tools = (args.tool,) if args.tool else TOOLS
    targets = selected_targets(args.repo)

    missing = unresolved_targets(targets)
    if missing:
        for line in missing:
            print(line, file=sys.stderr)
        return 1

    if args.command in {"check", "diff"}:
        errors: list[str] = []
        for target in targets:
            for tool in tools:
                errors.extend(check_target(target, tool))
        if errors:
            for error in errors:
                print(error, file=sys.stderr)
            return 1
        print("skill outputs are up to date")
        return 0

    for target in targets:
        for tool in tools:
            sync_target(target, tool, prune=args.prune)
            print(f"synced {target.name}/{tool}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
