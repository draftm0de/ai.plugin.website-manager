"""A repeated `adopt` or `create` checks the site folder again and refuses a damaged one without writing."""

import json
import unittest

import static_setup

from tests.support import setup_helpers as h


def create(root, domain="b.example", **kw):
    return static_setup.execute(h.opts("create", domain, root, **kw), h.FakeRunner())


def adopt(root, domain="adopted.example", **kw):
    return static_setup.execute(h.opts("adopt", domain, root, **kw), h.FakeRunner())


class AdoptRepetitionTests(unittest.TestCase):
    def setUp(self):
        self.root = h.repo()
        self.site = h.make_static_site(self.root)
        self.assertEqual(adopt(self.root)["state"], "adopted")

    def refused(self, *needles, via_plan=False):
        before = h.snapshot(self.root)
        results = [
            static_setup.plan_only(h.opts("adopt", "adopted.example", self.root)),
            adopt(self.root),
        ]
        for result in results:
            self.assertEqual((result["state"], result["exit"]), ("invalid", 1), result)
            text = "\n".join(result["problems"])
            for needle in needles:
                self.assertIn(needle, text)
        self.assertEqual(h.snapshot(self.root), before)
        return results

    def test_valid_identical_repetition_stays_unchanged(self):
        before = h.snapshot(self.root)
        for result in (
            adopt(self.root),
            static_setup.plan_only(h.opts("adopt", "adopted.example", self.root)),
        ):
            self.assertEqual((result["state"], result["exit"]), ("unchanged", 0), result)
        self.assertEqual(h.snapshot(self.root), before)

    def test_deleted_site_folder(self):
        import shutil

        shutil.rmtree(self.site)
        self.refused("sites/adopted.example", "the folder is missing")

    def test_site_path_replaced_by_a_file(self):
        import shutil

        shutil.rmtree(self.site)
        self.site.write_text("not a folder\n")
        self.refused("the folder is missing")

    def test_package_json_removed(self):
        (self.site / "package.json").unlink()
        self.refused("package.json is missing")

    def test_build_script_removed(self):
        (self.site / "package.json").write_text(
            json.dumps({"name": "x", "scripts": {"check": "echo"}})
        )
        self.refused("declares no build command")

    def test_package_json_corrupted(self):
        (self.site / "package.json").write_text("{nope")
        self.refused("package.json is damaged and cannot be read")

    def test_gitignore_of_build_output_removed(self):
        (self.site / ".gitignore").write_text("# nothing\n")
        self.refused("is not excluded by a .gitignore file")

    def test_build_flag_never_runs_after_a_refused_repetition(self):
        (self.site / "package.json").unlink()
        runner = h.NoRun()
        result = static_setup.execute(
            h.opts("adopt", "adopted.example", self.root, build=True), runner
        )
        self.assertEqual(result["state"], "invalid", result)

    def test_created_site_with_deleted_folder_is_refused_too(self):
        import shutil

        create(self.root, "c.example")
        shutil.rmtree(self.root / "sites" / "c.example")
        before = h.snapshot(self.root)
        for result in (
            static_setup.plan_only(
                h.opts("create", "c.example", self.root, site_type="astro-static")
            ),
            create(self.root, "c.example"),
        ):
            self.assertEqual((result["state"], result["exit"]), ("invalid", 1), result)
        self.assertEqual(h.snapshot(self.root), before)


if __name__ == "__main__":
    unittest.main()
