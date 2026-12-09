"""R36: the state of a website lives in `.project/sites/<site>/`; setup creates it with an empty optimize file, and the
earlier `.project/website/` stops every entry before anything is read as missing or written. Fictional fixtures, no npm."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ROOT / "skills"
SITE = "demo.example"


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve() / "project"
        self.root.mkdir()
        self.addCleanup(shutil.rmtree, self.root.parent, True)

    def run_script(self, script, *args):
        done = subprocess.run(
            [sys.executable, "-B", str(SKILLS / script), *args, "--root", str(self.root)],
            capture_output=True,
            text=True,
            cwd=self.root,
            timeout=60,
        )
        return done.returncode, done.stdout + done.stderr

    def create(self):
        return self.run_script(
            "setup/scripts/site_setup.py", "create", SITE, "--type", "astro-static", "--json"
        )

    def tree(self):
        return {
            p.relative_to(self.root).as_posix(): p.read_bytes() if p.is_file() else None
            for p in self.root.rglob("*")
        }

    def test_setup_creates_the_state_folder_with_an_empty_optimize_file(self):
        code, out = self.create()
        self.assertEqual(code, 0, out)
        folder = self.root / ".project" / "sites" / SITE
        self.assertEqual([p.name for p in folder.iterdir()], ["optimize.json"])
        document = json.loads((folder / "optimize.json").read_text())
        self.assertEqual(
            (document["site"], document["findings"], document["last_run"]), (SITE, [], None)
        )
        code, out = self.run_script("review/scripts/audit.py", "show", "--site", SITE)
        self.assertEqual(code, 0, out)  # the created file is the current format
        self.assertNotIn(
            "optimize.json", (self.root / ".project" / "specs" / "website.managed.json").read_text()
        )
        code, out = self.create()
        self.assertEqual((code, json.loads(out)["state"]), (0, "unchanged"), out)

    def test_an_existing_optimize_file_is_never_overwritten(self):
        folder = self.root / ".project" / "sites" / SITE
        folder.mkdir(parents=True)
        (folder / "optimize.json").write_text("mine")
        code, out = self.create()
        self.assertEqual(code, 0, out)
        self.assertEqual((folder / "optimize.json").read_text(), "mine")

    def test_the_earlier_folder_stops_every_entry_and_nothing_is_moved_or_written(self):
        code, out = self.create()
        self.assertEqual(code, 0, out)
        earlier = self.root / ".project" / "website" / SITE
        earlier.mkdir(parents=True)
        (earlier / "brief.json").write_text("{}")
        before = self.tree()
        calls = (
            ("_shared/scripts/gate.py", SITE, "--skill", "brief"),
            ("_shared/scripts/which_site.py", SITE),
            ("_shared/scripts/flow.py", "status", "--site", SITE),
            ("review/scripts/audit.py", "show", "--site", SITE),
            ("preview/scripts/control.py", "status", SITE),
            ("setup/scripts/site_setup.py", "create", SITE, "--type", "astro-static", "--json"),
            ("setup/scripts/site_setup.py", "verify", SITE, "--json"),
        )
        for call in calls:
            code, out = self.run_script(*call)
            self.assertEqual(code, 1, (call, out))
            self.assertIn("earlier place for the working files", out, call)
        self.assertEqual(self.tree(), before)

    def test_earlier_reports_stop_nothing(self):
        reports = self.root / ".project" / "reports" / SITE
        reports.mkdir(parents=True)
        (reports / "review.md").write_text("old")
        code, out = self.create()
        self.assertEqual(code, 0, out)
        code, out = self.run_script("_shared/scripts/gate.py", SITE, "--skill", "review")
        self.assertEqual(code, 0, out)
        self.assertEqual((reports / "review.md").read_text(), "old")


if __name__ == "__main__":
    unittest.main()
