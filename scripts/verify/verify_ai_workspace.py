#!/usr/bin/env python3
"""Verify AI entry documents and workspace execution invariants."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.lib.worktrees import main_workspace

EXECUTION_ROOT = ROOT.parent
ENTRY_FILES = ("AGENTS.md", "CLAUDE.md", "AGENT-INDEX.md")
RUNNING_REPO_ENTRY_FILES = ("AGENT-INDEX.md", "AGENTS.md", "CLAUDE.md", "DIRECTORY_MAP.md")
ENTRY_PAGES = ("AGENTS.md", "CLAUDE.md")
WORKSPACE_REPOSITORY = "workspace"
CONTEXT_RELATIVE = Path(".ai") / "CURRENT_CONTEXT.md"
CONTEXT_CHAR_BUDGET = 8000
CHARS_PER_TOKEN = 2.5
REPOSITORY_MAP_RELATIVE = Path("config") / "repository-map.yaml"
HARDCODED_SIBLING_RE = re.compile(r"\.\./wt-media-(?:cloud|agent|desktop|workspace)\b")
GOVERNANCE_SCRIPT = "verify_delivery_governance.py"


def load_governance_module():
    path = Path(__file__).resolve().parent / GOVERNANCE_SCRIPT
    spec = importlib.util.spec_from_file_location("verify_delivery_governance", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load {GOVERNANCE_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_workspace_config():
    path = ROOT / "scripts" / "lib" / "workspace_config.py"
    spec = importlib.util.spec_from_file_location("workspace_config", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load workspace_config.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def check_entry_files() -> list[str]:
    errors: list[str] = []
    for name in ENTRY_FILES:
        if not (ROOT / name).is_file():
            errors.append(f"missing agent entry file: wt-media-workspace/{name}")
    return errors


def check_single_snapshot() -> list[str]:
    duplicate = EXECUTION_ROOT / CONTEXT_RELATIVE
    if duplicate.exists():
        return [
            "duplicate execution snapshot outside the workspace repository: "
            f"{duplicate} (the only snapshot is wt-media-workspace/{CONTEXT_RELATIVE.as_posix()})"
        ]
    return []


def check_context_budget() -> tuple[list[str], str]:
    context = ROOT / CONTEXT_RELATIVE
    if not context.is_file():
        return [], "execution snapshot not readable"
    text = context.read_text(encoding="utf-8")
    estimated_tokens = round(len(text) / CHARS_PER_TOKEN)
    summary = (
        f"execution snapshot: {len(text)} characters "
        f"(~{estimated_tokens} tokens, budget {CONTEXT_CHAR_BUDGET} characters)"
    )
    if len(text) > CONTEXT_CHAR_BUDGET:
        return [f"execution snapshot exceeds budget: {len(text)} characters"], summary
    return [], summary


def check_delivery_pointers() -> list[str]:
    governance = load_governance_module()
    context_change = governance.parse_context_change(ROOT / CONTEXT_RELATIVE)
    ledger_changes = governance.parse_ledger_changes(ROOT / "delivery" / "LEDGER.md")
    active_ids = sorted(
        path.parent.name for path in (ROOT / "delivery" / "active").glob("CHG-*/change.md")
    )

    errors: list[str] = []
    if len(ledger_changes) != len(set(ledger_changes)):
        errors.append("LEDGER table contains duplicate CHG rows")
    if set(ledger_changes) != set(active_ids):
        errors.append(
            "LEDGER and delivery/active disagree: "
            f"ledger={sorted(set(ledger_changes))}, active={active_ids}"
        )
    if context_change and context_change not in active_ids:
        errors.append(f"execution snapshot references missing CHG: {context_change}")
    return errors


def check_config_agreement() -> tuple[list[str], list[str], dict[str, str]]:
    """Validate `config/repository-map.yaml` and flat `skills/` coverage."""
    errors: list[str] = []
    warnings: list[str] = []
    config = load_workspace_config()
    repository_map = ROOT / REPOSITORY_MAP_RELATIVE
    try:
        document = config.read_document(repository_map)
        repositories = config.read_section(repository_map, "repositories")
        tools = config.read_sequence(repository_map, "tools")
    except config.ConfigError as error:
        return [str(error)], warnings, {}

    if not tools:
        errors.append("config/repository-map.yaml declares no tools")

    distributions = document.get("distributions") or {}
    if not isinstance(distributions, dict):
        errors.append("config/repository-map.yaml section 'distributions' must be a mapping")
        distributions = {}

    repository_paths: dict[str, str] = {}
    all_targets: dict[str, dict[str, object]] = {}
    primary = main_workspace(ROOT)
    for name, settings in sorted(repositories.items()):
        path = settings.get("path")
        if not isinstance(path, str):
            errors.append(
                f"repository '{name}' declares no path in {REPOSITORY_MAP_RELATIVE.as_posix()}"
            )
            continue
        repository_paths[name] = path
        all_targets[name] = settings
        if not (primary / path).is_dir():
            warnings.append(f"repository '{name}' path does not resolve here: {path}")

    if not repository_paths:
        errors.append("config/repository-map.yaml declares no repositories")

    for name, settings in sorted(distributions.items()):
        if not isinstance(settings, dict) or not isinstance(settings.get("path"), str):
            errors.append(
                f"distribution '{name}' declares no valid path in {REPOSITORY_MAP_RELATIVE.as_posix()}"
            )
            continue
        if name in all_targets:
            errors.append(f"duplicate target name in repository-map.yaml: {name}")
            continue
        all_targets[name] = settings

    errors.extend(check_skill_coverage(all_targets))
    return errors, warnings, repository_paths


def check_skill_coverage(targets: dict[str, dict[str, object]]) -> list[str]:
    """Every `skills/<name>/SKILL.md` must be claimed, and every named skill must exist."""
    errors: list[str] = []
    skills_root = ROOT / "skills"
    available = (
        {
            entry.name
            for entry in skills_root.iterdir()
            if entry.is_dir() and (entry / "SKILL.md").is_file()
        }
        if skills_root.is_dir()
        else set()
    )
    claimed: set[str] = set()
    wildcard = False
    for name, settings in sorted(targets.items()):
        skills = settings.get("skills")
        if skills is None:
            errors.append(f"target '{name}' declares no skills")
            continue
        if not isinstance(skills, list) or not skills:
            errors.append(f"target '{name}' has a malformed skills list")
            continue
        for item in skills:
            skill_name = str(item)
            if skill_name == "*":
                wildcard = True
            else:
                claimed.add(skill_name)
    for missing in sorted(claimed - available):
        errors.append(f"distribution targets claim a missing skill: skills/{missing}")
    if not wildcard:
        for unclaimed in sorted(available - claimed):
            errors.append(f"skill 'skills/{unclaimed}' is not claimed by any distribution target")
    return errors


def running_repositories(repository_paths: dict[str, str]) -> dict[str, str]:
    return {
        name: path
        for name, path in repository_paths.items()
        if name != WORKSPACE_REPOSITORY
    }


def check_repo_entry_files(
    repository_paths: dict[str, str],
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    primary = main_workspace(ROOT)
    for name, path in sorted(running_repositories(repository_paths).items()):
        repo = primary / path
        if not repo.is_dir():
            warnings.append(f"{name}: repository not present at {path}, entry files not checked")
            continue
        for filename in RUNNING_REPO_ENTRY_FILES:
            target = repo / filename
            if not target.is_file():
                errors.append(f"{name}: missing agent entry file: {filename}")
            elif target.stat().st_size == 0:
                errors.append(f"{name}: empty agent entry file: {filename}")
    return errors, warnings


def check_entry_navigation(repository_paths: dict[str, str]) -> list[str]:
    errors: list[str] = []
    primary = main_workspace(ROOT)
    locations = {"workspace": ROOT}
    locations.update(
        (name, primary / path)
        for name, path in running_repositories(repository_paths).items()
    )
    for name, repo in sorted(locations.items()):
        if not repo.is_dir():
            continue
        references = (
            ("AGENT-INDEX.md",)
            if name == "workspace"
            else ("AGENT-INDEX.md", "DIRECTORY_MAP.md")
        )
        for filename in ENTRY_PAGES:
            source = repo / filename
            if not source.is_file() or source.stat().st_size == 0:
                continue
            if source.is_symlink():
                errors.append(f"{name}: {filename} must be an independent entry file")
            content = source.read_text(encoding="utf-8")
            for reference in references:
                if reference not in content:
                    errors.append(f"{name}: {filename} does not reference {reference}")
            if HARDCODED_SIBLING_RE.search(content):
                errors.append(
                    f"{name}: {filename} hardcodes a sibling repository path; "
                    "use the workspace repository map"
                )
    return errors


def validate_ai_workspace() -> tuple[list[str], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    notes: list[str] = []

    errors.extend(check_entry_files())
    errors.extend(check_single_snapshot())
    budget_errors, budget_note = check_context_budget()
    errors.extend(budget_errors)
    notes.append(budget_note)
    errors.extend(check_delivery_pointers())

    config_errors, config_warnings, repository_paths = check_config_agreement()
    errors.extend(config_errors)
    warnings.extend(config_warnings)
    entry_errors, entry_warnings = check_repo_entry_files(repository_paths)
    errors.extend(entry_errors)
    warnings.extend(entry_warnings)
    errors.extend(check_entry_navigation(repository_paths))
    return errors, warnings, notes


def main() -> int:
    errors, warnings, notes = validate_ai_workspace()
    for note in notes:
        print(note)
    for warning in warnings:
        print(f"WARN {warning}")
    for error in errors:
        print(f"ERROR {error}", file=sys.stderr)
    if errors:
        return 1
    print(f"AI workspace verification ok. {len(warnings)} warning(s) need review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
