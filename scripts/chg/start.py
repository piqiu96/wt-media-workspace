"""Preflight a CHG and optionally provision isolated execution worktrees."""

from __future__ import annotations

from pathlib import Path

from scripts.chg import ROOT, print_handoff, verify_merged_dependencies
from scripts.chg.verify import scenarios_for
from scripts.lib.change_metadata import ChangeMetadata, read_change
from scripts.lib.worktrees import (
    WORKSPACE, WTError, main_workspace, manifest, provision, repositories, task_dir, writer,
)
from scripts.prepare_ai_workspace import prepare_workspace


def cmd_start(
    change: ChangeMetadata,
    plan: bool = False,
    root: Path = ROOT,
    worktree: bool = False,
) -> None:
    main = main_workspace(root)
    for other_path in sorted((main / "delivery" / "active").glob("CHG-*/change.md")):
        other = read_change(other_path)
        overlap = sorted(set(change.affected_repos) & set(other.affected_repos))
        if other.change_id != change.change_id and overlap:
            print(f"WARN {other.change_id} also affects {', '.join(overlap)}; coordinate shared ownership")
    if change.legacy:
        verify_merged_dependencies(change, main, refresh=not plan)
        print(f"WARN {change.change_id}: legacy workflow; no branch switch")
        if not plan:
            prepare_workspace(workspace_repo=root, change_id=change.change_id)
        print_handoff(change, root)
        return

    use_worktree = worktree or manifest(root, change.change_id) is not None
    if not use_worktree:
        verify_merged_dependencies(change, main, refresh=not plan)
        if plan:
            print(f"Workspace: {root}")
            print(
                f"Recommended verification: wt chg verify {change.change_id} --existing-checkout --plan "
                f"(scenarios: {', '.join(scenarios_for(change))})"
            )
            return
        prepare_workspace(workspace_repo=root, change_id=change.change_id)
        print_handoff(change, root)
        return

    if root.resolve() not in {main, task_dir(root, change.change_id) / WORKSPACE}:
        raise WTError("start must run from main Workspace or the matching task Workspace")
    if plan:
        bases = verify_merged_dependencies(change, main)
        workspace = provision(root, change, plan=True, dependency_bases=bases)
        print(f"Workspace: {workspace}")
        print(
            f"Recommended verification: wt chg verify {change.change_id} --plan "
            f"(scenarios: {', '.join(scenarios_for(change))})"
        )
        return
    with writer(root, change.change_id) as fd:
        fresh = manifest(root, change.change_id) is None
        bases = verify_merged_dependencies(change, main, refresh=fresh, pass_fds=(fd,))
        workspace = provision(root, change, plan=False, pass_fds=(fd,), dependency_bases=bases)
        prepare_workspace(workspace_repo=workspace, change_id=change.change_id)
        local_change = read_change(workspace / "delivery" / "active" / change.change_id / "change.md")
        print_handoff(local_change, workspace, repositories(workspace, change.change_id))
