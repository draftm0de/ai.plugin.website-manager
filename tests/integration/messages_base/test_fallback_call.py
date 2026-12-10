"""R7: the fallback call of a skill prints the finished message with both call forms (real script, no model)."""

import subprocess
import sys
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[3] / "skills"
WITH_SCRIPTS = sorted(
    p.parent.name for p in SKILLS.glob("*/SKILL.md") if p.parent.name != "publish"
)


class FallbackCall(unittest.TestCase):
    def test_the_fallback_call_prints_the_finished_message_with_both_call_forms(self):
        for name in WITH_SCRIPTS:
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-I",
                    str(SKILLS / "_shared/scripts/messages_base.py"),
                    "--skill",
                    name,
                    "--message-language",
                    "de",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(
                f"/website-manager:{name} (in Codex: $website-manager:{name})", result.stdout
            )


if __name__ == "__main__":
    unittest.main()
