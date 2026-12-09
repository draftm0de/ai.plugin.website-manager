"""R17: the shared style, the failure flow and the install rule as text. They show what the texts say, not what a model does."""

import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
STYLE = (SKILLS / "_shared/references/style.md").read_text(encoding="utf-8")
FAILURE = (SKILLS / "_shared/flows/failure.md").read_text(encoding="utf-8")
ALL = sorted(p.parent.name for p in SKILLS.glob("*/SKILL.md"))
WITH_SCRIPTS = [name for name in ALL if name != "publish"]
FALLBACK = 'python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py"'


def text(name):
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


class StyleContract(unittest.TestCase):
    def test_the_style_holds_the_answer_rules_and_no_language_rule(self):
        for needle in (
            "Finish the work yourself",
            "Ask rarely",
            "Not in the default answer",
            "`$website-manager:<skill>`",
        ):
            self.assertIn(needle, STYLE)
        self.assertNotRegex(STYLE, r"(?i)language of the person|answer in the language")

    def test_the_style_asks_for_plain_language_for_people_who_are_no_technicians(self):
        for needle in (
            "The person is no technician",
            "No internal numbers",
            "step list entries and command descriptions in the operator language",
            "Details for technicians only when the person asks",
            "is replaced by one in the operator language",
        ):
            self.assertIn(needle, STYLE)

    def test_the_style_sets_the_informal_address_for_every_answer(self):
        for needle in (
            'address the person with "du", never "Sie"',
            "informal form",
            "every answer, report and question",
        ):
            self.assertIn(needle, STYLE)

    def test_the_style_states_when_an_order_is_enough_and_when_to_ask_first(self):
        for needle in (
            "A concrete order is the approval for exactly the change it names",
            "Ask first and wait for an explicit yes",
            "files the order does not make evident",
            "own content would be lost",
            "commit, push, publishing or installation",
            "Costs are always confirmed",
            "content confirmations of `brief`",
        ):
            self.assertIn(needle, STYLE)

    def test_every_skill_with_scripts_names_the_failure_flow_the_fallback_call_and_its_permission(
        self,
    ):
        for name in WITH_SCRIPTS:
            body = text(name)
            self.assertIn("`../_shared/flows/failure.md`", body, name)
            self.assertIn(
                f"\n{FALLBACK} --skill {name} --message-language <operator language>\n", body, name
            )
            self.assertIn(f"  - 'Bash({FALLBACK} *)'", body.split("\n---", 1)[0], name)
        self.assertIn("Write it unchanged", FAILURE)
        self.assertIn("Never word such a message yourself", FAILURE)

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

    def test_a_description_is_the_same_in_the_skill_and_its_command(self):
        for name in ALL:
            description = re.search(r"(?m)^description: (.*)$", text(name)).group(1)
            command = (ROOT / "commands" / f"{name}.md").read_text(encoding="utf-8")
            quoted = re.search(r"(?m)^description: '(.*)'$", command).group(1).replace("''", "'")
            self.assertEqual(quoted, description, name)

    def test_setup_asks_before_an_install_the_order_does_not_name(self):
        body = text("setup")
        for needle in (
            "## Installation (ask first)",
            "only when the order names the installation",
            "`verify` alone does not name it",
            "Never add `--build` on your own",
        ):
            self.assertIn(needle, body)


if __name__ == "__main__":
    unittest.main()
