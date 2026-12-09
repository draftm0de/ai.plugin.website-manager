"""R49: what the built pages load from others and store is read from the files and named without judging. Fictional."""

import unittest

import run_report
import thirdparty

from tests.support import review_helpers as h
from tests.support.context import CONTEXT

PAGE = """<!doctype html><link rel="stylesheet" href="https://fonts.googleapis.com/css?family=X">
<link rel="canonical" href="https://other.example/"><a href="https://link.example/">link</a>
<img src="//pictures.example/a.png" srcset="/own.png 1x, https://www.praxis.test/b.png 2x"><img src="/local.png">
<iframe src="https://www.youtube-nocookie.com/embed/1"></iframe>
<script type="application/ld+json">{"@context": "https://schema.org"}</script>
<script>if (document.cookie == "") { document.cookie = "a=1"; } var t = localStorage.getItem("x");</script>
<style>@font-face { src: url(https://cdn.example/f.woff2) } .a { background: url(/own.svg) }</style>"""


class ExternalTests(h.AuditCase):
    def write(self, name, text):
        (self.tmp / "built").mkdir(exist_ok=True)
        (self.tmp / "built" / name).write_text(text)

    def test_what_is_loaded_and_stored_is_found_and_links_and_own_addresses_are_not(self):
        self.write("index.html", PAGE)
        found = thirdparty.scan(self.tmp / "built", "praxis.test")
        self.assertEqual(
            [(x["kind"], x["provider"]) for x in found["loads"]],
            [
                ("font", "Google"),
                ("font", "cdn.example"),
                ("image", "pictures.example"),
                ("video", "YouTube"),
            ],
        )
        self.assertEqual(found["stores"], ["cookies"])
        self.write(
            "app.js",
            'sessionStorage.setItem("a", 1); load("https://www.googletagmanager.com/gtag/js")',
        )
        found = thirdparty.scan(self.tmp / "built", "praxis.test")
        self.assertEqual(found["stores"], ["cookies", "storage"])
        self.assertIn(
            ("statistics", "Google"), [(x["kind"], x["provider"]) for x in found["loads"]]
        )

    def test_a_site_with_nothing_of_it_and_a_missing_build(self):
        self.write(
            "index.html",
            '<p>https://example.org</p><script>var s = localStorage.getItem("x")</script>',
        )
        self.assertEqual(thirdparty.scan(self.tmp / "built"), {"loads": [], "stores": []})
        self.assertEqual(thirdparty.scan(self.tmp / "nowhere"), {"loads": [], "stores": []})

    def test_the_report_names_it_without_judging_and_says_nothing_without_a_build(self):
        self.audit()
        found = {"loads": [{"kind": "map", "provider": "Google"}], "stores": ["storage"]}
        text = run_report.render(
            CONTEXT.texts,
            "de",
            self.state(),
            [{"site": "fx.test", "external": found}],
            None,
            "website-manager",
        )
        for needle in (
            "**Speichern und fremde Anbieter**",
            "- eine Karte von Google",
            "speichert etwas im Browser",
            "(Cookie-Banner). Ob das so ist, habe ich nicht beurteilt.",
            "Was erst beim Benutzen dazukommt",
        ):
            self.assertIn(needle, text)
        text = run_report.render(
            CONTEXT.texts,
            "de",
            self.state(),
            [{"site": "fx.test", "external": {"loads": [], "stores": []}}],
            None,
            "website-manager",
        )
        self.assertIn("Ich habe nichts gefunden, was deine Seite im Browser speichert", text)
        self.assertNotIn("Cookie-Banner", text)
        self.assertNotIn(
            "fremde Anbieter",
            run_report.render(
                CONTEXT.texts, "de", self.state(), [{"site": "fx.test"}], None, "website-manager"
            ),
        )


if __name__ == "__main__":
    unittest.main()
