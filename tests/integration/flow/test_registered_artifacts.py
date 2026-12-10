"""A registered design artifact that changed or is missing blocks approval and implementation. Fictional projects."""

import json
import unittest

from messages_base import Failure
from site_common import building, flowstate

from tests.support import flow_helpers as f
from tests.support.context import CONTEXT

SITE = f.SITE


def status(root):
    return flowstate.derive(CONTEXT, root, SITE)


def record_path(root):
    return root / ".project/sites" / SITE / "flow.json"


class RegisteredArtifactIntegrityTests(unittest.TestCase):
    def folder(self, root):
        return root / ".drafts" / SITE / "designs/r001"

    def test_changed_or_missing_comparison_page_or_manifest_blocks_everything(self):
        for label, name in (
            ("comparison page", "index.html"),
            ("revision manifest", "manifest.json"),
        ):
            for how in ("changed", "missing"):
                with self.subTest(f"{label} {how}"):
                    root = f.with_variants()
                    path = self.folder(root) / name
                    if how == "changed":
                        path.write_text(path.read_text() + " ")
                    else:
                        path.unlink()
                    derived = status(root)
                    self.assertEqual(
                        (derived["design"]["state"], derived["next_step"]),
                        ("damaged", "report-damaged-state"),
                    )
                    self.assertTrue(
                        any(name in p for p in derived["problems"]), derived["problems"]
                    )
                    with self.assertRaises(Failure):
                        flowstate.design_approve(CONTEXT, root, SITE, 1, "A", "ja")
                    with self.assertRaises(Failure):
                        flowstate.design_register(CONTEXT.texts, root, SITE, 1)

    def test_a_manipulated_comparison_page_after_the_approval_blocks_status_and_implementation(
        self,
    ):
        root = f.approved_project()
        self.assertEqual(status(root)["design"]["state"], "approved")
        page = self.folder(root) / "index.html"
        page.write_text(page.read_text().replace('src="B.html"', 'src="X.html"'))
        derived = status(root)
        self.assertEqual(derived["design"]["state"], "damaged")
        self.assertEqual(derived["next_step"], "report-damaged-state")
        with self.assertRaises(Failure):
            flowstate.implement_start(CONTEXT, root, SITE)

    def test_a_started_implementation_is_blocked_when_a_registered_artifact_changes(self):
        root = f.approved_project()
        flowstate.implement_start(CONTEXT, root, SITE)
        (self.folder(root) / "index.html").unlink()
        derived = status(root)
        self.assertEqual(
            (derived["implementation"]["state"], derived["next_step"]),
            ("blocked", "report-damaged-state"),
        )
        with self.assertRaises(Failure):
            building.finish(CONTEXT, root, SITE)
        record = json.loads(record_path(root).read_text())
        self.assertEqual(record["implementation"]["status"], "started")  # the record is kept


if __name__ == "__main__":
    unittest.main()
