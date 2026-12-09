"""R42-R44: where drafts live, the three directions before a design, and what is remembered about a website.
Fictional projects; structural behaviour only, no statement about design quality."""

import json
import shutil
import subprocess
import unittest

from messages_base import Failure
from site_common import flowstate
from site_common.project_layout import require_current_layout

from tests.support import flow_helpers as f
from tests.support.context import CONTEXT

SITE = f.SITE


def status(root):
    return flowstate.derive(CONTEXT, root, SITE)


def undecided_project():
    root = f.project()
    flowstate.brief_save(root, SITE, f.brief())
    flowstate.brief_confirm(root, SITE, "Ja, das Briefing passt so.")
    return root


def drafts(root):
    return root / ".drafts" / SITE / "designs"


def write_directions(root, names=("A", "B", "C")):
    folder = drafts(root) / "directions"
    for name in names:
        page = f.page_a() if name != "B" else f.page_b()
        (folder / f"{name}.html").write_text(page + f"<!-- {name} -->", encoding="utf-8")
    return folder


class DraftsPlaceTests(unittest.TestCase):
    def test_drafts_lie_outside_the_knowledge_folder_and_outside_git(self):
        root = f.with_variants()
        self.assertTrue((drafts(root) / "r001" / "A.html").is_file())
        self.assertFalse((root / ".project/sites" / SITE / "design").exists())
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        listed = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain", "-uall"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        self.assertNotIn(".drafts", listed)

    def test_an_existing_ignore_file_of_the_drafts_is_kept(self):
        root = undecided_project()
        (root / ".drafts").mkdir()
        (root / ".drafts/.gitignore").write_text("own\n")
        flowstate.directions_check(CONTEXT, root, SITE)
        self.assertEqual((root / ".drafts/.gitignore").read_text(), "own\n")

    def test_the_earlier_design_folder_stops_and_nothing_is_moved(self):
        root = f.confirmed_project()
        earlier = root / ".project/sites" / SITE / "design" / "r001"
        earlier.mkdir(parents=True)
        (earlier / "A.html").write_text("old")
        with self.assertRaises(Failure) as stop:
            require_current_layout(root)
        self.assertEqual(stop.exception.code, "PROJECT_EARLIER_DESIGNS")
        code, out = f.cli(root, "status", "--site", SITE, "--language", "de")
        self.assertEqual(code, 1, out)
        self.assertEqual((earlier / "A.html").read_text(), "old")
        self.assertFalse((root / ".drafts").exists())

    def test_deleted_drafts_are_not_damage(self):
        root = f.with_variants()
        shutil.rmtree(root / ".drafts")
        derived = status(root)
        self.assertEqual((derived["design"]["state"], derived["next_step"]), ("missing", "design"))
        self.assertEqual(flowstate.design_new(CONTEXT, root, SITE)["revision"], 2)

    def test_an_approval_without_its_drafts_cannot_be_built(self):
        root = f.approved_project()
        shutil.rmtree(root / ".drafts")
        self.assertEqual(status(root)["next_step"], "design")
        with self.assertRaises(Failure) as stop:
            flowstate.implement_start(CONTEXT, root, SITE)
        self.assertEqual(stop.exception.code, "APPROVAL_INVALID")

    def test_a_built_design_stays_finished_without_its_drafts(self):
        root = f.approved_project()
        f.build(root)
        shutil.rmtree(root / ".drafts")
        derived = status(root)
        self.assertEqual(
            (derived["design"]["state"], derived["implementation"]["state"]), ("approved", "done")
        )

    def test_one_missing_file_of_a_present_revision_is_still_damage(self):
        root = f.with_variants()
        (drafts(root) / "r001" / "B.html").unlink()
        self.assertEqual(status(root)["design"]["state"], "damaged")


