"""R38: the fixed rules that turn a browser snapshot into findings; a check counts only with its data. Fictional snapshots, no browser."""

import unittest

import browser
from messages_base import Failure

from tests.support.browser_data import criteria, page_data, text, view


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


if __name__ == "__main__":
    unittest.main()
