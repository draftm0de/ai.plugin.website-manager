"""R38: what the browser showed becomes findings only through fixed rules, a check counts only with its data. Fictional snapshots and pages; the fake npm of the other review tests. No browser is run."""

import json
import unittest

import audit_commands as audit
import browser
import website_messages
from messages_base import Failure
from site_common import project_layout

from tests.support import review_helpers as h
from tests.support.context import CONTEXT


def view(**changes):
    base = {
        "path": "/",
        "scheme": "light",
        "width": 1280,
        "scrollWidth": 1280,
        "texts": [],
        "unnamed": [],
        "hiddenFocusable": [],
        "positiveTabindex": [],
        "focusable": [],
        "overflowing": [],
        "clipped": [],
    }
    return {**base, **changes}


def text(
    color, background="rgb(255, 255, 255)", selector="p.lead", size=16, weight=400, image=False
):
    return {
        "selector": selector,
        "color": color,
        "backgrounds": [background],
        "image": image,
        "size": size,
        "weight": weight,
        "sample": "Hallo",
    }


def page_data(view=None, zoomed=None, tab=None, schemes=("light", "dark"), url="/"):
    """One page entry: the same view and Tab walk in each colour scheme."""
    result = {"url": url}
    if view:
        result["views"] = [
            {"view": {**view, "scheme": s}, **({"tab": tab} if tab else {})} for s in schemes
        ]
    if zoomed:
        result["zoomed"] = zoomed
    return result


def criteria(result):
    return sorted(r["criterion"] for r in result["raw"])


