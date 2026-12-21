from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "flow-execute" / "SKILL.md"
GUARDRAILS = ROOT / "skills" / "flow-execute" / "references" / "coding-guardrails.md"


class ExecutingWtMediaChangeSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = SKILL.read_text(encoding="utf-8")
        cls.guardrails = GUARDRAILS.read_text(encoding="utf-8")

    def test_supports_change_md_work_state_and_self_contained_references(self) -> None:
        self.assertIn("change.md", self.text)
        self.assertIn(".ai/WORK_STATE.md", self.text)
        self.assertIn("references/coding-guardrails.md", self.text)
        self.assertIn("AGENT-INDEX.md", self.text)
        self.assertTrue(GUARDRAILS.is_file())

    def test_enforces_contract_order_tiered_verification_and_doc_readonly(self) -> None:
        self.assertIn("Contract -> Provider -> Consumer", self.text)
        self.assertIn("Red", self.text)
        self.assertIn("Green", self.text)
        self.assertIn("DRAFT", self.text)
        self.assertIn("doc-delta", self.text)
        self.assertIn("flow-review", self.text)
        self.assertIn("DELETE LIST", self.guardrails)


if __name__ == "__main__":
    unittest.main()
