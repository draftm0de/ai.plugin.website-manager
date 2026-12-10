"""Contract of the `publish` placeholder (R16, R23): a placeholder with a shared operator preference that says plainly that publishing is not available. Structural
and text checks; they prove that the text and the absence of runtime, but not what a model does with the text."""

import re
import unittest
from pathlib import Path

from tests.support import style_contract

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "publish"
TEXT = (SKILL / "SKILL.md").read_text(encoding="utf-8")
BODY = TEXT.split("---", 2)[2]


class PublishPlaceholder(unittest.TestCase):
    def test_the_skill_is_one_text_file_without_runtime_references_templates_or_workflow_files(
        self,
    ):
        self.assertEqual([p.relative_to(SKILL).as_posix() for p in SKILL.rglob("*")], ["SKILL.md"])
        self.assertEqual(list(ROOT.glob("skills/**/publish*.py")), [])
        self.assertEqual(
            list((ROOT / "skills").rglob("*.yml")) + list((ROOT / "skills").rglob("*.yaml")), []
        )
        self.assertFalse((ROOT / ".github" / "workflows" / "publish.yml").exists())

    def test_frontmatter_has_only_name_and_description_and_no_command_pre_approval(self):
        front = TEXT.split("---")[1]
        self.assertEqual(re.findall(r"(?m)^([\w-]+):", front), ["name", "description"])
        self.assertRegex(front, r"(?m)^name: publish$")
        for word in (
            "allowed-tools",
            "Bash(",
            "python3",
            "test -f",
            "CLAUDE_SKILL_DIR",
            "CLAUDE_PLUGIN_ROOT",
        ):
            self.assertNotIn(word, TEXT, word)

    def test_it_says_plainly_that_publishing_is_not_available_and_never_claims_otherwise(self):
        self.assertIn("publishing is not available", TEXT)
        self.assertIn("Never say a publication is possible, prepared or done", TEXT)
        for claim in (
            "ready to publish",
            "can be published",
            "can publish",
            "is published",
            "was published",
            "has been published",
            "prepared the release",
            "release is prepared",
            "deployed successfully",
        ):
            self.assertNotIn(claim, TEXT.lower(), claim)

    def test_it_names_the_missing_parts_in_general_terms(self):
        low = TEXT.lower()
        for part in (
            "central reusable workflow",
            "server-side deployment protocol",
            "workflow call",
        ):
            self.assertIn(part, low, part)

    def test_it_points_to_review_for_local_quality_checks_and_says_that_is_no_publishing_check(
        self,
    ):
        self.assertIn("`review` skill", TEXT)
        self.assertIn("That is not a publishing check", TEXT)

    def test_it_refers_to_nothing_planned_or_unavailable_and_invents_nothing(self):
        for word in (
            "PLANNED",
            "planned",
            "contracts/",
            "templates/",
            "publish.md",
            "draftmode.srv",
            "ghcr",
            "TODO",
            "http://",
            "https://",
        ):
            self.assertNotIn(word, TEXT, word)
        self.assertIsNone(re.search(r"\b[0-9a-f]{40}\b", TEXT))  # no SHA
        self.assertIsNone(re.search(r"\b[\w-]+\.ya?ml\b", TEXT))  # no workflow file name

    def test_it_forbids_every_side_effect(self):
        must = (
            "Do not deploy, push, commit, trigger a workflow or query a remote or the network",
            "Except for the shared operator-language gate, do not run any script",
            "Do not invent workflow names, SHAs, hosts, secrets or variables",
            "Do not create a workflow file or any other file except the explicitly selected operator preference",
        )
        for sentence in must:
            self.assertIn(sentence, TEXT, sentence)

    def test_the_skill_reads_the_shared_style_after_the_language_rules(self):
        style_contract.reads_style(self, "publish")

    def test_only_shared_operator_gate_is_required(self):
        self.assertEqual(
            re.findall(r"`(\.\./[^`]+)`", TEXT),
            ["../_shared/references/operator-language.md", "../_shared/references/style.md"],
        )
        self.assertTrue((SKILL / "../_shared/references/operator-language.md").is_file())
        self.assertIn("except the explicitly selected operator preference", TEXT)

    def test_no_other_skill_offers_publishing(self):
        for name in ("setup", "preview", "review", "edit"):
            text = (ROOT / "skills" / name / "SKILL.md").read_text()
            self.assertNotRegex(
                text, r"(?i)(can|will|to) (be )?publish(ed)? (a|the|your) (site|website)"
            )
            self.assertNotIn("scripts/publish", text)


class PublishPlaceholderTests(unittest.TestCase):
    def test_publish_stays_a_placeholder(self):
        self.assertEqual([p.name for p in SKILL.iterdir()], ["SKILL.md"])


if __name__ == "__main__":
    unittest.main()
