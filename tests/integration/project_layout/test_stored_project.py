"""A website project written by an earlier commit is read unchanged (tests/fixtures/stored_project/README.md).

Every command here is a read-only entry point of the plugin. They run on a throw-away copy; the copy and the stored
fixture must both be byte-identical afterwards. No npm, no network.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ROOT / "skills"
STORED = ROOT / "tests" / "fixtures" / "stored_project"
PROJECT = STORED / "website-project"
CHECKSUMS = STORED / "website-project.sha256"
SITE = "atelier-beispiel"


def tree(folder: Path) -> dict:
    """{relative path: sha256 | 'dir' | 'link'} of everything below folder."""
    result = {}
    for current, dirs, files in os.walk(folder):
        for name in dirs + files:
            path = Path(current) / name
            rel = path.relative_to(folder).as_posix()
            result[rel] = (
                "link"
                if path.is_symlink()
                else "dir"
                if path.is_dir()
                else hashlib.sha256(path.read_bytes()).hexdigest()
            )
    return result


def recorded() -> dict:
    lines = CHECKSUMS.read_text(encoding="utf-8").splitlines()
    return {rel: digest for digest, rel in (line.split("  ", 1) for line in lines)}


def files_of(snapshot: dict) -> dict:
    return {k: v for k, v in snapshot.items() if v != "dir"}


class StoredProjectTests(unittest.TestCase):
    def setUp(self):
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base, True)
        self.root = base / "project"
        shutil.copytree(PROJECT, self.root)
        # `edit preflight` asks for installed dependencies; the folder is ignored output and not part of the fixture.
        (self.root / "sites" / SITE / "node_modules").mkdir()
        for name in ("home", "tmp", "state"):
            (base / name).mkdir()
        self.env = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(base / "home"),
            "TMPDIR": str(base / "tmp"),
            "WEBSITE_MANAGER_STATE_DIR": str(base / "state"),
        }

    def read(self, script, *args):
        done = subprocess.run(
            [sys.executable, "-I", "-B", str(SKILLS / script), *args, "--root", str(self.root)],
            env=self.env,
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(done.returncode, 0, (script, args, done.stdout, done.stderr))
        return json.loads(done.stdout)

    def test_stored_fixture_is_complete_and_unaltered(self):
        self.assertEqual(files_of(tree(PROJECT)), recorded())

    def test_current_code_reads_the_project_and_changes_nothing(self):
        stored, before = tree(PROJECT), tree(self.root)

        self.assertEqual(
            self.read("_shared/scripts/operator_language.py"),
            {"operator_language": "de", "needs_choice": False},
        )

        for skill in (
            "brief",
            "design",
            "preview",
            "edit",
            "review",
        ):  # R35: the gate stays open for such a project
            self.assertEqual(
                self.read("_shared/scripts/gate.py", "atelier", "--skill", skill)["state"],
                "open",
                skill,
            )

        resolved = self.read("_shared/scripts/which_site.py", "atelier")
        self.assertEqual(
            (resolved["site"], resolved["type"], resolved["domain"]),
            (SITE, "astro-static", "atelier-beispiel.example"),
        )
        self.assertEqual(resolved["consistency_unverifiable"], [])

        status = self.read("_shared/scripts/flow.py", "status", "--site", SITE)
        self.assertEqual((status["state"], status["problems"], status["stale"]), ("ok", [], []))
        self.assertEqual(status["setup"]["state"], "complete")
        self.assertEqual(status["brief"]["state"], "confirmed")
        self.assertEqual(status["design"]["state"], "approved")
        self.assertEqual(
            status["design"]["approval"], {"revision": 1, "variant": "B", "stale": False}
        )
        self.assertEqual(status["design"]["feedback_on_latest"], 1)
        self.assertEqual(
            (status["implementation"]["state"], status["next_step"]), ("missing", "implement")
        )

        # parsing the work list includes the byte comparison that rejects a list that "was edited by hand"
        worklist = self.read("review/scripts/audit.py", "show", "--site", SITE)
        self.assertEqual(worklist["last_run"]["status"], "errors")
        decisions = {
            f["id"]: f["status"]
            for section in ("open", "deferred", "rejected")
            for f in worklist[section]
        }
        self.assertEqual(
            decisions,
            {
                "SEO-001": "approved",
                "SEO-002": "wont-do",
                "A11Y-001": "proposed",
                "ED-001": "deferred",
            },
        )
        self.assertEqual([f["attention"] for f in worklist["open"]], [None, None])

        # manifest, schema copy, ownership record and generated files: the identical request finds nothing to do
        plan = self.read(
            "setup/scripts/site_setup.py",
            "plan",
            "create",
            SITE,
            "--type",
            "astro-static",
            "--domain",
            "atelier-beispiel.example",
            "--title",
            "Atelier Beispiel",
            "--alias",
            "atelier",
            "--json",
        )
        self.assertEqual(plan["state"], "unchanged", plan)

        self.assertEqual(self.read("edit/scripts/edit.py", "preflight", SITE)["state"], "ready")

        self.assertEqual(tree(self.root), before)
        self.assertEqual(tree(PROJECT), stored)


if __name__ == "__main__":
    unittest.main()
