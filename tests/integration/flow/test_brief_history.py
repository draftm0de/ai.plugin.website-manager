"""The brief and its history are never overwritten or repaired when they are damaged or a write was interrupted. Fictional projects."""

import json
import unittest

from messages_base import Failure
from site_common import flowstate

from tests.support import flow_helpers as f
from tests.support import setup_helpers as h
from tests.support.context import CONTEXT

SITE = f.SITE


def status(root):
    return flowstate.derive(CONTEXT, root, SITE)


class BriefAndHistoryTests(unittest.TestCase):
    def setUp(self):
        self.root = f.project()
        flowstate.brief_save(self.root, SITE, f.brief())
        self.folder = self.root / ".project/sites" / SITE

    def test_damaged_existing_brief_is_diagnosed_and_not_overwritten(self):
        brief_file = self.folder / "brief.json"
        for label, content in (
            ("array", b"[]"),
            ("string", b'"x"'),
            (
                "bad field",
                json.dumps({"schema_version": 1, "revision": 1, "fields": {"purpose": 3}}).encode(),
            ),
            (
                "wrong revision",
                json.dumps({**json.loads(brief_file.read_text()), "revision": 7}).encode(),
            ),
            ("not json", b"{"),
        ):
            with self.subTest(label):
                brief_file.write_bytes(content)
                derived = status(self.root)
                self.assertEqual(derived["brief"]["state"], "damaged")
                self.assertEqual(derived["next_step"], "report-damaged-state")
                snapshot = h.snapshot(self.root)
                with self.assertRaises(Failure):
                    flowstate.brief_save(self.root, SITE, f.brief(tone=f.field("anders")))
                with self.assertRaises(Failure):
                    flowstate.brief_confirm(self.root, SITE, "ja")
                self.assertEqual(h.snapshot(self.root), snapshot)
                self.assertEqual(brief_file.read_bytes(), content)

    def test_missing_brief_file_with_a_recorded_revision_is_not_recreated(self):
        (self.folder / "brief.json").unlink()
        with self.assertRaises(Failure):
            flowstate.brief_save(self.root, SITE, f.brief())
        self.assertFalse((self.folder / "brief.json").exists())

    def test_existing_history_is_never_overwritten_after_an_interrupted_write(self):
        orphan = self.folder / "brief-history/r002.json"
        orphan.write_text("interrupted: foreign content\n")
        before = orphan.read_bytes()
        with self.assertRaises(Failure) as error:
            flowstate.brief_save(self.root, SITE, f.brief(tone=f.field("anders")))
        self.assertIn("never overwritten", error.exception.facts["detail"])
        self.assertEqual(orphan.read_bytes(), before)
        self.assertEqual(
            json.loads((self.folder / "flow.json").read_text())["brief"]["revision"], 1
        )
        self.assertEqual(json.loads((self.folder / "brief.json").read_text())["revision"], 1)

    def test_identical_orphan_history_completes_the_interrupted_save(self):
        candidate = f.brief(tone=f.field("anders"))
        candidate = {**candidate, "revision": 2}
        (self.folder / "brief-history/r002.json").write_bytes(flowstate.dumps(candidate))
        result = flowstate.brief_save(self.root, SITE, f.brief(tone=f.field("anders")))
        self.assertEqual((result["state"], result["revision"]), ("saved", 2))
        self.assertEqual(json.loads((self.folder / "brief.json").read_text())["revision"], 2)

    def test_brief_json_ahead_of_the_record_is_reported_not_repaired(self):
        data = json.loads((self.folder / "brief.json").read_text())
        data["revision"] = 2
        (self.folder / "brief.json").write_bytes(flowstate.dumps(data))
        self.assertEqual(status(self.root)["brief"]["state"], "damaged")
        raw = (self.folder / "brief.json").read_bytes()
        with self.assertRaises(Failure):
            flowstate.brief_save(self.root, SITE, f.brief())
        self.assertEqual((self.folder / "brief.json").read_bytes(), raw)

    def test_orphan_design_manifest_blocks_registration_without_overwriting(self):
        flowstate.brief_confirm(self.root, SITE, "ja")
        flowstate.direction_choose(self.root, SITE, "Richtung A", "A")
        flowstate.plan_set(self.root, SITE, f.ONE_PAGE, "eine Seite")
        flowstate.design_new(CONTEXT, self.root, SITE)
        folder = f.write_variants(self.root, 1)
        (folder / "manifest.json").write_text("orphan\n")
        with self.assertRaises(Failure):
            flowstate.design_register(CONTEXT.texts, self.root, SITE, 1)
        self.assertEqual((folder / "manifest.json").read_text(), "orphan\n")


if __name__ == "__main__":
    unittest.main()
