#!/usr/bin/env python3
"""Small CHG and scenario entry point over existing WT Media scripts."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from contextlib import nullcontext
from contextvars import ContextVar
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.dont_write_bytecode = True
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.chg import active_change, chg_status, registered_change, repo_state, selected_change
from scripts.chg.pr import cmd_pr
from scripts.chg.resume import cmd_resume
from scripts.chg.start import cmd_start
from scripts.chg.verify import risk_note, scenarios_for
from scripts.lib.change_metadata import ChangeMetadata, read_change
from scripts.lib.worktrees import (
    RUNTIME_REPOS, WORKSPACE, WTError, cleanup, inferred_change, main_workspace,
    manifest, repo_name, repositories, require_repo, state_root, writer,
)

command_fds = ContextVar("command_fds", default=())


def cmd_status(root: Path = ROOT, change_id: str | None = None) -> None:
    from scripts.lib.execution import session_status

    active = sorted((root / "delivery" / "active").glob("CHG-*/change.md"))
    paths = repositories(root, change_id) if change_id else None
    workspace = paths[WORKSPACE] if paths else root
    print(f"Selected CHG: {selected_change(workspace) or 'none'}")
    print(f"Active CHGs: {len(active)}")
    for path in active:
        try:
            change = read_change(path)
            print(f"  {change.change_id} {change.status} risk={change.risk} repos={','.join(change.affected_repos)}")
        except ValueError as exc:
            print(f"  {path.parent.name} INVALID: {exc}")
    try:
        paths = paths or repositories(root)
    except WTError as exc:
        print(f"Workspace mapping unavailable: {exc}")
        paths = {}
    for name, repo in paths.items():
        branch, status, _ = repo_state(repo)
        print(f"{name}: cwd={repo}; branch={branch}; status={status or 'clean'}")
    local = change_id or inferred_change(root)
    if local:
        session_status(root, local)
    elif root.resolve() == main_workspace(root):
        state = state_root(root)
        for receipt in sorted((state / "worktrees").glob("CHG-*.json")):
            try:
                session_status(root, receipt.stem)
            except (WTError, OSError, ValueError) as exc:
                print(f"{receipt.stem}: unavailable: {exc}")


# Each adapter delegates to an existing repository entry. No process, test, or
# environment implementation lives here.
FAST = {
    "wt-media-workspace": [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
    "wt-media-cloud": ["go", "test", "./internal/modules/..."],
    "wt-media-agent": ["bash", "scripts/test.sh"],
    "wt-media-desktop": ["bash", "scripts/test.sh"],
}
REPO_TEST = {
    "wt-media-workspace": [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
    "wt-media-cloud": ["bash", "scripts/test.sh"],
    "wt-media-agent": ["bash", "scripts/test.sh"],
    "wt-media-desktop": ["bash", "scripts/test.sh"],
}


def run_command(repo: Path, command: list[str], plan: bool, *, workspace_check: bool = False) -> None:
    if not repo.is_dir():
        raise WTError(f"working directory unavailable: {repo}")
    print(f"{repo}: {' '.join(command)}", flush=True)
    if plan:
        return
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"} if workspace_check else None
    result = subprocess.run(command, cwd=repo, check=False, pass_fds=command_fds.get(), env=env)
    if result.returncode:
        raise WTError(f"{repo.name}: command failed with exit {result.returncode}: {' '.join(command)}")


def control_workspace(paths: dict[str, Path]) -> Path:
    for name in RUNTIME_REPOS:
        require_repo(paths, name)
    return require_repo(paths, WORKSPACE)


def contract_gate(paths: dict[str, Path], plan: bool) -> None:
    command = ["python3", "scripts/verify/verify_m0_config.py"]
    if not set(RUNTIME_REPOS) <= paths.keys():
        command.append("--allow-missing-repos")
    run_command(require_repo(paths, WORKSPACE), command, plan, workspace_check=True)


def cmd_test(scenario: str, repo_name: str | None, plan: bool, root: Path = ROOT,
             change_id: str | None = None) -> None:
    paths = repositories(root, change_id)
    if repo_name is not None:
        require_repo(paths, repo_name)
    if scenario in {"fast", "repo"}:
        repo_name = repo_name or WORKSPACE
        command = (FAST if scenario == "fast" else REPO_TEST)[repo_name]
        repo = require_repo(paths, repo_name)
        run_command(repo, command, plan, workspace_check=repo_name == WORKSPACE)
        if scenario == "repo" and repo_name == WORKSPACE:
            for script in (
                "verify_delivery_governance.py",
                "verify_ai_workspace.py",
                "verify_skills.py",
                "verify_product_master_alignment.py",
            ):
                run_command(repo, ["python3", f"scripts/verify/{script}"], plan, workspace_check=True)
            contract_gate(paths, plan)
            run_command(repo, ["python3", "scripts/docs/check.py"], plan, workspace_check=True)
            run_command(repo, ["bash", "scripts/verify/verify-control.sh"], plan, workspace_check=True)
    elif scenario in {"integration", "e2e"}:
        if repo_name:
            raise WTError(f"{scenario} is a cross-repository scenario; omit --repo")
        run_command(control_workspace(paths), ["bash", "bin/control.sh", "verify"], plan, workspace_check=True)
    elif scenario == "real":
        if repo_name:
            raise WTError("real is a cross-repository scenario; omit --repo")
        print("real: use environment-bring-up, then record real external effects, file hashes and user acceptance in CHG evidence")
    else:
        raise WTError(f"unknown test scenario: {scenario}")


def cmd_dev(scenario: str, repo_name: str | None, plan: bool, root: Path = ROOT,
            change_id: str | None = None) -> None:
    paths = repositories(root, change_id)
    if repo_name:
        require_repo(paths, repo_name)
    if scenario == "example":
        if repo_name and repo_name != "wt-media-cloud":
            raise WTError("dev example uses Cloud Web; choose --repo cloud or omit --repo")
        cloud = require_repo(paths, "wt-media-cloud")
        web = cloud / "web"
        if web.resolve() != web:
            raise WTError(f"example directory redirects outside its expected path: {web}")
        run_command(web, ["env", f"WT_MEDIA_WORKSPACE_ROOT={paths[WORKSPACE]}", "npm", "run", "dev:example"], plan)
    elif scenario == "fast":
        print("fast: no environment startup; use wt test fast")
    elif scenario == "repo":
        if not repo_name or repo_name == "wt-media-workspace" or repo_name not in paths:
            raise WTError("dev repo needs --repo wt-media-cloud|wt-media-agent|wt-media-desktop")
        run_command(paths[repo_name], ["bash", "bin/control.sh", "start"], plan)
    elif scenario in {"integration", "e2e"}:
        if repo_name:
            raise WTError(f"{scenario} is a cross-repository scenario; omit --repo")
        run_command(control_workspace(paths), ["bash", "bin/control.sh", "start"], plan)
    elif scenario == "real":
        print("real: follow environment-bring-up and the CHG's manual acceptance; no external side effect is auto-started")
    else:
        raise WTError(f"unknown dev scenario: {scenario}")


def cmd_verify(change: ChangeMetadata, plan: bool, root: Path = ROOT, existing_checkout: bool = False) -> None:
    if not manifest(root, change.change_id) and not existing_checkout:
        raise WTError(f"{change.change_id}: no managed mapping; run wt chg start or explicitly use "
                      "--existing-checkout for an established workflow")
    scenarios = scenarios_for(change)
    paths = repositories(root, change.change_id)
    for name in change.affected_repos:
        require_repo(paths, name)
    if {"integration", "e2e"}.intersection(scenarios):
        control_workspace(paths)
    print(f"CHG {change.change_id} risk={change.risk}; affected={', '.join(change.affected_repos)}")
    for scenario in scenarios:
        if scenario in {"fast", "repo"}:
            for name in change.affected_repos:
                cmd_test(scenario, name, plan, root, change.change_id)
        else:
            cmd_test(scenario, None, plan, root, change.change_id)
    if change.risk == "H" and "repo" not in scenarios:
        contract_gate(paths, plan)
    note = risk_note(change)
    if note:
        print(note)
    print("Verify CHG-specific regression and Done When against its evidence and acceptance record (plus checkpoint when present) before marking DONE")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="wt")
    commands = parser.add_subparsers(dest="command", required=True)
    status = commands.add_parser("status")
    status.add_argument("--change")
    chg = commands.add_parser("chg")
    chg_commands = chg.add_subparsers(dest="chg_command", required=True)
    for name in ("start", "resume", "verify", "pr", "status"):
        part = chg_commands.add_parser(name)
        part.add_argument("change_id")
        if name in {"pr", "status"}:
            part.add_argument("--repo", required=name == "pr")
        if name in {"start", "verify", "pr"}:
            part.add_argument("--plan", action="store_true")
        if name == "verify":
            part.add_argument("--existing-checkout", action="store_true")
    remove = chg_commands.add_parser("remove", help="Remove the managed worktrees of an archived CHG")
    remove.add_argument("change_id")
    remove.add_argument("--repo")
    remove.add_argument("--plan", action="store_true", help="check eligibility without removing worktrees")
    for name in ("dev", "test"):
        part = commands.add_parser(name)
        part.add_argument("scenario", choices=("fast", "repo", "integration", "e2e", "real") + (("example",) if name == "dev" else ()))
        part.add_argument("--repo")
        part.add_argument("--plan", action="store_true")
        part.add_argument("--change")
    from scripts.lib.execution import add_commands, dispatch_session
    add_commands(commands)
    args = parser.parse_args(argv)
    try:
        if getattr(args, "repo", None) is not None:
            args.repo = repo_name(ROOT, args.repo)
        if args.command == "status":
            cmd_status(ROOT, args.change)
        elif args.command == "chg" and args.chg_command == "remove":
            if args.plan:
                cleanup(ROOT, args.change_id, True, repo=args.repo)
            else:
                with writer(ROOT, args.change_id) as fd:
                    cleanup(ROOT, args.change_id, False, pass_fds=(fd,), repo=args.repo)
        elif args.command == "chg" and args.chg_command in {"pr", "status"}:
            change = registered_change(ROOT, args.change_id, archived=args.chg_command == "status")
            if args.chg_command == "status":
                chg_status(ROOT, change, args.repo)
            else:
                with scenario_writer(ROOT, change.change_id, args.plan) as fd:
                    cmd_pr(change, args.repo, args.plan, ROOT, (fd,) if fd is not None else ())
        elif args.command == "chg":
            change = active_change(args.change_id)
            if args.chg_command == "start":
                cmd_start(change, args.plan)
            elif args.chg_command == "resume":
                cmd_resume(change)
            else:
                with scenario_writer(ROOT, change.change_id, args.plan) as fd:
                    run_scenario(fd, cmd_verify, change, args.plan, ROOT, args.existing_checkout)
        elif args.command == "session":
            dispatch_session(ROOT, args)
        else:
            change_id = args.change or inferred_change(ROOT)
            if args.change and manifest(ROOT, args.change) is None:
                raise WTError(f"{args.change}: no managed mapping; use the existing checkout workflow or wt chg start")
            with scenario_writer(ROOT, change_id, args.plan) as fd:
                command = cmd_dev if args.command == "dev" else cmd_test
                run_scenario(fd, command, args.scenario, args.repo, args.plan, ROOT, change_id)
    except (WTError, OSError, ValueError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1
    return 0


def scenario_writer(root: Path, change_id: str | None, plan: bool):
    from scripts.lib.execution import delegated_writer

    if change_id and not plan and manifest(root, change_id) is not None:
        if not delegated_writer(root, change_id):
            return writer(root, change_id)
    return nullcontext()


def run_scenario(fd: int | None, command, *args) -> None:
    token = command_fds.set((fd,) if fd is not None else ())
    try:
        command(*args)
    finally:
        command_fds.reset(token)


if __name__ == "__main__":
    raise SystemExit(main())
