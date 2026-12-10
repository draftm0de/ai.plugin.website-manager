"""A really new project goes to setup; leftovers or a lost website list are reported as contradictory, never set up again. Fictional projects."""

import json
import unittest

from site_common import flowstate

from tests.support import flow_helpers as f
from tests.support import setup_helpers as h
from tests.support.context import CONTEXT

SITE = f.SITE


def status(root):
    return flowstate.derive(CONTEXT, root, SITE)


class NewVersusIncompleteProjectTests(unittest.TestCase):
    def test_a_really_new_project_goes_to_setup(self):
        root = f.project(create=False)
        self.assertEqual(status(root)["next_step"], "setup")
        code, out = f.cli(root, "status")
        self.assertEqual((code, json.loads(out)["next_step"]), (0, "setup"))
        self.assertEqual(h.snapshot(root), {})

    def test_leftover_artifacts_without_a_manifest_are_not_a_new_project(self):
        leftovers = {
            "flow state": lambda r: (r / ".project/sites" / SITE).mkdir(parents=True),
            "site folder": lambda r: (r / "sites" / SITE / "src").mkdir(parents=True),
            "ownership record": lambda r: (
                (r / ".project/specs").mkdir(parents=True),
                (r / ".project/specs/website.managed.json").write_text("{}"),
            ),
            "schema copy only": lambda r: (
                (r / ".project/specs").mkdir(parents=True),
                (r / ".project/specs/website.schema.json").write_text("{}"),
            ),
        }
        for label, create in leftovers.items():
            with self.subTest(label):
                root = f.project(create=False)
                create(root)
                before = h.snapshot(root)
                for site_args in ((), ("--site", SITE)):
                    code, out = f.cli(root, "status", *site_args)
                    data = json.loads(out)
                    self.assertEqual(code, 0, out)
                    self.assertEqual(
                        (data["setup"]["state"], data["next_step"]),
                        ("contradictory", "resolve-setup"),
                        (site_args, data),
                    )
                    self.assertTrue(data["setup"]["problems"])
                self.assertEqual(h.snapshot(root), before)

    def test_manifest_removed_after_setup_is_reported_not_set_up_again(self):
        root = f.project()
        (root / ".project/specs/website.json").unlink()
        before = h.snapshot(root)
        derived = status(root)
        self.assertEqual(
            (derived["setup"]["state"], derived["next_step"]), ("contradictory", "resolve-setup")
        )
        self.assertEqual(h.snapshot(root), before)

    def test_manifest_without_this_site_but_with_its_artifacts_is_contradictory(self):
        root = f.project()
        other = f.project(create=False)
        import static_setup

        static_setup.execute(h.opts("create", "other-site", other), h.FakeRunner())
        (root / ".project/specs/website.json").write_text(
            (other / ".project/specs/website.json").read_text()
        )
        derived = status(root)
        self.assertEqual(
            (derived["setup"]["state"], derived["next_step"]), ("contradictory", "resolve-setup")
        )


if __name__ == "__main__":
    unittest.main()