class DirectionTests(unittest.TestCase):
    def test_no_design_before_a_direction_is_chosen(self):
        root = undecided_project()
        with self.assertRaises(Failure) as stop:
            flowstate.design_new(CONTEXT, root, SITE)
        self.assertEqual(stop.exception.code, "DIRECTION_NEEDED")

    def test_exactly_three_directions_are_checked_and_compared(self):
        root = undecided_project()
        self.assertEqual(flowstate.directions_check(CONTEXT, root, SITE)["state"], "created")
        write_directions(root, names=("A", "B"))
        with self.assertRaises(Failure) as two:
            flowstate.directions_check(CONTEXT, root, SITE)
        self.assertEqual(two.exception.code, "DIRECTIONS_COUNT")
        write_directions(root)
        result = flowstate.directions_check(CONTEXT, root, SITE)
        self.assertEqual((result["state"], result["directions"]), ("checked", ["A", "B", "C"]))
        self.assertIn('src="C.html"', (root / result["comparison"]).read_text())
        self.assertEqual(
            status(root)["design"]["state"], "missing"
        )  # directions are never a revision

    def test_directions_follow_the_prototype_rules_and_differ(self):
        root = undecided_project()
        flowstate.directions_check(CONTEXT, root, SITE)
        folder = write_directions(root)
        (folder / "B.html").write_bytes((folder / "A.html").read_bytes())
        (folder / "C.html").write_text(f.page_a(extra="<script></script>"))
        with self.assertRaises(Failure) as rejected:
            flowstate.directions_check(CONTEXT, root, SITE)
        self.assertEqual(rejected.exception.code, "DESIGN_REJECTED")
        self.assertIn("same file", rejected.exception.facts["detail"])
        self.assertIn("<script>", rejected.exception.facts["detail"])
        self.assertFalse((folder / "index.html").exists())

    def test_the_choice_needs_the_persons_words_and_reaches_the_design(self):
        root = undecided_project()
        with self.assertRaises(Failure):
            flowstate.direction_choose(root, SITE, "Layout von A", "")
        flowstate.direction_choose(
            root,
            SITE,
            "Layout von A, Schrift von C",
            "Nimm das Layout von A mit der Schrift von C.",
        )
        flowstate.plan_set(root, SITE, f.ONE_PAGE, "Eine Seite.")
        self.assertEqual(
            flowstate.design_new(CONTEXT, root, SITE)["direction"], "Layout von A, Schrift von C"
        )


class SampleTextTests(unittest.TestCase):
    def test_directions_and_revisions_say_that_their_texts_are_samples(self):
        root = f.confirmed_project()
        flowstate.design_new(CONTEXT, root, SITE)
        f.write_variants(
            root, 1, a=f.page_a().replace("<p data-sample-text>Beispieltext</p>", ""), names=("A",)
        )
        with self.assertRaises(Failure) as stop:
            flowstate.design_register(CONTEXT.texts, root, SITE, 1)
        self.assertIn("data-sample-text", stop.exception.facts["detail"])
        f.write_variants(root, 1, names=("A",))
        self.assertEqual(
            flowstate.design_register(CONTEXT.texts, root, SITE, 1)["state"], "registered"
        )


class ComparisonPageTests(unittest.TestCase):
    def test_the_comparison_page_speaks_the_operator_language(self):
        german = flowstate.comparison_page(CONTEXT.texts, 1, ["A"], "de")
        english = flowstate.comparison_page(CONTEXT.texts, None, ["A"], "en")
        self.assertIn('lang="de"', german)
        self.assertIn("Entwurfsvergleich", german)
        self.assertIn('lang="en"', english)
        self.assertNotIn("Variante", english)


class ChangedPageTests(unittest.TestCase):
    def test_a_page_changed_after_building_stops_the_flow_but_not_new_drafts(self):
        root = f.approved_project()
        f.build(root)
        page = f.index_path(root)
        page.write_text(page.read_text() + "\n<!-- changed later -->\n")
        changed = page.read_bytes()
        code, out = f.cli(root, "status", "--site", SITE, "--skill", "design")
        report = json.loads(out)
        self.assertEqual(
            (code, report["next_step"], report["page_changed"]), (0, "design", True), out
        )
        self.assertNotIn("message", report)
        code, out = f.cli(root, "status", "--site", SITE, "--skill", "start")
        self.assertEqual(json.loads(out)["code"], "PAGE_CHANGED", out)
        flowstate.direction_choose(root, SITE, "Richtung B", "B bitte.")
        self.assertEqual(flowstate.design_new(CONTEXT, root, SITE)["revision"], 2)
        self.assertEqual(page.read_bytes(), changed)
        # the earlier approval no longer holds: the change by hand is still reported to design (R32)
        code, out = f.cli(root, "status", "--site", SITE, "--skill", "design")
        self.assertTrue(json.loads(out).get("page_changed"), out)


