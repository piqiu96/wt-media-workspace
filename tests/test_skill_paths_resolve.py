"""Check repository-qualified source references in the selected checkouts."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
import io
import re
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from scripts.lib.worktrees import RUNTIME_REPOS, WORKSPACE, repositories
from scripts.verify import verify_skills

ROOT = Path(__file__).resolve().parents[1]
GENERATED = {
    (WORKSPACE, ".ai"),
    (WORKSPACE, ".ai/CURRENT_CONTEXT.md"),
    (WORKSPACE, ".ai/WORK_STATE.md"),
    ("wt-media-agent", ".venv"),
}
TOKEN = re.compile(r"(?:(Cloud|Agent|Desktop|Workspace)\s+(?:的\s*)?)?`([^`\s]+)`")


def default_owner_for(skill: Path) -> str:
    name = skill.parent.name
    for repo in ("cloud", "agent", "desktop"):
        if name.startswith(f"wt-{repo}-"):
            return f"wt-media-{repo}"
    return WORKSPACE


def repository_references(skill: Path, known: set[str], available: set[str]) -> Iterator[tuple[int, str, str]]:
    default = default_owner_for(skill)
    for lineno, line in enumerate(skill.read_text(encoding="utf-8").splitlines(), 1):
        for label, token in TOKEN.findall(line):
            if "/" not in token or any(char in token for char in "<>*?[]:"):
                continue
            first, _, rest = token.partition("/")
            if first in (*RUNTIME_REPOS, WORKSPACE):
                owner, relative = first, rest
            else:
                if not first or first in ("references", "templates"):
                    continue
                if not label and first not in known and default in available:
                    continue
                owner = f"wt-media-{label.lower()}" if label else default
                relative = token
            if (owner, relative.rstrip("/")) not in GENERATED:
                yield lineno, owner, relative


def inspect_paths(skills: Iterable[Path], paths: dict[str, Path]) -> tuple[int, list[str], set[str]]:
    checked = 0
    missing = []
    unavailable = set()
    available = {owner for owner, root in paths.items() if root.is_dir()}
    known = {entry.name for owner in available for entry in paths[owner].iterdir()}
    for skill in skills:
        for line, owner, relative in repository_references(skill, known, available):
            if owner not in available:
                unavailable.add(owner)
                continue
            checked += 1
            if not (paths[owner] / relative).exists():
                missing.append(f"{skill}:{line}: {owner}/{relative}")
    return checked, missing, unavailable


class SkillPathsResolveTests(unittest.TestCase):
    def test_repository_references(self):
        paths = repositories(ROOT)
        skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
        checked, missing, unavailable = inspect_paths(skills, paths)
        self.assertEqual(len(skills), 10)
        self.assertGreaterEqual(checked, 10)
        self.assertEqual(missing, [])

    def test_nonadjacent_mapping_wrong_owner_and_partial_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            workspace = base / "governance"
            cloud = base / "providers" / "cloud"
            (workspace / "config").mkdir(parents=True)
            (cloud / "config").mkdir(parents=True)
            (workspace / "config/repository-map.yaml").write_text(
                "repositories:\n  workspace:\n    path: .\n  cloud:\n    path: ../providers/cloud\n"
                "  agent:\n    path: ../absent\n",
                encoding="utf-8",
            )
            skill = workspace / "skills/flow-test/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text(
                "Cloud `config/shared.toml`\n`wt-media-agent/src/engine.py`\n"
                "`config/<name>.toml` and `config/*.md`\n",
                encoding="utf-8",
            )
            agent_skill = workspace / "skills/wt-agent-local/SKILL.md"
            agent_skill.parent.mkdir(parents=True)
            agent_skill.write_text("`src/agent/platform.py`\n", encoding="utf-8")
            (workspace / "config/shared.toml").touch()
            paths = repositories(workspace)
            self.assertEqual(paths["wt-media-cloud"], cloud)
            self.assertEqual(inspect_paths([agent_skill], paths), (0, [], {"wt-media-agent"}))
            self.assertEqual(
                inspect_paths([skill], paths),
                (1, [f"{skill}:1: wt-media-cloud/config/shared.toml"], {"wt-media-agent"}),
            )
            (cloud / "config/shared.toml").touch()
            self.assertEqual(inspect_paths([skill], paths), (1, [], {"wt-media-agent"}))

    def test_skill_verifier_checks_markdown_and_plain_package_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "skills/sample"
            (package / "references").mkdir(parents=True)
            (package / "templates").mkdir()
            skill = package / "SKILL.md"
            skill.write_text(
                "---\nname: sample\ndescription: Sample\n---\n"
                "Read [guide](references/read%20me.md#use).\n"
                "按需使用 templates/profile.md。\n"
                "Read `references/notes.md`.\n"
                "Patterns: `references/<name>.md`, `templates/*.md`.\n"
                "示例：`templates/demo.md`。\n"
                "```text\nExample: templates/demo.md\n```\n",
                encoding="utf-8",
            )
            files = ["references/read me.md", "templates/profile.md", "references/notes.md"]
            for target in files:
                (package / target).touch()
            with redirect_stdout(io.StringIO()):
                self.assertEqual(verify_skills.main(root), 0)
            for line, target in enumerate(files, 5):
                with self.subTest(target=target):
                    (package / target).unlink()
                    errors = io.StringIO()
                    with redirect_stderr(errors):
                        self.assertEqual(verify_skills.main(root), 1)
                    self.assertIn(f"skills/sample/SKILL.md:{line}: {target}", errors.getvalue())
                    (package / target).touch()


if __name__ == "__main__":
    unittest.main()
