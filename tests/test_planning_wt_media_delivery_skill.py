from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "flow-plan" / "SKILL.md"


class PlanningWtMediaDeliverySkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = SKILL.read_text(encoding="utf-8")

    def test_triage_keeps_l0_tasks_out_of_chg(self) -> None:
        self.assertIn("L0", self.text)
        self.assertIn(".ai/WORK_STATE.md", self.text)
        self.assertIn("delivery/active/<CHG>/change.md", self.text)

    def test_enforces_architecture_contract_and_visual_anchor_checks(self) -> None:
        self.assertIn("docs/engineering/architecture/system-architecture.md", self.text)
        self.assertIn("docs/contracts/contract-map.md", self.text)
        self.assertIn("docs/decisions/", self.text)
        self.assertIn("docs/standards/frontend/", self.text)
        self.assertIn("delivery/LEDGER.md", self.text)


if __name__ == "__main__":
    unittest.main()
