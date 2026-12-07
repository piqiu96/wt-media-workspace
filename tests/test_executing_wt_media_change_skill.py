from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "flow-execute" / "SKILL.md"


class ExecutingWtMediaChangeSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = SKILL.read_text(encoding="utf-8")

    def test_supports_change_md_and_work_state_handoff(self) -> None:
        self.assertIn("delivery/active/<CHG>/change.md", self.text)
        self.assertIn(".ai/WORK_STATE.md", self.text)
        self.assertIn("config/repository-map.yaml", self.text)

    def test_enforces_contract_provider_consumer_tdd_and_doc_freeze(self) -> None:
        self.assertIn("Contract -> Provider -> Consumer", self.text)
        self.assertIn("Red", self.text)
        self.assertIn("Green", self.text)
        self.assertIn("flow-plan", self.text)
        self.assertIn("flow-walkthrough", self.text)
        self.assertIn("flow-review", self.text)


if __name__ == "__main__":
    unittest.main()
