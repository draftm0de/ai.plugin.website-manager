"""R45: the measuring script of `design`, run unchanged in node against a small stand-in for a page. Fictional boxes; a real
browser's layout is not covered here."""

import json
import shutil
import subprocess
import unittest

from tests.support import setup_paths as sp

SCRIPT = sp.ROOT / "skills/design/resources/layout-check.js"

STAND_IN = r"""
const spec = JSON.parse(process.argv[1]);
let scrolled = 0;
function element(o) {
  const el = {tagName: o.tag.toUpperCase(), textContent: o.text || o.tag, scrollWidth: o.w || 100, clientWidth: o.w || 100,
    children: (o.children || []).map(element)};
  el.getBoundingClientRect = () => {
    const top = (o.top || 0) - (o.sticky ? 0 : scrolled), height = o.h || 100;
    return {top: top, bottom: top + height, left: o.left || 0, width: o.w || 100, height: height, right: (o.left || 0) + (o.w || 100)};
  };
  el.style = Object.assign({visibility: "visible", display: "block", backgroundColor: "rgba(0, 0, 0, 0)", borderTopWidth: "0px",
    paddingTop: "32px", paddingLeft: "32px", overflowX: "visible"}, o.style || {});
  const all = () => el.children.flatMap((c) => [c, ...c.all()]);
  el.all = all;
  el.querySelectorAll = (selector) => {
    const tags = selector === "body *" ? null : selector.split(",").map((s) => s.trim().toUpperCase());
    return all().filter((c) => !tags || tags.includes(c.tagName));
  };
  el.querySelector = (selector) => el.querySelectorAll(selector)[0] || null;
  return el;
}
const body = element({tag: "body", children: spec.children});
const document = {documentElement: {clientWidth: spec.width, scrollWidth: spec.scroll || spec.width, scrollHeight: spec.long ? 3000 : 800,
  tagName: "HTML", textContent: "page"}, querySelectorAll: (s) => body.querySelectorAll(s), querySelector: (s) => body.querySelector(s)};
const window = {document: document, getComputedStyle: (el) => el.style, innerHeight: 800, scrollY: 0, scrollTo: (x, y) => { scrolled = y; }};
const source = require("fs").readFileSync(process.argv[2], "utf8");
console.log(JSON.stringify(eval(source)));
"""

CARD = {"backgroundColor": "rgb(255, 255, 255)"}


def card(left, heading_top, **style):
    return {
        "tag": "div",
        "left": left,
        "top": 0,
        "w": 300,
        "h": 230,
        "style": dict(CARD, **style),
        "children": [{"tag": "h3", "left": left + 32, "top": heading_top, "w": 200, "h": 30}],
    }


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class LayoutCheckTests(unittest.TestCase):
    def check(self, children, width=1440, scroll=None, long=False):
        done = subprocess.run(
            [
                shutil.which("node"),
                "-e",
                STAND_IN,
                json.dumps({"children": children, "width": width, "scroll": scroll, "long": long}),
                str(SCRIPT),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        return [f["kind"] for f in json.loads(done.stdout)["findings"]]

    def row(self, *cards):
        return [{"tag": "section", "w": 1200, "children": list(cards)}]

    def test_headings_of_cards_in_a_row_must_start_at_the_same_height(self):
        self.assertEqual(
            self.check(self.row(card(0, 80), card(320, 112))), ["headings-not-aligned"]
        )
        self.assertEqual(self.check(self.row(card(0, 32), card(320, 34))), [])

    def test_cards_in_a_row_need_equal_padding(self):
        self.assertEqual(
            self.check(self.row(card(0, 32), card(320, 32, paddingLeft="16px"))),
            ["padding-differs"],
        )

    def test_sideways_scrolling_and_text_outside_the_window_are_found(self):
        found = self.check([{"tag": "p", "left": 300, "w": 200}], width=375, scroll=500)
        self.assertEqual(found, ["sideways-scroll", "text-outside"])

    def test_a_header_with_navigation_stays_when_a_long_page_scrolls(self):
        def header(sticky, height=64):
            return [
                {
                    "tag": "header",
                    "w": 375,
                    "h": height,
                    "sticky": sticky,
                    "children": [{"tag": "nav", "w": 200, "h": 44}],
                }
            ]

        self.assertEqual(self.check(header(False), long=True), ["header-scrolls-away"])
        self.assertEqual(self.check(header(True), long=True), [])
        self.assertEqual(self.check(header(False)), [])
        self.assertEqual(self.check(header(True, 140), width=375, long=True), ["header-too-tall"])

    def test_small_targets_count_only_at_phone_width(self):
        link = [{"tag": "a", "w": 100, "h": 20}]
        self.assertEqual(self.check(link, width=375), ["small-target"])
        self.assertEqual(self.check(link, width=1440), [])


if __name__ == "__main__":
    unittest.main()
