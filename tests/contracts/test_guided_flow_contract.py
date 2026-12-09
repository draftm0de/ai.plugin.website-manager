"""Text and structure contracts of the guided flow skills (start, brief, design). They prove no conversation behaviour."""

import re
import unittest
from pathlib import Path

from tests.support import style_contract

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
NEW = ("start", "brief", "design")


def text(name):
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


class SkillContractTests(unittest.TestCase):
    def test_frontmatter_name_equals_folder_and_only_the_shared_helper_is_called(self):
        for name in NEW:
            body = text(name)
            self.assertTrue(body.startswith(f"---\nname: {name}\ndescription: "), name)
            for call in re.findall(r'python3 -B "([^"]+)"', body):
                allowed = (
                    ("flow.py", "messages_base.py")
                    if name == "start"
                    else ("flow.py", "gate.py", "messages_base.py")
                    + (("image_assets.py",) if name == "design" else ())
                )  # R35: the writing skills ask the gate
                self.assertIn(
                    call,
                    ["${CLAUDE_SKILL_DIR}/../_shared/scripts/" + script for script in allowed],
                    name,
                )
            expected = ["SKILL.md", "references"] + (
                ["resources"] if name == "design" else []
            )  # R45: the measuring script
            self.assertEqual(sorted(p.name for p in (SKILLS / name).iterdir()), expected, name)

    def test_operator_language_and_shared_style(self):
        for name in NEW:
            style_contract.reads_style(self, name)
            self.assertIn("is never derived from the operator language", text(name), name)

    def test_entry_does_not_promise_single_word_activation(self):
        entry = text("start") + (SKILLS / "start/references/entry.md").read_text(encoding="utf-8")
        self.assertIn("not guaranteed", entry)
        self.assertIn("**not verified**", entry)
        self.assertNotRegex(
            entry.lower(), r"always activat(es|ed) (the skill )?(on|by) (the )?word"
        )

    def test_entry_never_treats_an_existing_project_as_empty_and_status_is_read_only(self):
        body = text("start")
        self.assertIn("`status` writes nothing", body)
        self.assertIn("only `setup.state` = `missing` means", body)

    def test_design_never_writes_into_the_site_and_preference_is_not_approval(self):
        body = text("design") + (SKILLS / "design/references/design.md").read_text(encoding="utf-8")
        self.assertIn("never writes into `sites/<id>/`", body)
        self.assertIn("not an approval", body)

    def test_design_drafts_three_directions_follows_the_rules_and_looks_at_its_pages(self):
        skill = text("design")
        rules = (SKILLS / "design/references/rules.md").read_text(encoding="utf-8")
        for part in (
            "directions-check",
            "direction-choose",
            "knowledge-add",
            "references/rules.md",
            "exactly three",
        ):
            self.assertIn(part, skill)
        self.assertRegex(skill, r"[Aa]sk whether (that|this) holds (generally|for good)")
        for part in ("desktop", "phone width", "screenshot", "no browser", "never claim"):
            self.assertIn(part, rules)

    def test_design_writes_sample_text_chooses_patterns_and_reuses_pictures(self):
        rules = (SKILLS / "design/references/rules.md").read_text(encoding="utf-8")
        for part in (
            "data-sample-text",
            "No invented reviews",
            "Tiles",
            "at least four different patterns",
            "three directions use different patterns",
        ):
            self.assertIn(part, rules)
        self.assertIn(
            "Reuse them", (SKILLS / "design/references/images.md").read_text(encoding="utf-8")
        )

    def test_design_asks_about_liked_pages_and_colours_before_the_directions(self):
        skill = text("design")
        reference = (SKILLS / "design/references/design.md").read_text(encoding="utf-8")
        for part in (
            "pages you basically like",
            "no reason needed",
            "colours-set",
            "two directions take their qualities and one stays free",
        ):
            self.assertIn(part, skill)
        self.assertIn("never texts, pictures, logos", reference)

    def test_navigation_gets_a_submenu_for_a_group_of_subpages_and_implement_keeps_it(self):
        rules = (SKILLS / "design/references/rules.md").read_text(encoding="utf-8")
        for part in (
            "**Submenu.**",
            "overview page",
            "`:focus-within`",
            "Escape or by click is not promised",
            "Phone:",
        ):
            self.assertIn(part, rules)
        reference = (SKILLS / "implement/references/implement.md").read_text(encoding="utf-8")
        for part in ("with its submenu", "kept_in_step", "never write `lang="):
            self.assertIn(part, reference)

    def test_design_says_before_the_approval_that_the_build_rewrites_all_pages(self):
        skill = text("design")
        self.assertIn("rewrites the start page and every page of the page plan", skill)
        self.assertNotIn("replaces the content of the current start page", skill)

    def test_design_gives_an_address_the_person_can_open(self):
        reference = (SKILLS / "design/references/design.md").read_text(encoding="utf-8")
        for part in (
            "is not an address a person can open",
            "full `file://` address",
            "http://127.0.0.1:<port>/index.html",
        ):
            self.assertIn(part, reference)

    def test_design_measures_its_pages_with_the_layout_check(self):
        rules = (SKILLS / "design/references/rules.md").read_text(encoding="utf-8")
        for part in (
            "layout-check.js",
            "headings of cards in one row stand on one line",
            "was not measured",
        ):
            self.assertIn(part, rules)
        self.assertTrue((SKILLS / "design/resources/layout-check.js").is_file())

    def test_implement_keeps_existing_content_and_writes_only_through_the_flow(self):
        skill = text("implement")
        reference = (SKILLS / "implement/references/implement.md").read_text(encoding="utf-8")
        for part in ("implement-apply", "ask before leaving it out", "layout-check.js"):
            self.assertIn(part, skill)
        for part in (
            "Existing content comes first",
            "never fill them",
            "only through `implement-apply`",
        ):
            self.assertIn(part, reference)

    def test_design_asks_before_generating_pictures_and_draws_no_stand_ins(self):
        images = (SKILLS / "design/references/images.md").read_text(encoding="utf-8")
        for part in (
            "explicit yes",
            "own photos",
            "Never draw people",
            "data-demo-image",
            "personal data",
        ):
            self.assertIn(part, images)
        self.assertIn("image_assets.py", text("design"))

    def test_edit_scope_is_unchanged_and_publish_is_untouched(self):
        edit = (SKILLS / "edit/scripts/edit_commands.py").read_text(encoding="utf-8")
        self.assertIn('ALLOWED = ("src/pages/index.astro",)', edit)
        self.assertEqual([p.name for p in (SKILLS / "publish").iterdir()], ["SKILL.md"])
        self.assertIn("publishing is not available", text("publish").lower())
        for name in NEW:
            self.assertNotRegex(
                text(name).lower(), r"publish(ing)? (is|has been) (possible|prepared|done)"
            )


if __name__ == "__main__":
    unittest.main()
