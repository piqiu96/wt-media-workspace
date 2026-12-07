from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "wt-env-up" / "SKILL.md"


class EnvironmentBringUpSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = SKILL.read_text(encoding="utf-8")

    def test_requires_single_fixed_dsn_and_freshness_gate(self) -> None:
        self.assertIn("wt_media_cloud", self.text)
        self.assertIn("Freshness Gate", self.text)
        self.assertIn("bin/control.sh", self.text)

    def test_documents_packaged_desktop_origin_and_login_patterns(self) -> None:
        self.assertIn("get_public_config", self.text)
        self.assertIn("cloud.base_url", self.text)
        self.assertIn("replace_existing: true", self.text)
        self.assertIn("11001", self.text)
        self.assertIn("20010", self.text)


if __name__ == "__main__":
    unittest.main()
