from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "sync_skills.py"


def load_module():
    spec = importlib.util.spec_from_file_location("sync_skills", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load sync_skills.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SyncSkillsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.module = load_module()

    def test_execution_root_resolves_normal_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "wt-media"
            workspace = root / "wt-media-workspace"
            workspace.mkdir(parents=True)
            (root / "wt-media-cloud").mkdir()
            self.assertEqual(self.module.execution_root(workspace), root)

    def test_execution_root_ignores_the_execution_snapshot_location(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "wt-media"
            workspace = root / "wt-media-workspace"
            workspace.mkdir(parents=True)
            (root / "wt-media-cloud").mkdir()
            self.assertFalse((root / ".ai").exists())
            self.assertEqual(self.module.execution_root(workspace), root)

    def test_execution_root_resolves_linked_worktree_to_shared_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "wt-media"
            workspace = root / "wt-media-workspace"
            worktree = workspace / ".worktrees" / "delivery-fix"
            worktree.mkdir(parents=True)
            (root / "wt-media-cloud").mkdir()
            self.assertEqual(self.module.execution_root(worktree), root)

    def test_targets_come_from_the_declared_configuration(self) -> None:
        targets = self.module.TARGETS
        self.assertEqual(sorted(targets), ["agent", "cloud", "desktop", "root", "workspace"])
        self.assertEqual(targets["root"].kind, "distribution")
        self.assertEqual(targets["cloud"].kind, "repository")
        self.assertEqual(targets["workspace"].skills, ("*",))
        self.assertIn("flow-execute", targets["cloud"].skills)
        self.assertIn("flow-debug", targets["cloud"].skills)
        self.assertEqual(self.module.TOOLS, ("codex", "claude", "agents"))

    def test_declared_path_is_anchored_to_the_execution_root(self) -> None:
        root = Path("/tmp/wt-media")
        self.assertEqual(self.module.resolve_target_path("..", root), root)
        self.assertEqual(
            self.module.resolve_target_path("../wt-media-cloud", root),
            root / "wt-media-cloud",
        )

    def test_absolute_declared_path_is_rejected(self) -> None:
        with self.assertRaises(self.module.workspace_config.ConfigError):
            self.module.resolve_target_path("/tmp/elsewhere", Path("/tmp/wt-media"))

    def test_load_targets_reads_repositories_distributions_and_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "repository-map.yaml"
            path.write_text(
                "tools:\n"
                "  - codex\n"
                "repositories:\n"
                "  cloud:\n"
                '    path: "../wt-media-cloud"\n'
                "    skills:\n"
                "      - flow-debug\n"
                "distributions:\n"
                "  root:\n"
                '    path: ".."\n'
                "    skills:\n"
                '      - "*"\n',
                encoding="utf-8",
            )
            targets, tools = self.module.load_targets(path, Path("/tmp/wt-media"))

        self.assertEqual(targets["root"].kind, "distribution")
        self.assertEqual(targets["cloud"].skills, ("flow-debug",))
        self.assertEqual(targets["cloud"].path, Path("/tmp/wt-media/wt-media-cloud"))
        self.assertEqual(tools, ("codex",))

    def test_load_targets_rejects_a_target_without_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "repository-map.yaml"
            path.write_text(
                'tools:\n  - codex\nrepositories:\n  cloud:\n    path: "../wt-media-cloud"\n',
                encoding="utf-8",
            )
            with self.assertRaises(self.module.workspace_config.ConfigError) as caught:
                self.module.load_targets(path, Path("/tmp/wt-media"))
        self.assertIn("declares no skills", str(caught.exception))

    def test_unresolved_target_is_reported_before_writing(self) -> None:
        missing = self.module.Target("cloud", Path("/tmp/absent-repo"), ("flow-debug",))
        present = self.module.Target("root", Path("/tmp"), ("*",))
        self.assertEqual(
            self.module.unresolved_targets([missing, present]),
            ["cloud: target directory does not exist: /tmp/absent-repo"],
        )

    def test_skill_sources_include_nested_supporting_files_and_wildcard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "sample-skill"
            (skill / "references").mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: sample-skill\ndescription: Test.\n---\n", encoding="utf-8")
            (skill / "references" / "guide.md").write_text("# Guide\n", encoding="utf-8")
            (skill / "templates").mkdir()
            (skill / "templates" / "handoff.md").write_text("# Handoff\n", encoding="utf-8")
            sources = self.module.skill_sources(("*",), skills_root=root)

        self.assertEqual(
            sorted(sources),
            ["sample-skill/SKILL.md", "sample-skill/references/guide.md", "sample-skill/templates/handoff.md"],
        )

    def test_sync_copies_supporting_files_prunes_stale_generated_and_detects_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source" / "sample-skill"
            (source / "references").mkdir(parents=True)
            (source / "SKILL.md").write_text("skill\n", encoding="utf-8")
            (source / "references" / "guide.md").write_text("guide\n", encoding="utf-8")
            target = self.module.Target("test", root / "target", ("sample-skill",))
            stale = target.path / ".codex" / "skills" / "old-skill"
            stale.mkdir(parents=True)
            (stale / "SKILL.md").write_text(f"{self.module.GENERATED_MARKER}\nold\n", encoding="utf-8")
            original_root = self.module.SKILLS_ROOT
            try:
                self.module.SKILLS_ROOT = root / "source"
                with self.assertRaises(RuntimeError):
                    self.module.sync_target(target, "codex", prune=False)
                self.module.sync_target(target, "codex", prune=True)
                self.assertFalse(stale.exists())
                target_file = target.path / ".codex" / "skills" / "sample-skill" / "references" / "guide.md"
                self.assertEqual(target_file.read_text(encoding="utf-8"), "guide\n")
                self.assertEqual(self.module.check_target(target, "codex"), [])
                target_file.write_text("drift\n", encoding="utf-8")
                self.assertTrue(any("out of date" in error for error in self.module.check_target(target, "codex")))
            finally:
                self.module.SKILLS_ROOT = original_root


if __name__ == "__main__":
    unittest.main()
