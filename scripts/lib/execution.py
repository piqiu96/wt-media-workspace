"""Coordinate native Codex sessions and collect local execution receipts."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from contextlib import ExitStack, contextmanager
from pathlib import Path

from scripts.chg import active_change, verify_merged_dependencies
from scripts.lib.worktrees import (
    WORKSPACE, LockBusy, WTError, exact_path, git, lease_path, lock, locked, main_workspace,
    managed_paths, manifest, read_receipt, require_task_scope, state_root, write_receipt, writer, writer_path,
)

SLOTS = 2
EXECUTION_ID_ENV = "WT_MEDIA_EXECUTION_ID"


def session_file(root: Path, change_id: str) -> Path:
    writer_path(root, change_id)
    return state_root(root) / "sessions" / f"{change_id}.json"


def attempts(root: Path, change_id: str) -> Path:
    writer_path(root, change_id)
    return exact_path(state_root(root) / "attempts" / change_id)


def latest_attempt(root: Path, change_id: str) -> dict | None:
    latest = max(attempts(root, change_id).glob("*.json"), default=None)
    return read_receipt(latest) if latest else None


def delegated_writer(root: Path, change_id: str) -> bool:
    execution_id = os.environ.get(EXECUTION_ID_ENV)
    if not execution_id:
        return False
    latest = latest_attempt(root, change_id)
    return bool(latest and latest.get("execution_id") == execution_id
                and latest["exit_code"] is None and locked(writer_path(root, change_id)))


def thread_id(value: object) -> str:
    try:
        return str(uuid.UUID(str(value)))
    except ValueError as exc:
        raise WTError(f"invalid Codex thread UUID: {value}") from exc


def session_for(root: Path, change_id: str, paths: dict[str, Path]) -> dict | None:
    current = read_receipt(session_file(root, change_id))
    if current:
        thread_id(current.get("id"))
        if current.get("paths") != {name: str(path) for name, path in paths.items()}:
            raise WTError(f"{change_id}: session paths differ from the managed worktree mapping")
    return current


def session_status(root: Path, change_id: str) -> None:
    data = manifest(root, change_id)
    session = read_receipt(session_file(root, change_id))
    lease = read_receipt(lease_path(root, change_id))
    busy = locked(writer_path(root, change_id))
    attempt = latest_attempt(root, change_id)
    owner = "App" if lease else ("WT process" if busy else ("unknown" if busy is None else "idle"))
    print(f"{change_id}: trees={data['phase'] if data else 'unmanaged'}; "
          f"session={session['id'] if session else 'none'}; writer={owner}")
    if data and data["phase"] != "removed":
        if data["phase"] == "ready":
            try:
                managed_paths(main_workspace(root), change_id)
            except (WTError, OSError, ValueError) as exc:
                print(f"  worktree validation: {exc}")
        for name, item in data["repositories"].items():
            print(f"  {name}: {item['path']}")
    if attempt:
        outcome = attempt.get("exit_code")
        queued = attempt["queued"]
        print(f"  latest: {attempt['operation']}; queued={'unknown' if queued is None else queued}; "
              f"reply={attempt['reply_received']}; turn={attempt['turn']}; "
              f"exit={'unknown' if outcome is None else outcome}; pid={attempt.get('pid') or 'none'}; "
              f"receipt={attempt['receipt']}")
    try:
        change = active_change(change_id, root)
        print(f"  delivery: {change.status}")
    except (WTError, OSError, ValueError):
        print("  delivery: see Delivery Ledger or the archive")


@contextmanager
def execution_slot(root: Path):
    state = state_root(root)
    for number in range(1, SLOTS + 1):
        with ExitStack() as slot:
            try:
                fd = slot.enter_context(lock(state / "locks" / f"slot-{number}", "execution slot occupied"))
            except LockBusy:
                continue
            leases = (read_receipt(path) for path in (state / "sessions").glob("CHG-*.app.json"))
            if any(lease and lease["slot"] == number for lease in leases):
                continue
            yield number, fd
            return
    raise WTError(f"all {SLOTS} WT execution slots are occupied; retry when a writer releases one")


def inspect_heads(paths: dict[str, Path]) -> dict[str, str]:
    result = {}
    for name, path in paths.items():
        head = git(path, "rev-parse", "HEAD")
        state = git(path, "status", "--porcelain", "--untracked-files=all")
        result[name] = head
        print(f"{name}: {path} HEAD={head}\n{state or 'clean'}", flush=True)
    return result


def begin_attempt(root: Path, change_id: str, operation: str) -> tuple[Path, dict]:
    path = attempts(root, change_id) / f"{time.time_ns():020d}-{uuid.uuid4().hex}.json"
    record = {
        "operation": operation, "queued": False, "reply_received": False, "turn": "unknown",
        "pid": None, "exit_code": None, "receipt": str(path), "log": str(path.with_suffix(".jsonl")),
    }
    write_receipt(path, record)
    return path, record


def codex_command(paths: dict[str, Path], current: dict | None) -> list[str]:
    command = ["codex", "exec", "--cd", str(paths[WORKSPACE]), "--sandbox", "workspace-write"]
    for name, path in paths.items():
        if name != WORKSPACE:
            command.extend(("--add-dir", str(path)))
    if current:
        command.extend(("resume", "--json", current["id"], "-"))
    else:
        command.extend(("--json", "-"))
    return command


def run_turn(root: Path, change_id: str, operation: str, paths: dict[str, Path],
             current: dict | None, heads: dict[str, str], prompt: str, fds: tuple[int, ...]) -> None:
    receipt, attempt = begin_attempt(root, change_id, operation)
    binding = session_file(root, change_id)
    attempt["heads_before"] = heads
    attempt["queued"] = None
    attempt["execution_id"] = uuid.uuid4().hex
    write_receipt(receipt, attempt)
    process = None
    started = False
    try:
        with exact_path(receipt.with_suffix(".jsonl")).open("x", encoding="utf-8") as log:
            process = subprocess.Popen(
                codex_command(paths, current), cwd=paths[WORKSPACE], stdout=subprocess.PIPE,
                stdin=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", pass_fds=fds,
                env={**os.environ, EXECUTION_ID_ENV: attempt["execution_id"]},
            )
            attempt["pid"] = process.pid
            attempt["queued"] = True
            write_receipt(receipt, attempt)
            try:
                process.stdin.write(prompt)
                process.stdin.close()
            except BrokenPipeError:
                pass
            with process.stdout:
                for line in process.stdout:
                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(event, dict):
                        continue
                    kind = event.get("type")
                    item = event.get("item")
                    if kind == "thread.started":
                        sid = thread_id(event.get("thread_id"))
                        if current and sid != current["id"]:
                            raise WTError(f"{change_id}: Codex returned a different UUID; original binding retained")
                        if not current:
                            current = {"id": sid, "paths": {name: str(path) for name, path in paths.items()},
                                       "heads": heads}
                            write_receipt(binding, current)
                        started = True
                        attempt["thread_id"] = sid
                        print(f"Codex thread: {sid}", flush=True)
                    elif kind in {"turn.completed", "turn.failed"}:
                        attempt["turn"] = kind.removeprefix("turn.")
                        if kind == "turn.failed" and isinstance(event.get("error"), dict):
                            print(event["error"].get("message", ""), file=sys.stderr, flush=True)
                    elif kind == "error":
                        print(event.get("message", "Codex emitted an error"), file=sys.stderr, flush=True)
                    elif kind == "item.completed" and isinstance(item, dict) and item.get("type") == "agent_message":
                        attempt["reply_received"] = True
                        print(item.get("text", ""), flush=True)
                    elif kind not in {"turn.started", "error"}:
                        continue
                    log.write(json.dumps({"type": kind, "reply_received": attempt["reply_received"],
                                          "thread_id": attempt.get("thread_id")}) + "\n")
                    log.flush()
                    write_receipt(receipt, attempt)
            attempt["exit_code"] = process.wait()
    except OSError:
        if process is None:
            attempt["queued"] = False
        raise
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
        write_receipt(receipt, attempt)
    if attempt["exit_code"] or not started or attempt["turn"] != "completed":
        raise WTError(f"Codex turn incomplete (exit={attempt['exit_code']}, turn={attempt['turn']}); "
                      f"see {receipt}. For a native active writer, finish and release its thread before retrying.")
    current["heads"] = inspect_heads(managed_paths(root, change_id))
    write_receipt(binding, current)
    print(f"Codex exited {attempt['exit_code']}; CHG acceptance remains in Delivery.")


def queue_for_app(root: Path, change_id: str, workspace: Path, sid: str, prompt: str, fd: int) -> None:
    receipt, attempt = begin_attempt(root, change_id, "send")
    attempt["queued"] = None
    write_receipt(receipt, attempt)
    result = subprocess.run(
        ["codex", "queue", "--cd", str(workspace), "--thread", sid, f"--message={prompt}"],
        cwd=workspace, check=False, pass_fds=(fd,),
    )
    attempt.update(thread_id=sid, queued=result.returncode == 0, exit_code=result.returncode)
    with exact_path(receipt.with_suffix(".jsonl")).open("x", encoding="utf-8") as log:
        log.write(json.dumps({"type": "queue.accepted" if attempt["queued"] else "queue.failed"}) + "\n")
    write_receipt(receipt, attempt)
    if result.returncode:
        raise WTError(f"Codex queue exited {result.returncode}; see {receipt}")
    print("Queued with Codex; reply and turn outcome are unknown. Check the original App thread.")


def recover_binding(root: Path, change_id: str, paths: dict[str, Path], native_id: str | None) -> None:
    if native_id:
        sid = thread_id(native_id)
        codex_home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
        for path in (codex_home / "sessions").rglob(f"rollout-*-{sid}.jsonl"):
            with path.open(encoding="utf-8") as native:
                metadata = json.loads(native.readline())
            payload = metadata.get("payload", {})
            if (metadata.get("type") == "session_meta" and payload.get("id") == sid
                    and payload.get("cwd") == str(paths[WORKSPACE])):
                write_receipt(session_file(root, change_id), {
                    "id": sid, "paths": {name: str(path) for name, path in paths.items()},
                    "heads": inspect_heads(paths),
                })
                break
        else:
            raise WTError("native session metadata does not identify this Workspace worktree")
    receipt, attempt = begin_attempt(root, change_id, "recover")
    attempt["thread_id"] = sid if native_id else None
    write_receipt(receipt, attempt)
    print(f"Recovery recorded: {attempt['thread_id'] or 'no native thread confirmed'}")


def add_commands(commands) -> None:
    session = commands.add_parser("session").add_subparsers(dest="session_command", required=True)
    for name in ("start", "resume", "send", "status", "app", "release", "recover"):
        verb = session.add_parser(name)
        verb.add_argument("change_id")
        if name in {"start", "resume", "send"}:
            verb.add_argument("--prompt", required=True)
        if name in {"resume", "recover"}:
            verb.add_argument("--checked", action="store_true",
                              help="confirm review of Git state and previous external effects")
        if name == "recover":
            choice = verb.add_mutually_exclusive_group(required=True)
            choice.add_argument("--thread")
            choice.add_argument("--no-thread", action="store_true")


def dispatch_session(root: Path, args) -> None:
    change_id, operation = args.change_id, args.session_command
    if operation == "status":
        session_status(root, change_id)
        return
    require_task_scope(root, change_id)
    may_hold_app = operation in {"app", "release", "send"}
    with writer(root, change_id, app=may_hold_app) as write_fd:
        lease_file = lease_path(root, change_id)
        lease = read_receipt(lease_file)
        if operation == "release":
            if lease is None:
                raise WTError(f"{change_id}: no managed App writer to release")
            lease_file.unlink()
            print(f"{change_id}: released App writer {lease['id']}")
            return
        paths = managed_paths(root, change_id)
        change = active_change(change_id, root)
        verify_merged_dependencies(change, main_workspace(root), refresh=False)
        current = session_for(root, change_id, paths)
        previous = latest_attempt(root, change_id)
        uncertain = previous and previous.get("execution_id") and previous["queued"] is not False
        if operation == "recover":
            if current or not uncertain or not args.checked:
                raise WTError("recover requires an interrupted launch without a UUID and --checked")
            recover_binding(root, change_id, paths, args.thread)
            return
        if operation == "start":
            if current:
                raise WTError(f"{change_id}: existing thread {current['id']}; use wt session resume")
            if uncertain:
                raise WTError(f"{change_id}: previous launch has unknown outcome and no UUID; review native "
                              "history and use wt session recover")
        elif not current:
            raise WTError(f"{change_id}: no native session UUID recorded")
        if operation == "app":
            if not lease:
                inspect_heads(paths)
                with execution_slot(root) as (number, _):
                    write_receipt(lease_file, {"id": current["id"], "slot": number})
            elif lease["id"] != current["id"]:
                raise WTError(f"{change_id}: App lease UUID differs from native session binding")
            print(f"Open the original thread in App: codex://threads/{current['id']}")
            print(f"After its turn ends and the App releases the thread, run wt session release {change_id}.")
        elif operation == "send":
            if not lease or lease["id"] != current["id"]:
                raise WTError(f"{change_id}: acquire its App writer first, or use session resume for a CLI turn")
            queue_for_app(root, change_id, paths[WORKSPACE], current["id"], args.prompt, write_fd)
        else:
            heads = inspect_heads(paths)
            if operation == "resume":
                if heads != current.get("heads"):
                    print("WARN Git HEAD changed since the last collected Codex turn; review each worktree.")
                if not args.checked:
                    raise WTError("review the previous attempt, Git state and external effects; pass --checked to resume")
            with execution_slot(root) as (_, slot_fd):
                run_turn(root, change_id, operation, paths, current, heads, args.prompt, (write_fd, slot_fd))
