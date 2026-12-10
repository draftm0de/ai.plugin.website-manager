"""R27: every public skill loads the operator-language reference. Instruction text only."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class LanguageGateContract(unittest.TestCase):
    def test_all_public_skills_load_language_gate(self):
        for name in ("start", "brief", "design", "setup", "preview", "review", "edit", "publish"):
            text = (ROOT / "skills" / name / "SKILL.md").read_text()
            self.assertIn("../_shared/references/operator-language.md", text)


if __name__ == "__main__":
    unittest.main()