OWN = {
    "name": "Nacht",
    "colors": {"primary": "#1a2b4c", "background": "#faf7f0"},
    "rationale": "ruhig und seriös",
}


HYBRID = {
    "structure": "hybrid",
    "pages": [
        {"path": "/", "title": "Start", "template": "start"},
        {"path": "/ruecken/", "title": "Rücken", "template": "detail"},
        {"path": "/reha/", "title": "Reha", "template": "detail"},
    ],
}


class PagePlanTests(unittest.TestCase):
    def hybrid(self):
        root = f.confirmed_project()
        flowstate.plan_set(root, SITE, HYBRID, "Hybrid mit zwei Unterseiten.")
        flowstate.design_new(CONTEXT, root, SITE)
        folder = f.write_variants(root, 1, names=("A",))
        return root, folder

    def test_no_design_before_the_pages_are_decided(self):
        root = undecided_project()
        flowstate.direction_choose(root, SITE, "Richtung A", "A bitte.")
        with self.assertRaises(Failure) as stop:
            flowstate.design_new(CONTEXT, root, SITE)
        self.assertEqual(stop.exception.code, "PLAN_NEEDED")

    def test_a_plan_must_hold_together_and_needs_the_persons_words(self):
        root = f.confirmed_project()
        start = f.ONE_PAGE["pages"][0]
        for plan in (
            {"structure": "onepage", "pages": HYBRID["pages"]},
            {"structure": "hybrid", "pages": [start]},
            {
                "structure": "multipage",
                "pages": [start, {"path": "x", "title": "X", "template": "detail"}],
            },
            {
                "structure": "multipage",
                "pages": [start, {"path": "/x/", "title": "X", "template": "start"}],
            },
            {"structure": "tree", "pages": [start]},
        ):
            with self.subTest(plan=plan["structure"]), self.assertRaises(Failure) as stop:
                flowstate.plan_set(root, SITE, plan, "ja")
            self.assertEqual(stop.exception.code, "PLAN_INVALID")
        with self.assertRaises(Failure):
            flowstate.plan_set(root, SITE, HYBRID, " ")

    def test_each_kind_of_page_needs_one_template_with_the_same_rules(self):
        root, folder = self.hybrid()
        with self.assertRaises(Failure) as missing:
            flowstate.design_register(CONTEXT.texts, root, SITE, 1)
        self.assertIn("A.detail.html is missing", missing.exception.facts["detail"])
        (folder / "A.detail.html").write_text(f.page_a(extra="<script></script>"))
        with self.assertRaises(Failure) as broken:
            flowstate.design_register(CONTEXT.texts, root, SITE, 1)
        self.assertIn("<script>", broken.exception.facts["detail"])
        (folder / "A.detail.html").write_text(f.page_b())
        flowstate.design_register(CONTEXT.texts, root, SITE, 1)
        self.assertIn('href="A.detail.html"', (folder / "index.html").read_text())

    def test_a_template_is_part_of_the_registered_revision(self):
        root, folder = self.hybrid()
        (folder / "A.detail.html").write_text(f.page_b())
        flowstate.design_register(CONTEXT.texts, root, SITE, 1)
        self.assertEqual(status(root)["design"]["state"], "variants")
        (folder / "A.detail.html").write_text(f.page_b(extra="<p>neu</p>"))
        self.assertEqual(status(root)["design"]["state"], "damaged")


