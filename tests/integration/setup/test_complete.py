"""R40: `setup complete` creates only what is missing of the plugin's own files in a set-up project. Fictional, no npm."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "skills" / "setup" / "scripts" / "site_setup.py"


class CompleteTests(unittest.TestCase):
    def setUp(self):
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base, True)
        self.root = base / "project"
        self.root.mkdir()

    def run_setup(self, *args):
        done = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args, "--root", str(self.root), "--json"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        return done.returncode, json.loads(done.stdout)

    def tree(self):
        return {
            p.relative_to(self.root).as_posix(): p.read_bytes()
            for p in self.root.rglob("*")
            if p.is_file()
        }

    def create(self, *sites):
        for site in sites:
            self.assertEqual(self.run_setup("create", site, "--type", "astro-static")[0], 0)

    def test_nothing_is_written_without_a_website_or_when_nothing_is_missing(self):
        code, result = self.run_setup("complete")
        self.assertEqual((code, result["state"], self.tree()), (0, "unchanged", {}))
        self.create("demo-a")
        before = self.tree()
        code, result = self.run_setup("complete")
        self.assertEqual((code, result["state"], self.tree()), (0, "unchanged", before))

    def test_missing_files_of_every_website_and_the_schema_copy_are_created_and_nothing_else_changes(
        self,
    ):
        self.create("demo-a", "demo-b")
        complete = self.tree()
        for rel in (
            ".project/sites/demo-a/optimize.json",
            ".project/sites/demo-b/optimize.json",
            ".project/specs/website.schema.json",
        ):
            (self.root / rel).unlink()
        shutil.rmtree(self.root / ".project" / "sites")
        (self.root / "sites" / "demo-a" / "src" / "pages" / "index.astro").write_text("mine")
        code, result = self.run_setup("complete")
        self.assertEqual((code, result["state"]), (0, "completed"), result)
        self.assertEqual(
            {c["path"] for c in result["changes"] if c["action"] == "create"},
            {
                ".project/sites/demo-a/optimize.json",
                ".project/sites/demo-b/optimize.json",
                ".project/specs/website.schema.json",
            },
        )
        after = self.tree()
        self.assertEqual(after.pop("sites/demo-a/src/pages/index.astro"), b"mine")
        complete.pop("sites/demo-a/src/pages/index.astro")
        self.assertEqual(after, complete)
        self.assertEqual(self.run_setup("complete")[1]["state"], "unchanged")

    def test_a_plan_adds_nothing_that_is_missing(self):
        self.create("demo-a")
        shutil.rmtree(self.root / ".project" / "sites")
        before = self.tree()
        self.run_setup("plan", "create", "demo-b", "--type", "astro-static")
        self.run_setup("set-domain", "demo-a", "demo-a.example", "--plan")
        self.assertEqual(self.tree(), before)

    def test_an_existing_file_is_kept_even_when_it_is_not_readable_as_a_work_list(self):
        self.create("demo-a")
        path = self.root / ".project" / "sites" / "demo-a" / "optimize.json"
        path.write_text("mine")
        self.assertEqual(self.run_setup("complete")[1]["state"], "unchanged")
        self.assertEqual(path.read_text(), "mine")

    def test_an_invalid_site_list_or_the_earlier_folder_stops_without_writing(self):
        self.create("demo-a")
        shutil.rmtree(self.root / ".project" / "sites")
        (self.root / ".project" / "website").mkdir()
        before = self.tree()
        code, result = self.run_setup("complete")
        self.assertEqual(
            (code, result["state"], result["codes"], self.tree()),
            (1, "invalid", ["PROJECT_EARLIER_FOLDER"], before),
        )
        (self.root / ".project" / "website").rmdir()
        (self.root / ".project" / "specs" / "website.json").write_text("{}")
        before = self.tree()
        self.assertEqual((self.run_setup("complete")[0], self.tree()), (1, before))


if __name__ == "__main__":
    unittest.main()
