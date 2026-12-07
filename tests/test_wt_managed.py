from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from scripts.dev import local_env
from scripts.lib.worktrees import WTError, environment_owner, write_receipt

SOURCE = Path(__file__).resolve().parents[1]
IDS = ("CHG-20261202-201", "CHG-20261202-202", "CHG-20261202-203")
NAMES = ("wt-media-workspace", "wt-media-cloud", "wt-media-agent", "wt-media-desktop")

CODEX = """\
import json
import os
import sys
import time
import uuid
from pathlib import Path

args = sys.argv[1:]
cwd = Path.cwd()
sid = str(uuid.uuid5(uuid.NAMESPACE_URL, str(cwd)))
assert Path(args[args.index("--cd") + 1]) == cwd
if args[0] == "queue":
    assert args[args.index("--thread") + 1] == sid
    assert "--resume" not in args
    sys.exit(0)
assert args[0] == "exec"
assert args[args.index("--sandbox") + 1] == "workspace-write"
assert Path(args[args.index("--add-dir") + 1]) == cwd.parent / "wt-media-cloud"
assert args.count("--add-dir") == 1 and "--last" not in args
if "resume" in args:
    assert args[-2] == sid
prompt = sys.stdin.read()
def event(kind, **data):
    print(json.dumps({"type": kind, **data}), flush=True)
event("thread.started", thread_id=sid)
if prompt == "hold":
    barrier = Path(os.environ["WT_TEST_BARRIER"]) / cwd.parent.name
    deadline = time.monotonic() + 60
    while not barrier.exists():
        if time.monotonic() >= deadline:
            sys.exit("test did not release fake Codex")
        time.sleep(0.02)
if prompt == "fail":
    event("error", message="test transport error")
    event("turn.failed", error={"message": "test turn failure"})
    sys.exit(9)
event("item.completed", item={"type": "agent_message", "text": "native response"})
event("turn.completed")
"""


