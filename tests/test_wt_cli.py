from __future__ import annotations

import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.chg import WTError, verify_merged_dependencies
from scripts.chg.resume import cmd_resume
from scripts.chg.start import cmd_start
from scripts.lib.change_metadata import read_change
from scripts.wt import cmd_test, cmd_verify


class WTCLITests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        outer = Path(temporary.name).resolve()
        self.root = outer / "wt-media-workspace"
        self.cloud = outer / "wt-media-cloud"
        self.agent = outer / "wt-media-agent"
        self.desktop = outer / "wt-media-desktop"
        for path in (self.root, self.cloud, self.agent, self.desktop):
            path.mkdir()
            self.git(path, "init", "-b", "main")
            self.git(path, "config", "user.name", "WT Test")
            self.git(path, "config", "user.email", "wt@example.test")
            if path in {self.root, self.cloud}:
                remote = outer / f"{path.name}.git"
                self.git(path, "init", "--bare", str(remote))
                self.git(path, "remote", "add", "origin", str(remote))
        mapping = self.root / "config" / "repository-map.yaml"
        mapping.parent.mkdir()
        mapping.write_text(
            "schema_version: 1\nrepositories:\n"
            "  workspace:\n    path: ../wt-media-workspace\n"
            "  cloud:\n    path: ../wt-media-cloud\n"
            "  agent:\n    path: ../wt-media-agent\n"
            "  desktop:\n    path: ../wt-media-desktop\n",
            encoding="utf-8",
        )
        (self.cloud / "README.md").write_text("cloud\n", encoding="utf-8")
        self.commit(self.cloud)
        self.git(self.cloud, "push", "origin", "main")

    @staticmethod
    def git(repo: Path, *args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(repo), *args], text=True, capture_output=True, check=True
        )
        return result.stdout.strip()

    def commit(self, repo: Path) -> str:
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-qm", "fixture")
        return self.git(repo, "rev-parse", "HEAD")

    def change(
        self,
        change_id: str = "CHG-20261022-099",
        *,
        depends: str = "[]",
        affected: str = '["wt-media-workspace"]',
        risk: str = "M",
        extra: str = "",
        legacy: bool = False,
    ) -> Path:
        path = self.root / "delivery" / "active" / change_id / "change.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        if legacy:
            path.write_text(
                f"# {change_id}: Test\n\n"
                "- Status: IMPLEMENTING\n"
                "- Milestone: `none`\n"
                "- Affected repositories:\n"
                "  - `wt-media-workspace`\n",
                encoding="utf-8",
            )
            return path
        path.write_text(
            f"---\nid: {change_id}\nparent: none\nstatus: IMPLEMENTING\n"
            f"depends_on: {depends}\naffected_repos: {affected}\nrisk: {risk}\n{extra}---\n"
            f"# {change_id}: Test\n\n## Change\n\nTest.\n\n## Done When\n\nPass.\n",
            encoding="utf-8",
        )
        return path

    def archived_dependency(
        self, merge_commits: str = "", affected: str = '["wt-media-cloud"]'
    ) -> str:
        dep_id = "CHG-20261020-001"
        path = self.root / "delivery" / "completed" / dep_id / "change.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"---\nid: {dep_id}\nparent: none\nstatus: DONE\n"
            f"depends_on: []\naffected_repos: {affected}\nrisk: M\n"
            f"{merge_commits}---\n# {dep_id}: Done\n## Change\nDone.\n## Done When\nPass.\n",
            encoding="utf-8",
        )
        return dep_id

    def test_start_defaults_to_existing_checkout_without_worktree(self) -> None:
        change = read_change(self.change())
        self.commit(self.root)
        self.git(self.root, "push", "origin", "main")
        with patch("scripts.chg.start.prepare_workspace") as prepare:
            with contextlib.redirect_stdout(io.StringIO()):
                cmd_start(change, root=self.root)
        self.assertEqual(self.git(self.root, "branch", "--show-current"), "main")
        self.assertFalse((self.root.parent / ".worktrees").exists())
        prepare.assert_called_once_with(workspace_repo=self.root, change_id=change.change_id)

    def test_start_creates_branch_after_preflight(self) -> None:
        change = read_change(self.change())
        sha = self.commit(self.root)
        self.git(self.root, "push", "origin", "main")
        with patch("scripts.chg.start.prepare_workspace") as prepare:
            with contextlib.redirect_stdout(io.StringIO()):
                cmd_start(change, root=self.root, worktree=True)
        task = self.root.resolve().parent / ".worktrees" / change.change_id / self.root.name
        self.assertEqual(self.git(self.root, "branch", "--show-current"), "main")
        self.assertEqual(self.git(task, "rev-parse", "HEAD"), sha)
        prepare.assert_called_once_with(workspace_repo=task, change_id=change.change_id)

    def test_start_plan_reports_recommended_scenarios(self) -> None:
        change = read_change(self.change())
        self.commit(self.root)
        self.git(self.root, "push", "origin", "main")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            cmd_start(change, plan=True, root=self.root, worktree=True)
        text = output.getvalue()
        self.assertIn("Recommended verification: wt chg verify", text)
        self.assertIn("scenarios: repo", text)
        self.assertFalse((self.root / ".wt").exists())
        self.assertFalse((self.root.parent / ".worktrees").exists())

    def test_legacy_start_skips_main_and_branch_switch(self) -> None:
        change = read_change(self.change(legacy=True))
        self.commit(self.root)
        output = io.StringIO()
        with patch("scripts.chg.start.prepare_workspace") as prepare:
            with contextlib.redirect_stdout(output):
                cmd_start(change, root=self.root)
        self.assertEqual(self.git(self.root, "branch", "--show-current"), "main")
        prepare.assert_called_once()
        self.assertIn("no branch switch", output.getvalue())
        with self.assertRaisesRegex(WTError, "no managed mapping"):
            cmd_verify(change, plan=True, root=self.root)
        with contextlib.redirect_stdout(output):
            cmd_verify(change, plan=True, root=self.root, existing_checkout=True)
        self.assertIn("--existing-checkout", output.getvalue())

    def test_start_rejects_uncommitted_record_before_switch(self) -> None:
        self.commit(self.root)
        self.git(self.root, "push", "origin", "main")
        change = read_change(self.change())
        with self.assertRaisesRegex(WTError, "absent on .*origin/main"):
            cmd_start(change, root=self.root, worktree=True)
        self.assertEqual(self.git(self.root, "branch", "--show-current"), "main")

    def test_dependency_commit_only_on_local_main_blocks(self) -> None:
        self.git(self.cloud, "commit", "--allow-empty", "-qm", "dependency")
        sha = self.git(self.cloud, "rev-parse", "main")
        dep_id = self.archived_dependency(f'merge_commits: {{"wt-media-cloud": "{sha}"}}\n')
        change = read_change(self.change(depends=f'["{dep_id}"]'))
        with self.assertRaisesRegex(WTError, f"{dep_id}: .*{sha}.*wt-media-cloud origin/main"):
            verify_merged_dependencies(change, self.root)

    def test_dependency_commit_on_remote_main_passes_with_stale_local_refs(self) -> None:
        previous = self.git(self.cloud, "rev-parse", "refs/heads/main")
        publisher = self.root.parent / "cloud-publisher"
        remote = self.git(self.cloud, "remote", "get-url", "origin")
        self.git(self.root, "clone", "--branch", "main", remote, str(publisher))
        self.git(publisher, "-c", "user.name=WT Test", "-c", "user.email=wt@example.test",
                 "commit", "--allow-empty", "-qm", "dependency")
        sha = self.git(publisher, "rev-parse", "HEAD")
        self.git(publisher, "push", "origin", "main")
        self.assertEqual(self.git(self.cloud, "rev-parse", "refs/remotes/origin/main"), previous)
        dep_id = self.archived_dependency(f'merge_commits: {{"wt-media-cloud": "{sha}"}}\n')
        change = read_change(self.change(
            depends=f'["{dep_id}"]', affected='["wt-media-workspace", "wt-media-cloud"]',
        ))
        workspace_main = self.commit(self.root)
        self.git(self.root, "push", "origin", "main")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            cmd_start(change, plan=True, root=self.root, worktree=True)
        self.assertIn(f"from {sha}", output.getvalue())
        self.assertEqual(self.git(self.cloud, "rev-parse", "refs/remotes/origin/main"), sha)
        self.assertEqual(self.git(self.cloud, "rev-parse", "refs/heads/main"), previous)
        self.assertEqual(self.git(self.root, "rev-parse", "refs/heads/main"), workspace_main)
        for repo in (self.root, self.cloud):
            self.assertEqual(self.git(repo, "branch", "--show-current"), "main")
            self.assertEqual(self.git(repo, "branch", "--list", f"chg/{change.change_id}"), "")
        self.assertFalse((self.root / ".wt").exists())
        self.assertFalse((self.root.parent / ".worktrees").exists())

    def test_dependent_chg_supplements_archived_repository_commits(self) -> None:
        self.commit(self.root)
        self.git(self.root, "push", "origin", "main")
        workspace_sha = self.git(self.root, "rev-parse", "HEAD")
        cloud_sha = self.git(self.cloud, "rev-parse", "HEAD")
        dep_id = self.archived_dependency(
            f'merge_commits: {{"wt-media-cloud": "{cloud_sha}"}}\n',
            affected='["wt-media-cloud", "wt-media-workspace"]',
        )
        change = read_change(
            self.change(
                depends=f'["{dep_id}"]',
                extra=(
                    'dependency_merge_commits: {"'
                    f'{dep_id}": {{"wt-media-workspace": "{workspace_sha}"}}}}\n'
                ),
            )
        )
        verify_merged_dependencies(change, self.root)

    def test_dependency_without_commit_evidence_blocks(self) -> None:
        dep_id = self.archived_dependency()
        change = read_change(self.change(depends=f'["{dep_id}"]'))
        with self.assertRaisesRegex(WTError, "missing merged commit"):
            verify_merged_dependencies(change, self.root)

    def test_dependency_commit_off_main_blocks(self) -> None:
        self.git(self.cloud, "switch", "-c", "feature")
        (self.cloud / "feature.txt").write_text("feature\n", encoding="utf-8")
        sha = self.commit(self.cloud)
        dep_id = self.archived_dependency(f'merge_commits: {{"wt-media-cloud": "{sha}"}}\n')
        change = read_change(self.change(depends=f'["{dep_id}"]'))
        with self.assertRaisesRegex(WTError, "not merged into"):
            verify_merged_dependencies(change, self.root)

    def test_verify_uses_risk_and_optional_scenario(self) -> None:
        change = read_change(self.change(extra='verify_scenarios: ["real"]\n'))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            cmd_verify(change, plan=True, root=self.root, existing_checkout=True)
        self.assertIn("unittest discover", output.getvalue())
        self.assertIn("verify_delivery_governance.py", output.getvalue())
        self.assertIn("real: use environment-bring-up", output.getvalue())

    def test_risk_l_runs_only_fast(self) -> None:
        change = read_change(self.change(risk="L"))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            cmd_verify(change, plan=True, root=self.root, existing_checkout=True)
        text = output.getvalue()
        self.assertIn("unittest discover", text)
        self.assertNotIn("verify_m1_integration.py", text)
        self.assertNotIn("verify_m0_config.py", text)

    def test_workspace_verify_inherits_python_environment(self) -> None:
        change = read_change(self.change(risk="L"))
        tests = self.root / "tests"
        tests.mkdir()
        (tests / "test_fixture.py").write_text(
            "import os\n"
            "import unittest\n"
            "from pathlib import Path\n\n"
            "class Fixture(unittest.TestCase):\n"
            "    def test_fixture(self):\n"
            "        Path('verify-ran').write_text(os.environ['PYTHONDONTWRITEBYTECODE'])\n",
            encoding="utf-8",
        )
        self.commit(self.root)
        self.git(self.root, "push", "origin", "main")
        existing_checkout = self.root.parent / "existing-workspace"
        self.git(self.root, "worktree", "add", "--detach", str(existing_checkout))
        env = {"PYTHONDONTWRITEBYTECODE": "", "PYTHONPYCACHEPREFIX": ""}
        with patch.dict("os.environ", env), contextlib.redirect_stdout(io.StringIO()):
            with self.subTest(checkout="existing"):
                cmd_verify(change, plan=False, root=existing_checkout, existing_checkout=True)
                self.assertEqual((existing_checkout / "verify-ran").read_text(), "")
            with patch("scripts.chg.start.prepare_workspace"):
                cmd_start(change, root=self.root, worktree=True)
            cmd_verify(change, plan=False, root=self.root)
        task = self.root.parent / ".worktrees" / change.change_id / self.root.name
        self.assertEqual((task / "verify-ran").read_text(), "")

    def test_risk_h_adds_contract_gate_for_runtime_repo(self) -> None:
        change = read_change(self.change(affected='["wt-media-cloud"]', risk="H"))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            cmd_verify(change, plan=True, root=self.root, existing_checkout=True)
        text = output.getvalue()
        self.assertIn("bin/control.sh verify", text)
        self.assertIn("scripts/verify/verify_m0_config.py", text)
        self.assertIn("H risk:", text)

    def test_risk_h_workspace_repo_does_not_duplicate_contract_gate(self) -> None:
        change = read_change(self.change(risk="H"))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            cmd_verify(change, plan=True, root=self.root, existing_checkout=True)
        text = output.getvalue()
        self.assertEqual(text.count("scripts/verify/verify_m0_config.py"), 1)

    def test_workspace_repo_scenario_includes_governance_docs_and_control(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            cmd_test("repo", "wt-media-workspace", True, self.root)
        text = output.getvalue()
        self.assertIn("scripts/verify/verify_delivery_governance.py", text)
        self.assertIn("scripts/verify/verify_m0_config.py", text)
        self.assertIn("scripts/docs/check.py", text)
        self.assertIn("bash scripts/verify/verify-control.sh", text)

    def test_scenario_plan_maps_existing_entries(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            cmd_test("integration", None, True, self.root)
            cmd_test("e2e", None, True, self.root)
        self.assertIn("bin/control.sh verify", output.getvalue())
        self.assertIn("bin/control.sh verify", output.getvalue())

    def test_absent_repository_rejected_with_or_without_plan(self) -> None:
        self.cloud.rename(self.cloud.with_name("relocated-cloud"))
        for plan in (True, False):
            with self.subTest(plan=plan), self.assertRaisesRegex(WTError, "unavailable"):
                cmd_test("fast", "wt-media-cloud", plan, self.root)

    def test_scoped_plan_never_falls_back_to_a_present_main_checkout(self) -> None:
        from scripts.lib.worktrees import repositories

        change = read_change(self.change())
        self.commit(self.root)
        self.git(self.root, "push", "origin", "main")
        with patch("scripts.chg.start.prepare_workspace"), contextlib.redirect_stdout(io.StringIO()):
            cmd_start(change, root=self.root, worktree=True)
        task = repositories(self.root, change.change_id)["wt-media-workspace"]
        for repo in (self.root, task):
            for plan in (True, False):
                with self.assertRaisesRegex(WTError, "unavailable"):
                    cmd_test("fast", "wt-media-cloud", plan, repo, change.change_id)

    def test_resume_reads_checkpoint_and_optional_state(self) -> None:
        change = read_change(self.change())
        checkpoint = change.path.parent / "checkpoint.md"
        checkpoint.write_text("## Current\nAt handoff.\n\n## Next\nRun tests.\n", encoding="utf-8")
        local = self.root / ".ai" / "WORK_STATE.md"
        local.parent.mkdir()
        local.write_text("Local note.\n", encoding="utf-8")
        output = io.StringIO()
        with patch("scripts.chg.resume.prepare_workspace"), contextlib.redirect_stdout(output):
            cmd_resume(change, self.root)
        self.assertIn("At handoff.", output.getvalue())
        self.assertIn("Local note.", output.getvalue())

    def test_resume_reports_main_drift_without_failing(self) -> None:
        change = read_change(self.change(affected='["wt-media-cloud"]'))
        self.git(self.cloud, "switch", "-c", "upstream")
        (self.cloud / "upstream.txt").write_text("upstream\n", encoding="utf-8")
        upstream = self.commit(self.cloud)
        self.git(self.cloud, "switch", "main")
        self.git(self.cloud, "update-ref", "refs/remotes/origin/main", upstream)
        output = io.StringIO()
        with patch("scripts.chg.resume.prepare_workspace"), contextlib.redirect_stdout(output):
            cmd_resume(change, self.root)
        self.assertIn(
            "WARN wt-media-cloud: local main is behind origin/main by 1 commit(s)",
            output.getvalue(),
        )


if __name__ == "__main__":
    unittest.main()
