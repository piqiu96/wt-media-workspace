"""Resolve, create and reconcile CHG worktrees using the main Workspace."""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path

from scripts.lib.change_metadata import CHANGE_ID_RE, ChangeMetadata, read_change
from scripts.lib.workspace_config import ConfigError, read_section

try:
    import fcntl
except ImportError:
    fcntl = None

WORKSPACE = "wt-media-workspace"
RUNTIME_REPOS = ("wt-media-cloud", "wt-media-agent", "wt-media-desktop")
UPSTREAM = "refs/remotes/origin/main"


class WTError(Exception):
    pass


class LockBusy(WTError):
    pass


def git_result(repo: Path, *args: str, pass_fds: tuple[int, ...] = (),
               text: bool = True) -> subprocess.CompletedProcess:
    local_keys = {
        "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE",
        "GIT_CONFIG", "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS",
    }
    env = {key: value for key, value in os.environ.items() if key not in local_keys}
    return subprocess.run(
        ["git", "--no-optional-locks", "-C", str(repo), *args],
        capture_output=True, text=text, env=env, check=False, pass_fds=pass_fds,
    )


def git(repo: Path, *args: str, required: bool = True, pass_fds: tuple[int, ...] = ()) -> str:
    result = git_result(repo, *args, pass_fds=pass_fds)
    if result.returncode and required:
        raise WTError(f"{repo}: git {' '.join(args)}: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout.strip() if result.returncode == 0 else ""


def fetch_main(repo: Path, pass_fds: tuple[int, ...] = ()) -> None:
    git(repo, "fetch", "--no-tags", "--no-recurse-submodules", "--no-write-fetch-head", "--refmap=",
        "origin", f"+refs/heads/main:{UPSTREAM}", pass_fds=pass_fds)


def present(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def exact_path(path: Path) -> Path:
    if not path.is_absolute() or path.resolve() != path:
        raise WTError(f"path outside the authorized location or redirected: {path}")
    return path


def common_dir(path: Path) -> Path:
    return Path(git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()


def checkout(path: Path) -> Path:
    if not path.is_dir() or git(path, "rev-parse", "--show-toplevel", required=False) != str(path):
        raise WTError(f"repository unavailable or not a Git checkout root: {path}")
    return path


def worktree_list(repo: Path) -> dict[Path, dict[str, str]]:
    listing = git_result(repo, "worktree", "list", "--porcelain", "-z")
    if listing.returncode:
        raise WTError(f"{repo}: cannot list worktrees: {listing.stderr.strip()}")
    rows = {}
    for record in listing.stdout.split("\0\0"):
        fields = dict(field.partition(" ")[::2] for field in record.split("\0") if field)
        if "worktree" in fields:
            rows[Path(fields["worktree"])] = fields
    return rows


def main_workspace(root: Path) -> Path:
    root = root.resolve()
    if not present(root / ".git"):
        return root
    primary = next(iter(worktree_list(checkout(root))))
    checkout(primary)
    if common_dir(primary) != common_dir(root):
        raise WTError(f"Workspace Git common-dir mismatch: {root}")
    return primary


def main_repositories(root: Path) -> dict[str, Path]:
    primary = main_workspace(root)
    try:
        mapping = read_section(primary / "config" / "repository-map.yaml", "repositories")
        paths = {f"wt-media-{name}": (primary / settings["path"]).resolve() for name, settings in mapping.items()}
    except (ConfigError, KeyError, TypeError) as exc:
        raise WTError(f"invalid repository-map.yaml: {exc}") from exc
    if paths.get(WORKSPACE) != primary or len(set(paths.values())) != len(paths):
        raise WTError("repository-map.yaml must identify Workspace primary and distinct repositories")
    return paths


def state_root(root: Path) -> Path:
    return exact_path(main_workspace(root) / ".wt")


def environment_owner(root: Path) -> Path:
    return state_root(root) / "state" / "local-environment.json"


def task_dir(root: Path, change_id: str) -> Path:
    if not CHANGE_ID_RE.fullmatch(change_id):
        raise WTError(f"invalid CHG id: {change_id}")
    return exact_path(main_workspace(root).parent / ".worktrees" / change_id)


def inferred_change(root: Path) -> str | None:
    root = root.resolve()
    primary = main_workspace(root)
    if root != primary and root.parent.parent == primary.parent / ".worktrees":
        return root.parent.name if CHANGE_ID_RE.fullmatch(root.parent.name) else None
    return None


def read_receipt(path: Path) -> dict | None:
    exact_path(path)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise WTError(f"cannot read receipt {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise WTError(f"invalid receipt: {path}")
    return data


def write_receipt(path: Path, data: dict) -> None:
    exact_path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as output:
        temporary = Path(output.name)
        try:
            json.dump(data, output, ensure_ascii=False, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


@contextmanager
def lock(path: Path, message: str):
    if fcntl is None:
        raise WTError("managed execution requires POSIX file locks")
    exact_path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise LockBusy(message) from exc
        yield fd
    finally:
        os.close(fd)


def locked(path: Path) -> bool | None:
    exact_path(path)
    if not path.exists():
        return False
    if fcntl is None:
        return None
    with path.open("rb") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
    return False


def writer_path(root: Path, change_id: str) -> Path:
    task_dir(root, change_id)
    return state_root(root) / "locks" / f"{change_id}.writer"


def lease_path(root: Path, change_id: str) -> Path:
    task_dir(root, change_id)
    return state_root(root) / "sessions" / f"{change_id}.app.json"


@contextmanager
def writer(root: Path, change_id: str, *, app: bool = False):
    with lock(writer_path(root, change_id), f"{change_id}: active WT writer; wait for it to exit") as fd:
        lease = read_receipt(lease_path(root, change_id))
        if lease is not None and not app:
            raise WTError(
                f"{change_id}: active App writer ({lease.get('id')}); finish the turn, release the "
                f"thread in App, then run wt session release {change_id}"
            )
        yield fd


def manifest_path(root: Path, change_id: str) -> Path:
    task_dir(root, change_id)
    return state_root(root) / "worktrees" / f"{change_id}.json"


def manifest(root: Path, change_id: str) -> dict | None:
    path = manifest_path(root, change_id)
    data = read_receipt(path)
    if data is None:
        return None
    if (data.get("version") != 1 or data.get("change") != change_id
            or data.get("phase") not in {"preparing", "ready", "removing", "removed"}
            or not isinstance(data.get("repositories"), dict)
            or WORKSPACE not in data["repositories"]):
        raise WTError(f"invalid worktree manifest: {path}")
    return data


def authorized_names(change: ChangeMetadata) -> set[str]:
    return {WORKSPACE, *change.affected_repos}


def repo_name(root: Path, value: str) -> str:
    names = main_repositories(root)
    name = value if value in names else f"wt-media-{value}"
    if name not in names:
        raise WTError(f"unknown repository {value!r}; choose from {', '.join(names)}")
    return name


def manifest_paths(root: Path, change_id: str, data: dict, repo: str | None = None) -> dict[str, Path]:
    mains = main_repositories(root)
    group = task_dir(root, change_id)
    paths = {}
    for name, row in data["repositories"].items():
        if repo is not None and name != repo:
            continue
        if name not in mains or not isinstance(row, dict):
            raise WTError(f"{change_id}: unknown repository in worktree manifest: {name}")
        source = checkout(mains[name])
        path = exact_path(group / name)
        base = row.get("base")
        if (row.get("path") != str(path) or row.get("source") != str(source)
                or row.get("common_dir") != str(common_dir(source))
                or not isinstance(base, str) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", base)
                or git(source, "rev-parse", "--verify", f"{base}^{{commit}}", required=False) != base):
            raise WTError(f"{change_id}: invalid repository identity or baseline: {name}")
        if source == path or source.is_relative_to(group) or path.is_relative_to(source):
            raise WTError(f"{change_id}: worktree must be outside its source checkout: {path}")
        paths[name] = path
    return paths


def tree_head(path: Path, row: dict, change_id: str) -> str:
    ref = f"refs/heads/chg/{change_id}"
    checkout(path)
    if str(common_dir(path)) != row["common_dir"] or git(path, "symbolic-ref", "-q", "HEAD", required=False) != ref:
        raise WTError(f"{change_id}: worktree common-dir or branch mismatch: {path}")
    tree = worktree_list(Path(row["source"])).get(path, {})
    if tree.get("branch") != ref or "prunable" in tree:
        raise WTError(f"{change_id}: worktree registration mismatch: {path}")
    head = git(path, "rev-parse", "HEAD")
    if git_result(path, "merge-base", "--is-ancestor", row["base"], head).returncode:
        raise WTError(f"{change_id}: HEAD drift outside baseline {row['base']}: {path} at {head}")
    return head


def managed_paths(root: Path, change_id: str) -> dict[str, Path]:
    require_task_scope(root, change_id)
    data = manifest(root, change_id)
    if data is None or data["phase"] != "ready":
        raise WTError(f"{change_id}: worktrees are not ready; run wt chg start {change_id}")
    paths = manifest_paths(root, change_id, data)
    for name, path in paths.items():
        tree_head(path, data["repositories"][name], change_id)
    change = read_change(paths[WORKSPACE] / "delivery" / "active" / change_id / "change.md")
    if set(paths) != authorized_names(change):
        raise WTError(f"{change_id}: registered worktrees disagree with affected_repos")
    return paths


def require_task_scope(root: Path, change_id: str) -> None:
    if root.resolve() not in {main_workspace(root), task_dir(root, change_id) / WORKSPACE}:
        raise WTError(f"{change_id}: invoke from its Workspace worktree or main Workspace")


def repositories(root: Path, change_id: str | None = None) -> dict[str, Path]:
    root = root.resolve()
    local = inferred_change(root)
    if local and change_id and local != change_id:
        raise WTError(f"this Workspace belongs to {local}, not {change_id}")
    change_id = change_id or local
    if change_id and manifest(root, change_id) is not None:
        return managed_paths(root, change_id)
    if root != main_workspace(root):
        return {WORKSPACE: root}
    return main_repositories(root)


def require_repo(paths: dict[str, Path], name: str) -> Path:
    if name not in paths:
        raise WTError(f"repository unavailable in this workspace: {name}")
    return checkout(paths[name])


def _intent(root: Path, change: ChangeMetadata, dependency_bases: dict[str, str], *,
            pass_fds: tuple[int, ...]) -> dict:
    mains = main_repositories(root)
    group = task_dir(root, change.change_id)
    if present(group):
        raise WTError(f"unowned task directory already exists: {group}")
    rows = {}
    for name in sorted(authorized_names(change), key=lambda name: (name != WORKSPACE, name)):
        source = require_repo(mains, name)
        base = dependency_bases.get(name)
        if base is None:
            fetch_main(source, pass_fds=pass_fds)
            base = git(source, "rev-parse", "--verify", f"{UPSTREAM}^{{commit}}", required=False)
        if not base:
            raise WTError(f"{name}: confirmed origin/main unavailable; refresh it before start")
        rows[name] = {"source": str(source), "common_dir": str(common_dir(source)),
                      "path": str(group / name), "base": base, "intent": uuid.uuid4().hex}
    record = f"delivery/active/{change.change_id}/change.md"
    registered = git(mains[WORKSPACE], "show", f"{rows[WORKSPACE]['base']}:{record}", required=False)
    if not registered or registered != change.path.read_text(encoding="utf-8").strip():
        raise WTError(f"{record} is absent on confirmed origin/main or differs from its registered copy")
    return {"version": 1, "change": change.change_id, "phase": "preparing", "repositories": rows}


def _clean(path: Path, *, allow_python_artifacts: bool = False) -> bool:
    result = git_result(path, "status", "--porcelain", "-z", "--ignored", "--untracked-files=all", text=False)
    if result.returncode:
        raise WTError(f"{path}: cannot inspect worktree status: {os.fsdecode(result.stderr).strip()}")
    if not allow_python_artifacts:
        return not result.stdout
    for entry in filter(None, result.stdout.split(b"\0")):
        if not entry.startswith(b"!! ") or not entry.endswith((b".pyc", b".pyo", b".pyd", b"$py.class")):
            return False
        artifact = path / os.fsdecode(entry[3:])
        if artifact.is_symlink() or not artifact.is_file():
            return False
    return True


def _initially_missing(path: Path) -> list[str]:
    result = git_result(path, "status", "--porcelain", "-z", "--ignored", "--untracked-files=all")
    if result.returncode:
        raise WTError(f"{path}: cannot inspect the interrupted checkout: {result.stderr.strip()}")
    entries = [entry for entry in result.stdout.split("\0") if entry]
    if any(not entry.startswith(" D ") for entry in entries):
        raise WTError(f"{path}: interrupted checkout has changes other than missing tracked files; preserve for review")
    return [entry[3:] for entry in entries]


def _pending(root: Path, change_id: str, data: dict, *, fresh: bool = False) -> dict[str, str]:
    paths = manifest_paths(root, change_id, data)
    group = task_dir(root, change_id)
    ref = f"refs/heads/chg/{change_id}"
    if group.exists() and not group.is_dir():
        raise WTError(f"task location is not a directory: {group}")
    if group.is_dir() and set(group.iterdir()) - set(paths.values()):
        raise WTError(f"{change_id}: unknown entries in {group}; preserve for review")
    pending = {}
    for name, path in paths.items():
        row = data["repositories"][name]
        source = Path(row["source"])
        trees = worktree_list(source)
        tip = git(source, "show-ref", "--verify", "--hash", ref, required=False)
        owned = (not fresh and tip == row["base"] and row.get("intent")
                 and git(source, "reflog", "show", "-1", "--format=%gs", ref, required=False)
                 == f"wt-worktree:{row['intent']}")
        registration = trees.get(path)
        if present(path):
            if not owned or tree_head(path, row, change_id) != row["base"]:
                raise WTError(f"{change_id}: path conflict or pending worktree HEAD drift: {path}")
            if registration.get("locked") == "initializing":
                _initially_missing(path)
                pending[name] = "finish-checkout"
            elif "locked" in registration or not _clean(path):
                raise WTError(f"{change_id}: path conflict, pending worktree has HEAD drift or local files: {path}")
            continue
        branch_elsewhere = any(where != path and item.get("branch") == ref for where, item in trees.items())
        if branch_elsewhere or (tip and not owned):
            raise WTError(f"{change_id}: branch or registered path conflict for {name}; preserve for review")
        if registration and (not owned or registration.get("branch") != ref or registration.get("HEAD") != tip
                             or ("locked" in registration and registration["locked"] != "initializing")):
            raise WTError(f"{change_id}: unknown or locked Git registration: {path}")
        if registration:
            pending[name] = "repair-initializing" if "locked" in registration else "repair"
        else:
            pending[name] = "checkout" if owned else "create"
    return pending


def provision(root: Path, change: ChangeMetadata, plan: bool, pass_fds: tuple[int, ...] = (), *,
              dependency_bases: dict[str, str] | None = None) -> Path:
    change_id = change.change_id
    receipt = manifest_path(root, change_id)
    data = manifest(root, change_id)
    if data and data["phase"] == "ready":
        paths = managed_paths(root, change_id)
        print(f"{change_id}: existing worktrees verified")
        return paths[WORKSPACE]
    if data and data["phase"] != "preparing":
        raise WTError(f"{change_id}: cleanup has started")
    fresh = data is None
    data = data or _intent(root, change, dependency_bases or {}, pass_fds=pass_fds)
    if set(data["repositories"]) != authorized_names(change):
        raise WTError(f"{change_id}: affected_repos changed since worktree intent; review before retry")
    todo = _pending(root, change_id, data, fresh=fresh)
    for name, row in data["repositories"].items():
        action = todo.get(name, "reconciled")
        print(f"{name}: {action} {row['path']} from {row['base']}")
    destination = task_dir(root, change_id) / WORKSPACE
    if plan:
        return destination
    if fresh:
        write_receipt(receipt, data)
    for name, action in todo.items():
        row = data["repositories"][name]
        source = Path(row["source"])
        branch = f"chg/{change_id}"
        if action == "finish-checkout":
            path = Path(row["path"])
            missing = _initially_missing(path)
            if missing:
                git(path, "--literal-pathspecs", "restore", "--worktree", "--", *missing, pass_fds=pass_fds)
            if not _clean(path):
                raise WTError(f"{path}: interrupted checkout is still dirty; preserve for review")
            git(source, "worktree", "unlock", row["path"], pass_fds=pass_fds)
            continue
        if action == "create":
            git(source, "update-ref", "--create-reflog", "-m", f"wt-worktree:{row['intent']}",
                f"refs/heads/{branch}", row["base"], "0" * len(row["base"]), pass_fds=pass_fds)
        if action == "repair-initializing":
            git(source, "worktree", "unlock", row["path"], pass_fds=pass_fds)
        if action in {"repair", "repair-initializing"}:
            git(source, "worktree", "remove", row["path"], pass_fds=pass_fds)
        git(source, "worktree", "add", row["path"], branch, pass_fds=pass_fds)
    if _pending(root, change_id, data):
        raise WTError(f"{change_id}: Git did not complete the intended worktree group")
    data["phase"] = "ready"
    write_receipt(receipt, data)
    return destination


def cleanup(root: Path, change_id: str, plan: bool, pass_fds: tuple[int, ...] = (),
            repo: str | None = None) -> None:
    main = main_workspace(root)
    if root.resolve() != main:
        raise WTError("run cleanup from main Workspace")
    data = manifest(root, change_id)
    if not data or data["phase"] not in {"ready", "removing", "removed"}:
        raise WTError(f"{change_id}: no owned worktree group eligible for cleanup; check wt chg status")
    rows = data["repositories"]
    if repo is not None and repo not in rows:
        raise WTError(f"{repo} is outside {change_id}; check wt chg status {change_id}")
    if plan and (locked(writer_path(root, change_id)) or read_receipt(lease_path(root, change_id)) is not None):
        raise WTError(f"{change_id}: a writer is active; cleanup refused")
    record = f"delivery/completed/{change_id}/change.md"
    active = f"delivery/active/{change_id}/change.md"
    archive = main / record
    if (main / active).exists() or git(main, "cat-file", "-t", f"{UPSTREAM}:{active}", required=False):
        raise WTError(f"{change_id}: still active")
    if (not archive.is_file() or read_change(archive).status != "DONE"
            or git(main, "show", f"{UPSTREAM}:{record}", required=False) != archive.read_text().strip()):
        raise WTError(f"{change_id}: cleanup requires its DONE archive on confirmed origin/main")
    if set(rows) != authorized_names(read_change(archive)):
        raise WTError(f"{change_id}: archived scope differs from receipt; review before cleanup")
    paths = manifest_paths(root, change_id, data, repo)
    owner = read_receipt(environment_owner(root))
    if owner and owner.get("workspace") == str(task_dir(root, change_id) / WORKSPACE):
        raise WTError(f"{change_id}: stop its shared local environment before cleanup")
    group = task_dir(root, change_id)
    if group.is_dir() and set(group.iterdir()) - {group / name for name in rows}:
        raise WTError(f"{change_id}: unknown entries in {group}; cleanup refused")
    if root.resolve().is_relative_to(group) or Path.cwd().resolve().is_relative_to(group):
        raise WTError("run cleanup from outside the task worktrees")
    remaining = {}
    legacy_removal = data["phase"] == "removing" and all("cleanup" not in row for row in rows.values())
    for name, path in paths.items():
        row = data["repositories"][name]
        source = Path(row["source"])
        ref = f"refs/heads/chg/{change_id}"
        trees = worktree_list(source)
        registration = trees.get(path, {})
        if row.get("cleanup") == "removed" or data["phase"] == "removed":
            if present(path) or registration:
                raise WTError(f"{path}: reappeared after removal; inspect its Git registration")
            continue
        if "locked" in registration:
            raise WTError(f"{path}: Git worktree is locked; cleanup refused")
        if present(path):
            head = tree_head(path, row, change_id)
            if not _clean(path, allow_python_artifacts=True):
                raise WTError(f"{path}: dirty or ignored files; cleanup refused")
            remaining[path] = (source, row, head, True)
        elif (row.get("cleanup") == "removing" or legacy_removal) and not any(
            registered != path and fields.get("branch") == ref for registered, fields in trees.items()
        ):
            head = git(source, "rev-parse", "--verify", ref)
            if registration:
                if registration.get("branch") != ref or registration.get("HEAD") != head:
                    raise WTError(f"{path}: stale registration identity mismatch; cleanup refused")
                remaining[path] = (source, row, head, False)
        else:
            raise WTError(f"{path}: missing or moved; cleanup refused")
        if git_result(source, "merge-base", "--is-ancestor", head, UPSTREAM).returncode:
            raise WTError(f"{path}: HEAD is not merged into origin/main; cleanup refused")
    for path in remaining:
        print(f"remove worktree {path}")
    if plan:
        return
    if data["phase"] == "removed":
        return
    data["phase"] = "removing"
    receipt = manifest_path(root, change_id)
    if legacy_removal:
        for row in rows.values():
            row["cleanup"] = "removing"
    for name in paths:
        if rows[name].get("cleanup") != "removed":
            rows[name]["cleanup"] = "removing"
    write_receipt(receipt, data)
    for path, (source, row, head, exists) in reversed(list(remaining.items())):
        if (present(path) != exists or (exists and (
                tree_head(path, row, change_id) != head or not _clean(path, allow_python_artifacts=True)))):
            raise WTError(f"{path}: HEAD or local files changed after cleanup preflight")
        git(source, "worktree", "remove", str(path), pass_fds=pass_fds)
    for name in paths:
        rows[name]["cleanup"] = "removed"
    if all(row.get("cleanup") == "removed" for row in rows.values()):
        if group.exists():
            group.rmdir()
        data["phase"] = "removed"
    write_receipt(receipt, data)
