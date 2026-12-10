"""R38: what the browser showed becomes findings only through fixed rules, a check counts only with its data. Fictional snapshots and pages; the fake npm of the other review tests. No browser is run."""

import json
import unittest

import audit_commands as audit
import website_messages
from messages_base import Failure
from site_common import project_layout

from tests.support import review_helpers as h
from tests.support.browser_data import page_data, text, view
from tests.support.context import CONTEXT


class Stored(h.AuditCase):
    def pages(self, body="<h1>Praxis</h1><p>Seit 2010 in Wien</p>"):
        dist = self.site / "dist"
        dist.mkdir(exist_ok=True)
        (dist / "index.html").write_text(f"<html><body>{body}</body></html>")

    def setUp(self):
        super().setUp()
        self.audit()
        self.pages()

    def look(self, screenreader=True, **page):
        return audit.do_browser(
            self.root,
            h.COMPONENT,
            {"pages": [page_data(**page)]},
            screenreader=screenreader,
            now=self.now(1),
        )

    def mine(self):
        return [f for f in self.state()["findings"] if f["family"] == "browser"]

    def test_browser_problems_are_normal_findings_with_status_and_share_the_accessibility_ids(self):
        result = self.look(view=view(unnamed=["button.menu"]))
        self.assertEqual([(f["id"], f["status"]) for f in self.mine()], [("A11Y-001", "proposed")])
        self.assertEqual([f["id"] for f in result["new"]], ["A11Y-001"])
        self.assertEqual(result["checked"]["contrast"], ["/"])
        self.assertEqual(
            (result["not_checked"]["zoom"], result["not_checked"]["keyboard"]), (["/"], ["/"])
        )
        self.decide(["A11Y-001"], "wont-do", reason="absichtlich")
        result = self.look(view=view(unnamed=["button.menu"]))
        self.assertEqual((result["new"], result["open"], result["rejected_count"]), ([], [], 1))

    def test_without_a_request_the_screen_reader_is_neither_checked_nor_ended(self):
        self.look(view=view(unnamed=["button.menu"]))
        result = self.look(False, view=view())
        self.assertEqual((len(self.mine()), result["done"]), (1, []))
        self.assertNotIn("screenreader", result["checked"])
        self.assertNotIn("screenreader", result["not_checked"])

    def test_a_finding_ends_only_when_its_check_of_its_page_was_done_again(self):
        self.look(view=view(unnamed=["button.menu"]), zoomed=view(width=640, scrollWidth=900))
        self.assertEqual(len(self.mine()), 2)
        result = self.look(view=view())  # names looked at again, zoom not
        self.assertEqual([f["criterion"] for f in self.mine()], ["browser.zoom.sideways-scroll"])
        self.assertEqual(len(result["done"]), 1)
        self.look(zoomed=view(width=640, scrollWidth=640))
        self.assertEqual(self.mine(), [])

    def test_a_contrast_finding_does_not_end_while_its_text_cannot_be_measured(self):
        self.look(view=view(texts=[text("rgb(200, 200, 200)")]))
        other = text("rgb(0, 0, 0)", selector="h1")
        result = self.look(view=view(texts=[text("rgb(200, 200, 200)", image=True), other]))
        self.assertEqual((result["done"], len(self.mine())), ([], 1))
        result = self.look(view=view(texts=[text("rgb(0, 0, 0)"), other]))
        self.assertEqual((len(result["done"]), self.mine()), (1, []))

    def test_one_colour_scheme_alone_ends_nothing_and_the_summary_names_the_missing_one(self):
        self.look(view=view(texts=[text("rgb(200, 200, 200)")]))
        result = self.look(False, view=view(texts=[text("rgb(0, 0, 0)")]), schemes=("light",))
        self.assertEqual(
            (result["done"], len(self.mine()), result["half"]["contrast"]), ([], 1, {"/": "light"})
        )
        summary = "\n".join(
            [
                website_messages.browser_summary(
                    CONTEXT.texts, "de", result["checked"], result["found"], result["unmeasured"]
                ),
                *website_messages.browser_unchecked(
                    CONTEXT.texts, "de", result["not_checked"], result["half"], result["unmeasured"]
                ),
            ]
        )
        self.assertIn("Ich konnte deine Seiten nicht im Browser ansehen.", summary)
        self.assertIn("Lesbarkeit: Startseite (nur hell gesehen)", summary)

    def test_a_page_is_called_easy_to_read_only_when_every_text_was_measured(self):
        checked = {"contrast": ["/", "/404"], "keyboard": [], "zoom": []}
        nothing = {"contrast": 0, "keyboard": 0, "zoom": 0}
        summary = website_messages.browser_summary(
            CONTEXT.texts, "de", checked, nothing, ["/404 h1"]
        )
        self.assertIn("- Die Schrift ist gut lesbar (Startseite).", summary)
        self.assertNotIn("Nicht gefunden", summary)
        self.assertEqual(
            website_messages.browser_unchecked(CONTEXT.texts, "de", {}, {}, ["/404 h1"]),
            [
                "ob jede Schrift gut lesbar ist (nicht messbar auf: Seite \u201eNicht gefunden\u201c)"
            ],
        )
        summary = website_messages.browser_summary(
            CONTEXT.texts, "de", dict(checked, contrast=["/404"]), nothing, ["/404 h1"]
        )
        self.assertNotIn("gut lesbar (", summary)
        self.assertNotIn("nicht im Browser ansehen", summary)

    def test_an_audit_alone_neither_ends_browser_findings_nor_counts_the_browser_checks(self):
        self.look(view=view(unnamed=["button.menu"]))
        result = self.audit(minutes=2, hooks={"after_checks": self.pages})
        self.assertEqual(len(self.mine()), 1)
        self.assertEqual(
            (result["pages"], result["browser_checks"], result["on_request"]),
            (["/"], ["contrast", "keyboard", "zoom"], ["screenreader"]),
        )

    def test_a_work_list_with_statements_to_confirm_is_refused_before_any_write(self):
        path = self.state_dir() / "optimize.json"
        state = dict(self.state(), confirmed_claims=["Seit 2010 in Wien"])
        state.pop("checksum", None)
        path.write_text(project_layout.render_optimize(state), encoding="utf-8")
        before = path.read_bytes()
        with self.assertRaises(Failure) as caught:
            self.look(view=view())
        self.assertEqual((caught.exception.code, path.read_bytes()), ("WORKLIST_VERSION", before))

    def test_a_page_that_was_not_built_is_refused(self):
        before = self.stored()
        with self.assertRaises(Failure):
            audit.do_browser(self.root, h.COMPONENT, {"pages": [page_data(view(), url="/nowhere")]})
        self.assertEqual(self.stored(), before)

    def test_command_line(self):
        results = self.tmp / "results.json"
        results.write_text(json.dumps({"pages": [page_data(view())]}))
        code, out = self.cli("browser", "--results", str(results))
        self.assertEqual(
            (code, sorted(json.loads(out)["checked"])), (0, ["contrast", "keyboard", "zoom"]), out
        )
        code, out = self.cli("browser", "--results", str(results), "--screenreader")
        self.assertEqual((code, json.loads(out)["checked"]["screenreader"]), (0, ["/"]), out)
        data = json.loads(self.cli("browser", "--results", str(results), "--language", "de")[1])
        for needle in (
            "/website-manager:review fx.test screenreader",
            "$website-manager:review fx.test screenreader",
            "Cmd+F5",
            "Strg+Windows+Eingabe",
        ):
            self.assertIn(needle, data["hint"])
        self.assertNotIn(
            "hint", json.loads(self.cli("browser", "--results", str(results), "--screenreader")[1])
        )
        self.assertIn("hint", json.loads(self.cli("audit")[1]))
        self.assertIn(
            "**Im Browser angesehen, hell und dunkel**\n- Die Schrift ist gut lesbar (Startseite).",
            data["summary"],
        )
        self.assertIn("Bedienung ohne Maus: Startseite", data["unchecked"])
        results.write_text(
            json.dumps({"pages": [page_data(view(texts=[text("rgb(0, 0, 0)", image=True)]))]})
        )
        data = json.loads(self.cli("browser", "--results", str(results))[1])
        summary = "\n".join([data["summary"], *data["unchecked"]])
        for needle in (
            "I could not look at your pages in the browser.",
            "could not be measured on: home page",
            "readability: home page",
        ):
            self.assertIn(needle, summary)
        results.write_text(json.dumps({"pages": [page_data(view(), url="http://localhost:4321/")]}))
        before = self.stored()
        code, out = self.cli("browser", "--results", str(results))
        self.assertEqual((code, self.stored()), (1, before), out)
        self.assertIn("http://localhost:4321/", out)


if __name__ == "__main__":
    unittest.main()
