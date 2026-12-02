"""Shared CHG navigation and preconditions used by `wt chg` and `wt status`."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.lib.change_metadata import CHANGE_ID_RE, ChangeMetadata, read_change
from scripts.lib.worktrees import (
    UPSTREAM, WORKSPACE, WTError, authorized_names, fetch_main, git, git_result, main_repositories, main_workspace,
    managed_paths, manifest, manifest_paths, present, repositories, require_task_scope, tree_head,
    worktree_list,
)


def change_path(change_id: str, root: Path = ROOT) -> Path:
    if not CHANGE_ID_RE.fullmatch(change_id):
        raise WTError(f"invalid CHG id: {change_id}; use CHG-YYYYMMDD-NNN from delivery/LEDGER.md")
    return root / "delivery" / "active" / change_id / "change.md"


def active_change(change_id: str, root: Path = ROOT) -> ChangeMetadata:
    data = manifest(root, change_id)
    if data and data["phase"] == "ready":
        root = managed_paths(root, change_id)[WORKSPACE]
    path = change_path(change_id, root)
    if not path.is_file():
        raise WTError(f"active CHG not found: {change_id}")
    try:
        metadata = read_change(path)
    except ValueError as exc:
        raise WTError(f"{change_id}: {exc}") from exc
    if metadata.status not in {"IMPLEMENTING", "VERIFYING"}:
        raise WTError(f"{change_id} is not executable: {metadata.status}")
    return metadata


def selected_change(root: Path = ROOT) -> str | None:
    context = root / ".ai" / "CURRENT_CONTEXT.md"
    if not context.is_file():
        return None
    match = re.search(r"^- Current CHG: `(CHG-\d{8}-\d{3})`", context.read_text(encoding="utf-8"), re.MULTILINE)
    return match.group(1) if match else None


def registered_change(root: Path, change_id: str, *, archived: bool = False) -> ChangeMetadata:
    require_task_scope(root, change_id)
    main = main_workspace(root)
    path = change_path(change_id, main)
    if archived and not path.is_file():
        path = main / "delivery" / "completed" / change_id / "change.md"
    if not path.is_file():
        raise WTError(f"CHG not found: {change_id}; check delivery/LEDGER.md and the CHG ID")
    change = read_change(path)
    if change.change_id != change_id:
        raise WTError(f"{path}: CHG identity mismatch; check the registered record")
    if not archived and change.status not in {"IMPLEMENTING", "VERIFYING"}:
        raise WTError(f"{change_id} is {change.status}; check the active delivery record")
    return change


def chg_status(root: Path, change: ChangeMetadata, repo: str | None) -> None:
    names = authorized_names(change)
    if repo is not None and repo not in names:
        raise WTError(f"{repo} is outside {change.change_id}; choose from {', '.join(sorted(names))}")
    data = manifest(root, change.change_id)
    print(f"{change.change_id} {change.status}")
    if data and set(data["repositories"]) != names:
        raise WTError("registered repository scope differs from the CHG; review its receipt")
    errors = []
    for name in sorted({repo} if repo else names):
        if not data:
            print(f"{name}: no managed worktree")
            continue
        try:
            path = manifest_paths(root, change.change_id, data, name)[name]
            row = data["repositories"][name]
            if row.get("cleanup") == "removed" or data["phase"] == "removed":
                if present(path) or path in worktree_list(Path(row["source"])):
                    raise WTError(f"{path}: reappeared after removal; inspect its Git registration")
                print(f"{name}: removed")
            elif data["phase"] == "preparing" or row.get("cleanup") == "removing":
                print(f"{name}: {row.get('cleanup', data['phase'])} {path}")
            elif not present(path):
                raise WTError(f"{name}: missing managed worktree at {path}; inspect git worktree list")
            else:
                head = tree_head(path, row, change.change_id)
                dirty = git(path, "status", "--porcelain")
                print(f"{name}: {git(path, 'branch', '--show-current')}@{head} "
                      f"{'dirty' if dirty else 'clean'} {path}")
        except WTError as exc:
            errors.append(str(exc))
    if errors:
        raise WTError("\n".join(errors))


def repo_state(repo: Path) -> tuple[str, str, str]:
    if not repo.is_dir() or git(repo, "rev-parse", "--show-toplevel", required=False) != str(repo.resolve()):
        return "missing", "", ""
    branch = git(repo, "branch", "--show-current", required=False) or "detached"
    status = git(repo, "status", "--short", required=False)
    diff = git(repo, "diff", "--stat", required=False)
    return branch, status, diff


def references(change: ChangeMetadata, root: Path = ROOT) -> list[str]:
    result = [str(change.path.resolve().relative_to(root.resolve()))]
    if change.parent != "none":
        result.append(change.parent)
    body = change.path.read_text(encoding="utf-8")
    for label in ("Product", "Engineering", "Decision"):
        result.extend(re.findall(rf"^- {label}: `([^`]+)`", body, re.MULTILINE))
    if "## References" in body:
        section = body.split("## References", 1)[1].split("\n## ", 1)[0]
        result.extend(value for value in re.findall(r"`([^`]+)`", section) if value.startswith(("docs/", "delivery/", "AGENT-")))
    return list(dict.fromkeys(result))


def verify_merged_dependencies(change: ChangeMetadata, root: Path = ROOT, *,
                               refresh: bool = True, pass_fds: tuple[int, ...] = ()) -> dict[str, str]:
    paths = main_repositories(root)
    bases = {}
    for dep_id in change.depends_on:
        if change_path(dep_id, root).exists():
            raise WTError(f"{dep_id} is still active; merge it before starting {change.change_id}")
        archive = root / "delivery" / "completed" / dep_id / "change.md"
        if not archive.is_file():
            raise WTError(f"{dep_id} is not archived under delivery/completed")
        try:
            dependency = read_change(archive)
        except ValueError as exc:
            raise WTError(f"cannot read archived {dep_id}: {exc}") from exc
        # An archived record can name only the repositories it actually changed;
        # the dependent CHG supplies the remaining affected repositories from
        # verifiable history (AGENT-INDEX §5). Supplements never replace the
        # archive's own commits.
        commits = dict(change.dependency_merge_commits.get(dep_id, {}))
        commits.update(dependency.merge_commits)
        affected = dependency.affected_repos or tuple(commits)
        if not affected:
            raise WTError(
                f"{dep_id} has no affected-repository evidence; review its archive and add "
                f"dependency_merge_commits to {change.change_id} before start"
            )
        for repo_name in affected:
            sha = commits.get(repo_name)
            if not sha:
                raise WTError(
                    f"{dep_id}: missing merged commit for {repo_name}; review archived evidence "
                    f"and add dependency_merge_commits to {change.change_id} before start"
                )
            repo = paths.get(repo_name)
            if repo is None or not repo.is_dir() or repo_state(repo)[0] == "missing":
                raise WTError(f"{dep_id}: repository {repo_name} unavailable")
            if repo_name not in bases:
                if refresh:
                    fetch_main(repo, pass_fds=pass_fds)
                bases[repo_name] = git(repo, "rev-parse", "--verify", f"{UPSTREAM}^{{commit}}")
            if git_result(repo, "cat-file", "-e", f"{sha}^{{commit}}").returncode:
                raise WTError(f"{dep_id}: commit {sha} absent in {repo_name}")
            ancestor = git_result(repo, "merge-base", "--is-ancestor", sha, bases[repo_name])
            if ancestor.returncode:
                raise WTError(f"{dep_id}: commit {sha} is not merged into {repo_name} origin/main")
    return bases


def _main_counts(repo: Path) -> tuple[int, int] | None:
    if not git(repo, "rev-parse", "--verify", "main", required=False):
        raise WTError(f"{repo.name}: local main missing")
    upstream = git(repo, "rev-parse", "--verify", "origin/main", required=False)
    if not upstream:
        return None
    counts = git(repo, "rev-list", "--left-right", "--count", "main...origin/main").split()
    ahead, behind = map(int, counts)
    return ahead, behind


def main_drift(repo: Path) -> list[str]:
    """Report a non-blocking main drift for `wt chg resume`."""
    try:
        counts = _main_counts(repo)
    except WTError as exc:
        return [str(exc)]
    if counts is None:
        return []
    _, behind = counts
    return [f"{repo.name}: local main is behind origin/main by {behind} commit(s)"] if behind else []


def print_handoff(change: ChangeMetadata, root: Path = ROOT, paths: dict[str, Path] | None = None) -> None:
    from scripts.chg.verify import scenarios_for

    paths = repositories(root, change.change_id) if paths is None else paths
    print(f"CHG {change.change_id} | {change.title} | risk {change.risk}")
    print("References:")
    for reference in references(change, root):
        print(f"  {reference}")
    print("Repositories:")
    for name in dict.fromkeys((WORKSPACE, *change.affected_repos)):
        repo = paths.get(name)
        branch, status, diff = repo_state(repo) if repo else ("missing", "", "")
        print(f"  {name}: cwd={repo or 'unavailable'}; branch={branch}; status={status or 'clean'}")
        if diff:
            print(f"    diff --stat:\n{diff}")
    checkpoint = change.path.parent / "checkpoint.md"
    if checkpoint.is_file():
        print(f"Checkpoint: {checkpoint.relative_to(root)}")
        text = checkpoint.read_text(encoding="utf-8")
        for heading in ("Current", "Next", "Blockers", "Blocked"):
            match = re.search(rf"^## {heading}\s*$\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
            if match:
                print(f"  {heading}: {match.group(1).strip()[:1200]}")
    work_state = root / ".ai" / "WORK_STATE.md"
    if work_state.is_file():
        print(f"Optional local WORK_STATE:\n{work_state.read_text(encoding='utf-8')}")
    scenarios = scenarios_for(change)
    existing = " --existing-checkout" if manifest(root, change.change_id) is None else ""
    print(f"Recommended verification: wt chg verify {change.change_id} --plan{existing} "
          f"(scenarios: {', '.join(scenarios)})")