class Rules(unittest.TestCase):
    def judge(self, screenreader=True, **page):
        return browser.evaluate({"pages": [page_data(**page)]}, "x", screenreader)

    def test_contrast_follows_the_wcag_ratio_and_the_large_text_limit(self):
        self.assertAlmostEqual(
            browser.contrast_ratio("rgb(0, 0, 0)", ["rgb(255, 255, 255)"]), 21.0, places=1
        )
        grey = "rgb(119, 119, 119)"  # 4.48:1 on white
        self.assertEqual(
            criteria(self.judge(view=view(texts=[text(grey)]))), ["browser.contrast.low"]
        )
        self.assertEqual(criteria(self.judge(view=view(texts=[text(grey, size=24)]))), [])
        self.assertEqual(criteria(self.judge(view=view(texts=[text("rgb(118, 118, 118)")]))), [])

    def test_half_transparent_layers_are_composed_and_unmeasurable_text_is_named_not_judged(self):
        self.assertAlmostEqual(
            browser.contrast_ratio("rgb(255, 255, 255)", ["rgba(0, 0, 0, 0.5)"]), 3.98, places=1
        )
        result = self.judge(
            view=view(texts=[text("rgb(0, 0, 0)", image=True), text("lab(50 0 0)", selector="h2")])
        )
        self.assertEqual((result["raw"], result["unmeasured"]), ([], ["/ h2", "/ p.lead"]))

    def test_oklab_and_oklch_colours_are_measured(self):
        self.assertAlmostEqual(
            browser.contrast_ratio("oklab(0 0 0)", ["oklab(1 0 0)"]), 21.0, places=1
        )
        self.assertAlmostEqual(
            browser.contrast_ratio("oklch(0.627955 0.257683 29.2339)", ["rgb(255, 255, 255)"]),
            4.0,
            places=1,
        )  # red
        self.assertEqual(
            criteria(self.judge(view=view(texts=[text("oklab(0.85 0 0)")]))),
            ["browser.contrast.low"],
        )

    def test_the_toolbar_of_the_preview_is_not_part_of_the_website(self):
        bar = "astro-dev-toolbar"
        page = view(
            texts=[text("rgb(200, 200, 200)", selector=bar)],
            unnamed=[bar],
            focusable=["a.one", bar],
            overflowing=[bar],
            clipped=["div > " + bar],
        )
        result = self.judge(
            view=page,
            zoomed=view(width=640, scrollWidth=640, clipped=[bar]),
            tab={
                "complete": True,
                "steps": [
                    {"selector": "a.one", "visible": True},
                    {"selector": bar, "visible": False},
                ],
            },
        )
        self.assertEqual(result["raw"], [])
        own = self.judge(view=view(unnamed=["button.astro-dev-toolbar-help"]))
        self.assertEqual(criteria(own), ["browser.screenreader.name-missing"])

    def test_contrast_with_no_measurable_text_does_not_count(self):
        result = self.judge(False, view=view(texts=[text("rgb(0, 0, 0)", image=True)]))
        self.assertEqual((result["covered"], result["unmeasured"]), (set(), ["/ p.lead"]))

    def test_contrast_and_keyboard_count_only_when_seen_in_light_and_in_dark(self):
        walk = {"complete": True, "steps": [{"selector": "a.one", "visible": True}]}
        for scheme in ("light", "dark"):
            result = self.judge(False, view=view(focusable=["a.one"]), tab=walk, schemes=(scheme,))
            self.assertEqual(result["covered"], set())
            self.assertEqual(result["half"], {("contrast", "/"): scheme, ("keyboard", "/"): scheme})
        result = self.judge(
            False, view=view(focusable=["a.one"]), tab=walk, schemes=("light", "light")
        )
        self.assertEqual(result["covered"], set())
        result = self.judge(False, view=view(focusable=["a.one"]), tab=walk)
        self.assertEqual(
            (sorted(c for c, _ in result["covered"]), result["half"]),
            (["contrast", "keyboard"], {}),
        )

    def test_a_finding_says_in_which_colour_scheme_it_was_seen(self):
        def pages(light, dark):
            return browser.evaluate(
                {
                    "pages": [
                        {
                            "url": "/",
                            "views": [
                                {"view": view(texts=[light], scheme="light")},
                                {"view": view(texts=[dark], scheme="dark")},
                            ],
                        }
                    ]
                },
                "x",
            )["raw"]

        good, bad = text("rgb(0, 0, 0)"), text("rgb(200, 200, 200)")
        self.assertEqual([r["message"].split(":")[0] for r in pages(good, bad)], ["dark mode"])
        self.assertEqual(
            [r["message"].split(":")[0] for r in pages(bad, bad)], ["light and dark mode"]
        )
        both = pages(bad, text("rgb(210, 210, 210)"))
        self.assertEqual(
            (
                len(both),
                both[0]["message"].startswith("light mode: contrast"),
                "; dark mode: contrast" in both[0]["message"],
            ),
            (1, True, True),
        )

    def test_a_view_that_does_not_say_its_scheme_is_refused(self):
        bad = view()
        del bad["scheme"]
        with self.assertRaises(Failure):
            browser.evaluate({"pages": [{"url": "/", "views": [{"view": bad}]}]}, "x")

    def test_names_zoom_and_keyboard_problems_are_found(self):
        result = self.judge(
            view=view(
                unnamed=["button.menu"],
                hiddenFocusable=["a.x"],
                positiveTabindex=["a.first"],
                focusable=["a.one", "a.two"],
            ),
            zoomed=view(width=640, scrollWidth=900, overflowing=["table"], clipped=["h1"]),
            tab={
                "complete": True,
                "steps": [{"selector": "a.one", "visible": False}, {"selector": None}],
            },
        )
        self.assertEqual(
            criteria(result),
            [
                "browser.keyboard.focus-invisible",
                "browser.keyboard.order-forced",
                "browser.keyboard.unreachable",
                "browser.screenreader.hidden-focusable",
                "browser.screenreader.name-missing",
                "browser.zoom.sideways-scroll",
                "browser.zoom.text-clipped",
            ],
        )
        self.assertEqual(
            {check for check, _ in result["covered"]}, set(browser.CHECKS + browser.ON_REQUEST)
        )

    def test_a_check_without_its_data_does_not_count(self):
        result = self.judge(
            False,
            view=view(focusable=["a.one"]),
            zoomed=view(width=1280),
            tab={"complete": False, "steps": []},
        )
        self.assertEqual(sorted(check for check, _ in result["covered"]), ["contrast"])
        self.assertEqual(self.judge()["covered"], set())

    def test_the_screen_reader_check_is_judged_only_on_request(self):
        page = view(unnamed=["button.menu"])
        result = self.judge(False, view=page)
        self.assertEqual((result["raw"], result["covered"]), ([], {("contrast", "/")}))
        self.assertEqual(criteria(self.judge(view=page)), ["browser.screenreader.name-missing"])

    def test_data_of_another_shape_is_refused(self):
        for bad in (
            {},
            {"pages": [{"url": "x"}]},
            {"pages": [{"url": "/", "views": [{"view": {"texts": 1}}]}]},
            {"pages": [{"url": "/", "view": view()}]},
            [],
        ):
            with self.assertRaises(Failure, msg=repr(bad)):
                browser.evaluate(bad, "x")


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