class ManagedWTTests(unittest.TestCase):
    def setUp(self):
        retained = os.environ.get("WT_NATIVE_ACCEPTANCE_DIR")
        if self._testMethodName == "test_native_two_task_acceptance" and retained:
            self.project = Path(tempfile.mkdtemp(prefix="wt-native-", dir=retained)).resolve()
            print(f"Native acceptance artifacts: {self.project}", flush=True)
        else:
            temporary = tempfile.TemporaryDirectory()
            self.addCleanup(temporary.cleanup)
            self.project = Path(temporary.name).resolve()
        self.root = self.project / NAMES[0]
        self.bin = self.project / "bin"
        self.bin.mkdir()
        self.env = {
            **os.environ, "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "PYTHONDONTWRITEBYTECODE": "1", "WT_TEST_BARRIER": str(self.project),
        }
        self.processes = []
        self.addCleanup(self.stop_processes)
        for name in NAMES:
            repo = self.project / name
            repo.mkdir()
            self.git(repo, "init", "-b", "main")
            self.git(repo, "config", "user.name", "WT Test")
            self.git(repo, "config", "user.email", "wt@example.test")
            remote = self.project / f"{name}.git"
            self.git(repo, "init", "--bare", str(remote))
            self.git(repo, "remote", "add", "origin", str(remote))
            (repo / ".gitignore").write_text(".wt/\n.ai/\nignored/\n")
            if repo != self.root:
                self.commit(repo)
        shutil.copytree(SOURCE / "scripts", self.root / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SOURCE / "bin", self.root / "bin")
        config = self.root / "config"
        config.mkdir()
        (config / "repository-map.yaml").write_text(
            "schema_version: 1\nrepositories:\n"
            + "".join(f"  {name.removeprefix('wt-media-')}:\n    path: ../{name}\n" for name in NAMES)
        )
        for change_id in IDS:
            record = self.record(change_id)
            record.parent.mkdir(parents=True)
            record.write_text(
                f"---\nid: {change_id}\nparent: none\nstatus: IMPLEMENTING\n"
                'depends_on: []\naffected_repos: ["wt-media-workspace", "wt-media-cloud"]\n'
                f"risk: L\n---\n# {change_id}: test\n\n## Change\n\nFixture.\n\n## Done When\n\nPass.\n"
            )
        self.commit(self.root)

    def stop_processes(self):
        for change_id in IDS:
            (self.project / change_id).touch()
        for process in self.processes:
            if process.poll() is None:
                process.kill()
            process.communicate(timeout=10)

    @staticmethod
    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, repo, upstream=True):
        self.git(repo, "add", "--all")
        self.git(repo, "commit", "-qm", "fixture")
        head = self.git(repo, "rev-parse", "HEAD")
        if upstream:
            self.git(repo, "push", "origin", "main")
        return head

    def record(self, change_id):
        return self.root / "delivery" / "active" / change_id / "change.md"

    def task(self, change_id, name=NAMES[0]):
        return self.project / ".worktrees" / change_id / name

    def cli(self, *args, workspace=None, success=True, usage_error=False):
        workspace = workspace or self.root
        result = subprocess.run(
            [sys.executable, str(workspace / "scripts" / "wt.py"), *args],
            cwd=workspace, env=self.env, capture_output=True, text=True, timeout=25,
        )
        expected = 0 if success else 1
        self.assertEqual(result.returncode, 2 if usage_error else expected, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def launch(self, *args):
        process = subprocess.Popen(
            [sys.executable, str(self.root / "scripts" / "wt.py"), *args],
            cwd=self.root, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        self.processes.append(process)
        return process

    def wait_for(self, path):
        end = time.monotonic() + 20
        while not path.exists() and time.monotonic() < end:
            time.sleep(0.04)
        self.assertTrue(path.exists(), str(path))

    def shim(self, name, body):
        path = self.bin / name
        path.write_text(f"#!{sys.executable}\n" + body)
        path.chmod(0o700)
        return path

    def publish_main_update(self, name):
        remote = self.project / f"{name}.git"
        publisher = self.project / f"{name}-publisher"
        self.git(self.project, "clone", "--branch", "main", str(remote), str(publisher))
        (publisher / "remote-update").touch()
        self.git(publisher, "add", "remote-update")
        self.git(publisher, "-c", "user.name=WT Test", "-c", "user.email=wt@example.test",
                 "commit", "-qm", "remote update")
        self.git(publisher, "push", "origin", "main")
        return self.git(publisher, "rev-parse", "HEAD")

    def test_start_plan_refreshes_remote_bases_without_provisioning(self):
        change_id = IDS[0]
        local_bases = {}
        remote_bases = {}
        for name in NAMES[:2]:
            repo = self.project / name
            local_bases[name] = self.git(repo, "rev-parse", "refs/heads/main")
            remote_bases[name] = self.publish_main_update(name)
            self.assertEqual(self.git(repo, "rev-parse", "refs/remotes/origin/main"), local_bases[name])

        output = self.cli("chg", "start", change_id, "--worktree", "--plan")

        self.assertFalse((self.root / ".wt").exists())
        self.assertFalse((self.project / ".worktrees").exists())
        for name, base in remote_bases.items():
            repo = self.project / name
            self.assertIn(f"{name}: create {self.task(change_id, name)} from {base}", output)
            self.assertEqual(self.git(repo, "rev-parse", "refs/remotes/origin/main"), base)
            self.assertEqual(self.git(repo, "branch", "--show-current"), "main")
            self.assertEqual(self.git(repo, "rev-parse", "refs/heads/main"), local_bases[name])
            self.assertEqual(self.git(repo, "branch", "--list", f"chg/{change_id}"), "")

    def test_start_pins_fresh_remote_bases_without_moving_local_main(self):
        change_id = IDS[0]
        local_bases = {}
        remote_bases = {}
        for name in NAMES[:2]:
            repo = self.project / name
            local_bases[name] = self.git(repo, "rev-parse", "refs/heads/main")
            remote_bases[name] = self.publish_main_update(name)
            self.assertEqual(self.git(repo, "rev-parse", "refs/remotes/origin/main"), local_bases[name])

        self.cli("chg", "start", change_id, "--worktree")

        receipt = self.root / ".wt" / "worktrees" / f"{change_id}.json"
        rows = json.loads(receipt.read_text())["repositories"]
        for name, base in remote_bases.items():
            repo = self.project / name
            self.assertEqual(rows[name]["base"], base)
            self.assertEqual(self.git(self.task(change_id, name), "rev-parse", "HEAD"), base)
            self.assertEqual(self.git(repo, "rev-parse", "refs/remotes/origin/main"), base)
            self.assertEqual(self.git(repo, "branch", "--show-current"), "main")
            self.assertEqual(self.git(repo, "rev-parse", "HEAD"), local_bases[name])
            self.assertEqual(self.git(repo, "rev-parse", "refs/heads/main"), local_bases[name])

    def test_start_fetch_failure_creates_no_worktrees_or_manifest(self):
        change_id = IDS[0]
        cloud = self.project / NAMES[1]
        self.git(cloud, "remote", "set-url", "origin", str(self.project / "missing-remote.git"))
        self.assertEqual(self.git(cloud, "rev-parse", "origin/main"), self.git(cloud, "rev-parse", "main"))

        output = self.cli("chg", "start", change_id, "--worktree", success=False)

        self.assertIn(str(cloud), output)
        self.assertIn("git fetch", output)
        self.assertIn("origin/main", output)
        self.assertFalse(self.task(change_id).parent.exists())
        self.assertFalse((self.root / ".wt" / "worktrees" / f"{change_id}.json").exists())
        for name in NAMES[:2]:
            self.assertEqual(self.git(self.project / name, "branch", "--list", f"chg/{change_id}"), "")

    def test_pr_single_repo_preview_rejects_wrong_branch_or_mapping(self):
        change_id = IDS[0]
        record = self.record(change_id)
        record.write_text(record.read_text().replace('"wt-media-workspace", "wt-media-cloud"', '"wt-media-workspace"'))
        self.commit(self.root)
        def preview(success=True):
            return self.cli("chg", "pr", change_id, "--repo", "workspace", "--plan", success=success)
        self.assertIn("--repo", self.cli("chg", "pr", change_id, "--plan", usage_error=True))
        self.assertIn("not ready", preview(False))
        url = "git@github.com:pilot/wt-media-workspace.git"
        remote = self.project / f"{NAMES[0]}.git"
        self.git(self.root, "config", f"url.{remote}.insteadOf", url)
        self.git(self.root, "remote", "set-url", "origin", url)
        self.cli("chg", "start", change_id, "--worktree")
        workspace = self.task(change_id)
        (workspace / "pilot.txt").write_text("pilot")
        self.assertIn("uncommitted", preview(False))
        self.assertIn("uncommitted", self.cli("chg", "pr", change_id, "--repo", "workspace", success=False))
        head = self.commit(workspace, upstream=False)
        output = preview()
        self.assertIn(head, output)
        self.assertNotIn(NAMES[1], output)
        self.git(workspace, "switch", "--detach")
        self.assertIn("branch mismatch", preview(False))
        self.git(workspace, "switch", f"chg/{change_id}")
        receipt = self.root / ".wt" / "worktrees" / f"{change_id}.json"
        mapping = json.loads(receipt.read_text())
        mapping["repositories"][NAMES[0]]["path"] = str(self.root)
        write_receipt(receipt, mapping)
        self.assertIn("identity", preview(False))

    def test_pr_delivery_rehearsal(self):
        change_id = IDS[0]
        branch = f"chg/{change_id}"
        remotes = {}
        self.shim("codex", CODEX)
        self.shim("gh", """\
import json, os, sys, subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
args = sys.argv[1:]
endpoint = urlsplit(args[args.index("api") + 1])
_, owner, name, resource = endpoint.path.split("/")
assert resource == "pulls" and owner == "pilot"
directory = Path(os.environ["WT_TEST_BARRIER"])
record = directory / (name + ".pr")
if "--method" not in args:
    query = parse_qs(endpoint.query)
    assert query["base"] == ["main"] and query["state"] == ["open"]
    assert query["head"][0].startswith("pilot:chg/")
    rows = [json.loads(record.read_text())] if record.exists() else []
    if rows and (directory / "follow-push").exists():
        rows[0]["head"]["sha"] = subprocess.check_output(
            ["git", "--git-dir", str(directory / (name + ".git")), "rev-parse", rows[0]["head"]["ref"]],
            text=True).strip()
    if rows and (directory / "close-first").exists():
        record.unlink()
    print(json.dumps(rows))
else:
    assert args[args.index("--method") + 1] == "POST"
    assert not record.exists(), "duplicate create"
    if (directory / ("fail-" + name)).exists():
        sys.exit("injected create failure")
    data = json.load(sys.stdin)
    assert data["draft"] is False and data["base"] == "main"
    assert data["head"].split("/")[1] in data["title"]
    def ref(branch):
        sha = subprocess.check_output(["git", "--git-dir", str(directory / (name + ".git")),
                                      "rev-parse", branch], text=True).strip()
        return {"ref": branch, "sha": sha, "repo": {"full_name": owner + "/" + name}}
    pr = {"head": ref(data["head"]), "base": ref("main"), "state": "open", "draft": False,
          "html_url": "https://github.com/pilot/" + name + "/pull/1"}
    record.write_text(json.dumps(pr))
    print(json.dumps(pr))
""")
        for name in NAMES[:2]:
            repo = self.project / name
            remote = self.project / f"{name}.git"
            url = f"https://github.com/pilot/{name}.git"
            self.git(repo, "config", f"url.{remote}.insteadOf", url)
            self.git(repo, "remote", "set-url", "origin", url)
            remotes[name] = remote
        self.cli("chg", "start", change_id, "--worktree", "--plan")
        self.cli("chg", "start", change_id, "--worktree")
        workspace = self.task(change_id)
        cloud = self.task(change_id, NAMES[1])
        self.cli("session", "start", change_id, "--prompt", "pilot")
        self.cli("chg", "resume", change_id, workspace=workspace)
        self.cli("session", "resume", change_id, "--checked", "--prompt", "continue")
        def pr(repo, *options, success=True):
            return self.cli("chg", "pr", change_id, "--repo", repo, *options, success=success)
        self.assertIn("skip", pr("cloud", "--plan"))
        self.assertIn("unknown repository", pr("typo", success=False))
        self.assertIn("outside", pr("agent", success=False))
        self.assertIn("CHG not found", self.cli("chg", "status", "CHG-20000101-999", success=False))
        self.assertIn(cloud.name, self.cli("chg", "status", change_id))
        self.assertIn(workspace.name, self.cli("chg", "status", change_id))
        self.assertNotIn(str(workspace), self.cli("chg", "status", change_id, "--repo", "cloud"))
        heads = {}
        for path in (workspace, cloud):
            (path / "pilot.txt").write_text(path.name)
        (cloud / "go.mod").write_text("module pilot\n\ngo 1.18\n")
        module = cloud / "internal" / "modules" / "pilot"
        module.mkdir(parents=True)
        (module / "pilot.go").write_text("package pilot\n")
        heads[cloud.name] = self.commit(cloud, upstream=False)
        (workspace / "tests").mkdir()
        (workspace / "tests/test_pilot.py").write_text(
            "from pathlib import Path\nimport unittest\nclass Pilot(unittest.TestCase):\n"
            "    def test_marker(self): self.assertEqual(Path('pilot.txt').read_text(), 'wt-media-workspace')\n"
        )
        heads[workspace.name] = self.commit(workspace, upstream=False)
        self.env["GOCACHE"] = str(self.project / "go-cache")
        self.cli("chg", "verify", change_id, workspace=workspace)
        before = [self.git(remote, "show-ref") for remote in remotes.values()]
        for name, head in heads.items():
            self.assertIn(head, pr(name, "--plan"))
        self.assertEqual(before, [self.git(remote, "show-ref") for remote in remotes.values()])
        self.assertFalse(list(self.project.glob("*.pr")))
        self.git(workspace, "push", "origin", branch)
        self.assertIn("remote branch missing", pr("cloud", success=False))
        self.assertFalse(list(self.project.glob("*.pr")))
        self.git(cloud, "push", "origin", branch)
        failure = self.project / f"fail-{cloud.name}"
        failure.touch()
        self.assertIn("injected create failure", pr("cloud", success=False))
        self.assertFalse(list(self.project.glob("*.pr")))
        self.assertIn("created", pr("workspace"))
        first = self.project / f"{workspace.name}.pr"
        original = first.read_bytes()
        failure.unlink()
        self.assertIn("reuse", pr("workspace"))
        self.assertIn("created", pr("cloud"))
        self.assertEqual(first.read_bytes(), original)
        for name, head in heads.items():
            self.assertEqual(json.loads((self.project / f"{name}.pr").read_text())["head"]["sha"], head)
        self.assertIn(": reuse https://", pr("cloud"))
        altered = json.loads(first.read_text())
        altered["head"]["sha"] = heads[cloud.name]
        first.write_text(json.dumps(altered))
        self.assertIn("PR head differs", pr("workspace", success=False))
        first.write_bytes(original)
        with self.subTest("existing PR closed during preflight"):
            (self.project / "close-first").touch()
            self.assertIn("PR changed", pr("workspace", success=False))
        (self.project / "close-first").unlink()
        first.write_bytes(original)
        with self.subTest("local revert leaves old remote head"):
            self.git(cloud, "restore", "--source=main", "--staged", "--worktree", "--", ".")
            self.commit(cloud, upstream=False)
            self.assertIn("remote head", pr("cloud", success=False))
        (cloud / "follow-up").touch()
        self.commit(cloud, upstream=False)
        main_before = self.git(remotes[cloud.name], "rev-parse", "main")
        self.git(cloud, "push", "origin", branch)
        (self.project / "follow-push").touch()
        (workspace / "unrelated-dirty").touch()
        self.assertIn(f"reuse https://github.com/pilot/{cloud.name}/pull/1", pr("cloud"))
        self.assertEqual(self.git(remotes[cloud.name], "rev-parse", "main"), main_before)

    def test_second_repository_error_keeps_intent_and_retry_uses_pinned_base(self):
        change_id = IDS[0]
        git = shutil.which("git")
        cloud = self.project / NAMES[1]
        base = self.git(cloud, "rev-parse", "HEAD")
        dependency_id = "CHG-20261201-001"
        archive = self.root / "delivery" / "completed" / dependency_id / "change.md"
        archive.parent.mkdir(parents=True)
        archive.write_text(
            f"---\nid: {dependency_id}\nparent: none\nstatus: DONE\n"
            f'depends_on: []\naffected_repos: ["wt-media-cloud"]\nrisk: L\n'
            f'merge_commits: {{"wt-media-cloud": "{base}"}}\n'
            f"---\n# {dependency_id}: test dependency\n\n## Change\n\nFixture.\n\n## Done When\n\nPass.\n"
        )
        record = self.record(change_id)
        record.write_text(record.read_text().replace("depends_on: []", f'depends_on: ["{dependency_id}"]'))
        self.commit(self.root)
        shim = self.shim("git", f"""
import os, sys
args = sys.argv[1:]
if "worktree" in args and "add" in args and {str(cloud)!r} in args:
    sys.exit("injected second repository failure")
os.execv({git!r}, [{git!r}, *args])
""")
        self.assertIn("second repository failure", self.cli("chg", "start", change_id, "--worktree", success=False))
        shim.unlink()
        self.assertTrue(self.task(change_id).is_dir())
        self.assertFalse(self.task(change_id, NAMES[1]).exists())
        (cloud / "remote-update").touch()
        self.commit(cloud)
        self.git(cloud, "remote", "set-url", "origin", str(self.project / "missing-remote.git"))
        self.cli("chg", "start", change_id, "--worktree")
        self.assertEqual(self.git(self.task(change_id, NAMES[1]), "rev-parse", "HEAD"), base)
        self.assertIn("existing worktrees verified", self.cli("chg", "start", change_id, "--worktree"))
        self.assertEqual(self.git(self.root, "branch", "--show-current"), "main")
        self.shim("codex", CODEX)
        self.cli("session", "start", change_id, "--prompt", "start")
        self.assertIn("Codex exited 0",
                      self.cli("session", "resume", change_id, "--checked", "--prompt", "continue"))

    def test_cloud_only_scope_and_partial_cleanup(self):
        change_id = IDS[0]
        record = self.record(change_id)
        record.write_text(record.read_text().replace('"wt-media-workspace", "wt-media-cloud"', '"wt-media-cloud"'))
        self.commit(self.root)
        self.cli("chg", "start", change_id, "--worktree", "--repo", "cloud", usage_error=True)
        self.cli("chg", "start", change_id, "--worktree")
        workspace = self.task(change_id)
        cloud = self.task(change_id, NAMES[1])
        self.assertEqual(set(workspace.parent.iterdir()), {workspace, cloud})
        moved = self.project / "temporarily-moved"
        cloud.rename(moved)
        self.assertIn("missing managed worktree", self.cli("chg", "status", change_id, "--repo", "cloud", success=False))
        self.assertIn("clean", self.cli("chg", "status", change_id, "--repo", "workspace"))
        moved.rename(cloud)
        self.assertIn("outside delivery scope", self.cli("chg", "pr", change_id, "--repo", "workspace", success=False))
        archive = self.root / "delivery" / "completed" / change_id / "change.md"
        archive.parent.mkdir(parents=True)
        archive.write_text(record.read_text().replace("IMPLEMENTING", "DONE"))
        record.unlink()
        self.commit(self.root)
        dirty = workspace / "preserve"
        dirty.touch()
        self.cli("chg", "remove", change_id, "--repo", "cloud", "--plan")
        self.assertTrue(cloud.is_dir())
        self.cli("chg", "remove", change_id, "--repo", "cloud")
        self.assertFalse(cloud.exists())
        self.assertTrue(dirty.exists())
        self.assertIn("removed", self.cli("chg", "status", change_id, "--repo", "cloud"))
        self.assertIn("dirty", self.cli("chg", "status", change_id, "--repo", "workspace"))
        self.cli("chg", "remove", change_id, "--repo", "cloud")
        cloud.mkdir()
        self.assertIn("reappeared", self.cli("chg", "remove", change_id, "--repo", "cloud", success=False))
        cloud.rmdir()
        dirty.unlink()
        (workspace / ".ai" / "CURRENT_CONTEXT.md").unlink()
        self.cli("chg", "remove", change_id)
        self.assertFalse(workspace.parent.exists())
        self.assertEqual(self.cli("chg", "status", change_id).count(": removed"), 2)

    def test_worktree_creation_reconciles_after_parent_is_killed(self):
        change_id = IDS[0]
        cloud = self.project / NAMES[1]
        git = shutil.which("git")
        started = self.project / "cloud-git-started"
        release = self.project / change_id
        shim = self.shim("git", f"""
import os, sys, time
from pathlib import Path
args = sys.argv[1:]
if "worktree" in args and "add" in args and {str(cloud)!r} in args:
    Path({str(started)!r}).touch()
    deadline = time.monotonic() + 60
    while not Path({str(release)!r}).exists():
        if time.monotonic() >= deadline:
            sys.exit("test did not release fake Git")
        time.sleep(0.02)
os.execv({git!r}, [{git!r}, *args])
""")
        process = self.launch("chg", "start", change_id, "--worktree")
        try:
            self.wait_for(started)
            process.kill()
            self.assertIn("active WT writer", self.cli("chg", "start", change_id, "--worktree", success=False))
        finally:
            release.touch()
        process.communicate(timeout=12)
        shim.unlink()
        self.assertIn("reconciled", self.cli("chg", "start", change_id, "--worktree"))
        self.assertIn("trees=ready", self.cli("status"))

    def test_initializing_git_registration_recovers_missing_checkout_data(self):
        cloud = self.project / NAMES[1]
        (cloud / "tracked").write_text("baseline")
        self.commit(cloud)
        for change_id, remove_directory in zip(IDS, (False, True)):
            with self.subTest(remove_directory=remove_directory):
                task = self.task(change_id, NAMES[1])
                git = shutil.which("git")
                shim = self.shim("git", f"""
import os, shutil, subprocess, sys
from pathlib import Path
args = sys.argv[1:]
if "worktree" in args and "add" in args and {str(task)!r} in args:
    subprocess.run([{git!r}, *args], check=True)
    subprocess.run([{git!r}, "-C", {str(cloud)!r}, "worktree", "lock", "--reason", "initializing", {str(task)!r}],
                   check=True)
    if {remove_directory!r}:
        shutil.rmtree({str(task)!r})
    else:
        (Path({str(task)!r}) / "tracked").unlink()
    sys.exit("injected initializing registration")
os.execv({git!r}, [{git!r}, *args])
""")
                self.assertIn("injected initializing registration", self.cli("chg", "start", change_id, "--worktree", success=False))
                shim.unlink()
                self.cli("chg", "start", change_id, "--worktree")
                self.assertEqual((task / "tracked").read_text(), "baseline")

    def test_ref_path_and_head_conflicts_refuse_plan_and_execution(self):
        change_id = IDS[0]
        self.git(self.project / NAMES[1], "branch", f"chg/{change_id}")
        self.assertIn("branch or registered path conflict", self.cli("chg", "start", change_id, "--worktree", "--plan", success=False))
        self.git(self.project / NAMES[1], "branch", "-d", f"chg/{change_id}")
        self.task(change_id).parent.mkdir(parents=True)
        self.assertIn("unowned task directory", self.cli("chg", "start", change_id, "--worktree", success=False))
        self.task(change_id).parent.rmdir()
        self.cli("chg", "start", change_id, "--worktree")
        manifest = self.root / ".wt" / "worktrees" / f"{change_id}.json"
        data = json.loads(manifest.read_text())
        cloud = data["repositories"][NAMES[1]]
        correct_path = cloud["path"]
        cloud["path"] = str(self.project / NAMES[1])
        write_receipt(manifest, data)
        for options in ((), ("--plan",)):
            error = self.cli("test", "fast", "--repo", NAMES[1], "--change", change_id, *options, success=False)
            self.assertIn("invalid repository identity", error)
        cloud["path"] = correct_path
        write_receipt(manifest, data)
        task = self.task(change_id, NAMES[1])
        self.git(task, "switch", "--detach")
        self.assertIn("branch mismatch", self.cli("chg", "verify", change_id, "--plan", success=False))
        self.git(task, "switch", f"chg/{change_id}")
        self.git(task, "checkout", "--orphan", "unrelated")
        self.git(task, "commit", "--allow-empty", "-qm", "unrelated history")
        unrelated = self.git(task, "rev-parse", "HEAD")
        self.git(task, "switch", f"chg/{change_id}")
        self.git(task, "reset", "--hard", unrelated)
        self.assertIn("HEAD drift", self.cli("chg", "verify", change_id, "--plan", success=False))

    def test_unstarted_managed_change_cannot_verify_main_checkouts(self):
        for options in ((), ("--plan",)):
            self.assertIn("no managed mapping", self.cli("chg", "verify", IDS[0], *options, success=False))
        self.assertIn(str(self.project / NAMES[1]), self.cli("chg", "verify", IDS[0], "--existing-checkout", "--plan"))

    def test_cleanup_preflight_protects_group_until_all_checks_pass(self):
        change_id = IDS[0]
        with (self.root / ".gitignore").open("a") as patterns:
            patterns.write((SOURCE / ".gitignore").read_text() + "\n.env\n")
        self.commit(self.root)
        self.cli("chg", "start", change_id, "--worktree")
        self.assertIn("still active", self.cli("chg", "remove", change_id, "--plan", success=False))
        archive = self.root / "delivery" / "completed" / change_id / "change.md"
        archive.parent.mkdir(parents=True)
        archive.write_text(self.record(change_id).read_text().replace("IMPLEMENTING", "DONE"))
        self.record(change_id).unlink()
        self.commit(self.root)
        workspace = self.task(change_id)
        cloud = self.task(change_id, NAMES[1])
        (workspace / ".ai" / "CURRENT_CONTEXT.md").unlink()
        unknown = cloud.parent / "unowned"
        unknown.touch()
        self.assertIn("unknown entries", self.cli("chg", "remove", change_id, success=False))
        unknown.unlink()
        (cloud / "dirty").touch()
        self.assertIn("dirty or ignored", self.cli("chg", "remove", change_id, success=False))
        (cloud / "dirty").unlink()
        (cloud / "ignored").mkdir()
        (cloud / "ignored" / "artifact").touch()
        self.assertIn("dirty or ignored", self.cli("chg", "remove", change_id, success=False))
        shutil.rmtree(cloud / "ignored")
        cache = workspace / "test cache" / "__pycache__"
        cache.mkdir(parents=True)
        (cache / "fixture.cpython-312.pyc").touch()
        self.assertIn(f"remove worktree {workspace}", self.cli("chg", "remove", change_id, "--plan"))
        for artifact in (workspace / "legacy.pyo", workspace / "extension.pyd", workspace / "fixture$py.class"):
            artifact.touch()
            self.git(workspace, "check-ignore", "--", str(artifact))
        for protected in (cache / "unknown\nartifact", workspace / ".env"):
            with self.subTest(protected=protected.name):
                protected.write_text("preserve")
                self.git(workspace, "check-ignore", "--", str(protected))
                self.assertIn("dirty or ignored", self.cli("chg", "remove", change_id, "--plan", success=False))
                self.assertIn("dirty or ignored", self.cli("chg", "remove", change_id, success=False))
                self.assertEqual(protected.read_text(), "preserve")
                self.assertTrue(cloud.is_dir())
                protected.unlink()
        tracked = workspace / ".gitignore"
        linked = cache / "linked.pyc"
        linked.symlink_to(tracked)
        self.assertIn("dirty or ignored", self.cli("chg", "remove", change_id, "--plan", success=False))
        self.assertTrue(linked.is_symlink())
        linked.unlink()
        original = tracked.read_text()
        tracked.write_text(original + "\n# local change\n")
        self.assertIn("dirty or ignored", self.cli("chg", "remove", change_id, success=False))
        self.assertTrue(cloud.is_dir())
        tracked.write_text(original)
        (cloud / "unmerged").touch()
        head = self.commit(cloud, upstream=False)
        self.assertIn("not merged", self.cli("chg", "remove", change_id, success=False))
        self.assertTrue(workspace.is_dir())
        self.git(self.project / NAMES[1], "update-ref", "refs/remotes/origin/main", head)
        self.git(self.root, "worktree", "lock", str(workspace))
        for options in ((), ("--plan",)):
            self.assertIn("Git worktree is locked", self.cli("chg", "remove", change_id, *options, success=False))
            self.assertTrue(cloud.exists())
        self.git(self.root, "worktree", "unlock", str(workspace))
        lease = self.root / ".wt" / "sessions" / f"{change_id}.app.json"
        write_receipt(lease, {"id": "test", "slot": 1})
        self.assertIn("writer is active", self.cli("chg", "remove", change_id, "--plan", success=False))
        lease.unlink()
        plan = self.cli("chg", "remove", change_id, "--plan")
        for path in (workspace, cloud):
            self.assertIn(f"remove worktree {path}", plan)
        self.assertTrue(workspace.is_dir())
        receipt = self.root / ".wt" / "worktrees" / f"{change_id}.json"
        data = json.loads(receipt.read_text())
        data["phase"] = "removing"
        write_receipt(receipt, data)
        shutil.rmtree(cloud)
        self.cli("chg", "remove", change_id)
        self.assertFalse(workspace.exists())
        self.assertNotIn(str(cloud), self.git(self.project / NAMES[1], "worktree", "list"))
        self.assertEqual(self.git(self.root, "branch", "--show-current"), "main")

    def test_two_processes_limit_and_killed_parent_unknown_exit_then_resume(self):
        self.shim("codex", CODEX)
        for change_id in IDS:
            self.cli("chg", "start", change_id, "--worktree")
        first, second = IDS[:2]
        processes = [self.launch("session", "start", change_id, "--prompt", "hold") for change_id in (first, second)]
        for change_id in (first, second):
            self.wait_for(self.root / ".wt" / "sessions" / f"{change_id}.json")
        self.assertIn("active WT writer", self.cli("session", "start", first, "--prompt", "duplicate", success=False))
        self.assertIn("all 2 WT execution slots", self.cli("session", "start", IDS[2], "--prompt", "third", success=False))
        processes[0].kill()
        self.assertIn("active WT writer", self.cli("session", "app", first, success=False))
        (self.project / first).touch()
        processes[0].communicate(timeout=12)
        status = self.cli("session", "status", first)
        self.assertIn("exit=unknown", status)
        self.assertIn("writer=idle", status)
        self.assertIn("turn=completed", self.cli("session", "resume", first, "--checked", "--prompt", "continue")
                      + self.cli("session", "status", first))
        self.assertIn("writer=WT process", self.cli("session", "status", second))
        (self.project / second).touch()
        stdout, stderr = processes[1].communicate(timeout=12)
        self.assertEqual(processes[1].returncode, 0, stdout + stderr)
        self.assertIn("exit=0", self.cli("session", "status", second))

    def test_attempts_app_handoff_and_queue_do_not_imply_delivery(self):
        self.shim("codex", CODEX)
        change_id = IDS[0]
        self.cli("chg", "start", change_id, "--worktree")
        output = self.cli("session", "start", change_id, "--prompt", "fail", success=False)
        sid = output.split("Codex thread: ")[1].splitlines()[0]
        self.assertIn("exit=9", self.cli("session", "status", change_id))
        self.assertIn("test transport error", output)
        self.assertIn("test turn failure", output)
        self.assertIn(f"codex://threads/{sid}", self.cli("session", "app", change_id))
        self.assertIn("active App writer", self.cli("session", "resume", change_id, "--checked", "--prompt", "resume",
                                                     success=False))
        self.cli("session", "send", change_id, "--prompt", "sensitive fixture prompt")
        status = self.cli("status", "--change", change_id)
        self.assertIn("queued=True; reply=False; turn=unknown; exit=0", status)
        self.assertIn("delivery: IMPLEMENTING", status)
        self.cli("chg", "start", IDS[1], "--worktree")
        self.assertIn("its Workspace worktree", self.cli("session", "release", change_id, workspace=self.task(IDS[1]),
                                                       success=False))
        self.cli("session", "release", change_id)
        self.assertIn("pass --checked", self.cli("session", "resume", change_id, "--prompt", "continue", success=False))
        self.assertIn(sid, self.cli("session", "resume", change_id, "--checked", "--prompt", "continue"))
        for path in (self.root / ".wt" / "attempts" / change_id).iterdir():
            data = path.read_text()
            self.assertNotIn("sensitive fixture prompt", data)
            self.assertNotIn("native response", data)

    def test_unknown_launch_recovery_requires_native_workspace_identity(self):
        self.shim("codex", CODEX)
        change_id = IDS[0]
        self.cli("chg", "start", change_id, "--worktree")
        attempt = self.root / ".wt" / "attempts" / change_id / "0000.json"
        write_receipt(attempt, {"queued": True, "exit_code": -9, "execution_id": "interrupted"})
        self.assertIn("use wt session recover", self.cli("session", "start", change_id, "--prompt", "check", success=False))
        sid = str(uuid.uuid5(uuid.NAMESPACE_URL, str(self.task(change_id))))
        native = self.project / "codex-home"
        self.env["CODEX_HOME"] = str(native)
        rollout = native / "sessions" / f"rollout-fixture-{sid}.jsonl"
        rollout.parent.mkdir(parents=True)
        metadata = {"type": "session_meta", "payload": {"id": sid, "cwd": str(self.task(IDS[1]))}}
        rollout.write_text(json.dumps(metadata) + "\nprivate native conversation\n")
        args = ("session", "recover", change_id, "--checked", "--thread", sid)
        self.assertIn("does not identify this Workspace", self.cli(*args, success=False))
        metadata["payload"]["cwd"] = str(self.task(change_id))
        rollout.write_text(json.dumps(metadata) + "\nprivate native conversation\n")
        self.assertIn(sid, self.cli(*args))
        self.assertIn(sid, self.cli("session", "resume", change_id, "--checked", "--prompt", "continue"))

    def test_shared_environment_refuses_other_workspace_and_serializes_commands(self):
        from scripts.lib.worktrees import lock, state_root

        owner = environment_owner(self.root)
        write_receipt(owner, {"workspace": "/other-workspace", "runtime": "/other-runtime"})
        with patch.object(local_env, "WORKSPACE_DIR", self.root), patch.object(local_env, "MANAGED_ENVIRONMENT", False):
            with self.assertRaisesRegex(WTError, "belongs to /other-workspace"):
                with local_env.shared_environment("verify"):
                    self.fail("other environment must not be verified")
            owner.unlink()
            with lock(state_root(self.root) / "locks" / "local-environment", "already locked"):
                with self.assertRaisesRegex(WTError, "in use by another"):
                    with local_env.shared_environment("verify"):
                        self.fail("environment lock must remain exclusive")

    @unittest.skipUnless(os.environ.get("WT_RUN_NATIVE_ACCEPTANCE") == "1", "requires real Codex service")
    def test_native_two_task_acceptance(self):
        for change_id in IDS[:2]:
            self.cli("chg", "start", change_id, "--worktree")
        processes = [
            self.launch("session", "start", change_id, "--prompt",
                        f"Do only this non-production test. Create WT-ACCEPTANCE.txt in your current Workspace "
                        f"and sibling ../wt-media-cloud with the exact line {change_id} plus a newline. "
                        "Read those files back and report the values. Do not modify any other files or use "
                        "network, services, Git commits, or pushes.")
            for change_id in IDS[:2]
        ]
        sessions = []
        for change_id, process in zip(IDS, processes):
            stdout, stderr = process.communicate(timeout=110)
            self.assertEqual(process.returncode, 0, stdout + stderr)
            session = json.loads((self.root / ".wt" / "sessions" / f"{change_id}.json").read_text())["id"]
            sessions.append(session)
            for name in NAMES[:2]:
                self.assertEqual((self.task(change_id, name) / "WT-ACCEPTANCE.txt").read_text(), f"{change_id}\n")
                self.assertFalse((self.project / name / "WT-ACCEPTANCE.txt").exists())
        self.assertEqual(len(set(sessions)), 2)
        output = self.cli("session", "resume", IDS[0], "--checked", "--prompt",
                          "Read back the two WT-ACCEPTANCE.txt files only. Do not write or use the network.")
        self.assertIn(sessions[0], output)
