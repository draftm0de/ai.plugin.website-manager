"""R35: which skills ask the gate and how their texts say so. Instruction text only; the behaviour is in
tests/integration/shared/test_gate.py. No evidence of model behaviour."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
FLOW = (SKILLS / "_shared" / "flows" / "gate.md").read_text(encoding="utf-8")
WRITING = ("brief", "design", "preview", "edit", "review", "implement")
WITHOUT = ("setup", "start", "publish")
SCRIPT = "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py"


def text(name):
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


class GateContract(unittest.TestCase):
    def test_every_skill_is_either_gated_or_deliberately_not(self):
        self.assertEqual(
            sorted(p.parent.name for p in SKILLS.glob("*/SKILL.md")), sorted(WRITING + WITHOUT)
        )
        for name in WITHOUT:
            self.assertNotIn("gate.py", text(name), name)
            self.assertNotIn("flows/gate.md", text(name), name)

    def test_every_writing_skill_names_the_flow_the_call_with_its_own_name_and_the_permissions(
        self,
    ):
        for name in WRITING:
            body = text(name)
            self.assertIn("`../_shared/flows/gate.md`", body, name)
            self.assertIn(
                f'\npython3 -B "{SCRIPT}" [site] [--cwd <dir>] [--last <site-id>] [--root <dir>] --skill {name} --language <operator language>\n',
                body,
                name,
            )
            self.assertIn(f'`test -f "{SCRIPT}"`', body, name)
            tools = re.findall(r"(?m)^  - '(.+)'$", body.split("\n---", 1)[0])
            self.assertIn(f'Bash(python3 -B "{SCRIPT}" *)', tools, name)
            self.assertIn(f'Bash(test -f "{SCRIPT}")', tools, name)

    def test_the_gate_stands_after_the_operator_language_and_before_the_work(self):
        for name in WRITING:
            body = text(name)
            gate = body.index("\n## Gate\n")
            self.assertLess(body.index("## Operator language"), gate, name)
            self.assertLess(gate, body.index("\n## Steps\n"), name)

    def test_the_flow_stops_a_closed_gate_without_writing(self):
        for needle in ("Exit `1`: the gate is closed", "unchanged and stop", "Write no file"):
            self.assertIn(needle, FLOW)


if __name__ == "__main__":
    unittest.main()