class ColourTests(unittest.TestCase):
    def directions_in_other_colours(self, root):
        flowstate.directions_check(CONTEXT, root, SITE)
        folder = write_directions(root)
        for path in folder.glob("[ABC].html"):
            path.write_text(path.read_text().replace("#2f6f5e", "#1a2b4c"))

    def test_the_saved_colours_hold_unless_the_person_frees_them(self):
        root = undecided_project()
        self.directions_in_other_colours(root)
        for mode in (None, "brief"):
            if mode:
                flowstate.colours_set(root, SITE, mode, "Bitte bei meinen Farben bleiben.")
            with self.subTest(mode=mode), self.assertRaises(Failure) as stop:
                flowstate.directions_check(CONTEXT, root, SITE)
            self.assertIn("primary colour", stop.exception.facts["detail"])
        flowstate.colours_set(root, SITE, "free", "Such passende Farben aus.")
        self.assertEqual(flowstate.directions_check(CONTEXT, root, SITE)["state"], "checked")

    def test_the_colours_of_the_chosen_direction_become_the_confirmed_palette(self):
        root = undecided_project()
        flowstate.colours_set(root, SITE, "free", "Frei wählen.")
        with self.assertRaises(Failure) as stop:
            flowstate.direction_choose(root, SITE, "Richtung B", "B bitte.")
        self.assertEqual(stop.exception.code, "PALETTE_NEEDED")
        self.assertTrue(
            flowstate.direction_choose(root, SITE, "Richtung B", "B bitte.", OWN)["brief_changed"]
        )
        brief = json.loads((root / ".project/sites" / SITE / "brief.json").read_text())
        self.assertEqual(brief["fields"]["palette"]["value"], OWN)
        self.assertEqual(status(root)["brief"]["state"], "confirmed")
        flowstate.plan_set(root, SITE, f.ONE_PAGE, "Eine Seite.")
        self.assertEqual(flowstate.design_new(CONTEXT, root, SITE)["palette"], OWN)

    def test_a_colour_answer_needs_the_persons_words(self):
        root = undecided_project()
        for mode, statement in (("free", " "), ("rainbow", "ja")):
            with self.assertRaises(Failure):
                flowstate.colours_set(root, SITE, mode, statement)
        self.assertFalse((root / ".project/sites" / SITE / "knowledge.json").exists())


class KnowledgeTests(unittest.TestCase):
    def test_a_confirmed_fact_is_kept_and_reported_to_later_work(self):
        root = f.confirmed_project()
        flowstate.knowledge_add(
            root, SITE, "Es gibt kein Team.", "Ja, ich habe grundsätzlich kein Team."
        )
        self.assertEqual(
            flowstate.knowledge_add(root, SITE, "Es gibt kein Team.", "ja")["state"], "unchanged"
        )
        self.assertEqual(
            flowstate.design_new(CONTEXT, root, SITE)["knowledge"], ["Es gibt kein Team."]
        )
        code, out = f.cli(root, "status", "--site", SITE)
        self.assertEqual((code, json.loads(out)["knowledge"]), (0, ["Es gibt kein Team."]), out)
        self.assertEqual(
            flowstate.knowledge_remove(root, SITE, "Es gibt kein Team.", "Doch, jetzt schon.")[
                "facts"
            ],
            [],
        )

    def test_nothing_is_remembered_without_the_persons_words(self):
        root = f.confirmed_project()
        before = (root / ".project/sites" / SITE / "knowledge.json").read_bytes()
        with self.assertRaises(Failure) as stop:
            flowstate.knowledge_add(root, SITE, "Es gibt kein Team.", " ")
        self.assertEqual(stop.exception.code, "STATEMENT_NEEDED")
        self.assertEqual((root / ".project/sites" / SITE / "knowledge.json").read_bytes(), before)

    def test_a_damaged_file_stops_and_is_not_replaced(self):
        root = f.confirmed_project()
        path = root / ".project/sites" / SITE / "knowledge.json"
        path.write_text('{"schema_version": 2}')
        with self.assertRaises(Failure) as stop:
            flowstate.knowledge_add(root, SITE, "x", "ja")
        self.assertEqual(stop.exception.code, "KNOWLEDGE_UNREADABLE")
        self.assertEqual(path.read_text(), '{"schema_version": 2}')


if __name__ == "__main__":
    unittest.main()
