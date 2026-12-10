"""A change the person made to a page survives a newer approval and is reported as a conflict. Fictional projects."""

import unittest

from messages_base import Failure
from site_common import flowstate

from tests.support import flow_helpers as f
from tests.support.context import CONTEXT

SITE = f.SITE


class NewApprovalKeepsHandChangesTests(unittest.TestCase):
    """R32, R33: a change the person made to the start page is never taken over silently by a newer approval."""

    def second_approval(self, root):
        flowstate.direction_choose(root, SITE, "Richtung B", "B bitte.")
        self.assertEqual(flowstate.design_new(CONTEXT, root, SITE)["revision"], 2)
        f.write_variants(root, 2, b=f.page_b(extra="<aside><p>heller</p></aside>"))
        flowstate.design_register(CONTEXT.texts, root, SITE, 2)
        flowstate.design_approve(
            CONTEXT, root, SITE, 2, "B", "Ja, Revision 2 Variante B setzen wir so um."
        )

    def change_by_hand(self, root):
        page = f.index_path(root)
        page.write_text(page.read_text() + "\n<!-- by hand -->\n")
        return page, page.read_bytes()

    def assert_conflict_and_choice(self, root, page, mine):
        with self.assertRaises(Failure) as stop:
            flowstate.implement_start(CONTEXT, root, SITE)
        self.assertEqual(stop.exception.code, "PAGE_CHANGED")
        self.assertEqual(page.read_bytes(), mine, "the page of the person is not overwritten")
        self.assertEqual(
            flowstate.implement_start(CONTEXT, root, SITE, accept_current_page=True)["state"],
            "started",
        )

    def test_a_change_after_the_approval_is_still_a_conflict_after_a_newer_approval(self):
        root = f.approved_project()
        page, mine = self.change_by_hand(root)
        self.second_approval(root)
        self.assert_conflict_and_choice(root, page, mine)

    def test_a_change_after_the_build_is_still_a_conflict_after_a_newer_approval(self):
        root = f.approved_project()
        f.build(root)
        page, mine = self.change_by_hand(root)
        self.second_approval(root)
        self.assert_conflict_and_choice(root, page, mine)

    def test_a_change_to_another_built_page_is_still_a_conflict_after_a_newer_approval(self):
        root = f.approved_project()
        f.build(root, **{"src/pages/extra.astro": "---\n---\n<h1>Extra</h1>\n"})
        page = root / "sites" / SITE / "src/pages/extra.astro"
        page.write_text(page.read_text() + "<!-- by hand -->\n")
        mine = page.read_bytes()
        self.second_approval(root)
        self.assert_conflict_and_choice(root, page, mine)

    def test_an_unchanged_page_starts_after_a_newer_approval_without_a_question(self):
        root = f.approved_project()
        self.second_approval(root)
        self.assertEqual(flowstate.implement_start(CONTEXT, root, SITE)["state"], "started")


if __name__ == "__main__":
    unittest.main()
