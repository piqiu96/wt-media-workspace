"""`wt chg resume`: regenerate local context and report the handoff."""

from __future__ import annotations

from pathlib import Path

from scripts.chg import ROOT, active_change, main_drift, print_handoff
from scripts.lib.execution import delegated_writer
from scripts.lib.change_metadata import ChangeMetadata
from scripts.lib.worktrees import WORKSPACE, main_repositories, manifest, repositories, writer
from scripts.prepare_ai_workspace import prepare_workspace


def cmd_resume(change: ChangeMetadata, root: Path = ROOT) -> None:
    paths = repositories(root, change.change_id)
    workspace = paths[WORKSPACE]
    if manifest(root, change.change_id) is not None and not delegated_writer(root, change.change_id):
        with writer(root, change.change_id):
            prepare_workspace(workspace_repo=workspace, change_id=change.change_id)
    else:
        prepare_workspace(workspace_repo=workspace, change_id=change.change_id)
    paths = main_repositories(root)
    for name in change.affected_repos:
        repo = paths.get(name)
        if repo is None or not repo.is_dir():
            print(f"WARN {name}: repository unavailable; cannot compare local main")
            continue
        for warning in main_drift(repo):
            print(f"WARN {warning}")
    print_handoff(active_change(change.change_id, workspace), workspace)
