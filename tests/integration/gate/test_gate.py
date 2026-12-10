"""R35: the gate before the writing skills, run as a skill runs it (`gate.py`, fictional projects). Closed, unsupported and
contradictory states stop with the finished message; no state writes anything."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.support import projects as P

GATE = P.SHARED / "scripts" / "gate.py"
WRITING = ("brief", "design", "preview", "edit", "review")


class GateCase(unittest.TestCase):
    def project(self, manifest=P.ONE_SITE, sites=("alpha.example",), **more):
        root = P.make_project(manifest, sites, **more)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def empty(self):
        root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def ask(self, root, *argv, skill="brief", language="en"):
        """Run the gate and prove that it left the project as it was."""
        before = P.tree_snapshot(root)
        done = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(GATE),
                *argv,
                "--skill",
                skill,
                "--root",
                str(root),
                "--language",
                language,
            ],
            capture_output=True,
            text=True,
            env=P.clean_env(),
            cwd=str(root),
            timeout=60,
        )
        self.assertEqual(P.tree_snapshot(root), before, (argv, skill))
        return done.returncode, done.stdout, done.stderr

    def stopped(self, root, *argv, skill="brief", language="en"):
        code, out, err = self.ask(root, *argv, skill=skill, language=language)
        self.assertEqual(code, 1, (out, err))
        self.assertEqual(len(err.rstrip("\n").split("\n\n")), 2, err)
        return err


class OpenGate(GateCase):
    def test_a_registered_site_is_open_for_every_writing_skill(self):
        root = self.project()
        for skill in WRITING:
            code, out, err = self.ask(root, skill=skill)
            self.assertEqual((code, err), (0, ""), skill)
            answer = json.loads(out)
            del answer["consistency_unverifiable"]
            self.assertEqual(
                answer,
                {
                    "state": "open",
                    "site": "alpha.example",
                    "path": "sites/alpha.example",
                    "reason": "only site",
                    "confirm": False,
                },
                skill,
            )

    def test_an_adopted_folder_without_start_page_or_package_stays_open(self):
        """What a skill needs beyond the registration is checked by that skill; the gate locks no such project out."""
        root = self.project()
        self.assertEqual(list((root / "sites" / "alpha.example").iterdir()), [])
        self.assertEqual(self.ask(root, skill="preview")[0], 0)

    def test_the_site_is_chosen_like_everywhere_else(self):
        root = self.project(P.TWO_SITES, ("alpha.example", "beta.example"))
        code, out, _ = self.ask(root)
        self.assertEqual(code, 2)
        self.assertEqual(
            [o["name"] for o in json.loads(out)["options"]], ["alpha.example", "beta.example"]
        )
        code, out, _ = self.ask(root, "first")
        self.assertEqual((code, json.loads(out)["site"]), (0, "alpha.example"))
        code, out, _ = self.ask(root, "--cwd", str(root / "sites" / "beta.example"))
        self.assertEqual((code, json.loads(out)["site"]), (0, "beta.example"))


class ClosedGate(GateCase):
    def test_a_project_without_setup_points_to_setup_in_both_call_forms(self):
        root = self.empty()
        for skill in WRITING:
            self.assertEqual(
                self.stopped(root, skill=skill),
                f"The {skill} action could not be completed, because no website project is set up here "
                f"({root / '.project/specs/website.json'} does not exist). Nothing was changed.\n\n"
                "Please call /website-manager:setup (in Codex: $website-manager:setup) first. "
                f"Then call /website-manager:{skill} (in Codex: $website-manager:{skill}) again.\n",
                skill,
            )
        self.assertEqual(list(root.iterdir()), [])

    def test_the_message_follows_the_operator_language(self):
        err = self.stopped(self.empty(), language="de")
        self.assertIn("Es wurde nichts geändert.", err)
        self.assertIn(
            "Bitte rufe zuerst /website-manager:setup (in Codex: $website-manager:setup) auf.", err
        )

    def test_website_files_without_the_list_are_not_a_new_project(self):
        root = self.empty()
        (root / "sites" / "alpha.example").mkdir(parents=True)
        err = self.stopped(root)
        self.assertIn("is missing although this project already holds website files", err)
        self.assertIn("/website-manager:setup adopt (in Codex: $website-manager:setup adopt)", err)

    def test_a_site_the_project_does_not_have_points_to_setup(self):
        err = self.stopped(self.project(), "gamma.example", skill="design")
        self.assertIn("no website matches gamma.example; this project has alpha.example", err)
        self.assertIn("/website-manager:setup (in Codex: $website-manager:setup)", err)

    def test_a_missing_schema_copy_points_to_setup(self):
        err = self.stopped(self.project(schema_text=None))
        self.assertIn("website.schema.json is missing", err)
        self.assertIn("/website-manager:setup (in Codex: $website-manager:setup)", err)

    def test_a_missing_site_folder_is_closed(self):
        self.assertIn("the website folder", self.stopped(self.project(sites=()), skill="edit"))


class UnsupportedState(GateCase):
    def test_unsupported_formats_are_rejected_with_their_reason(self):
        old = {"version": 1, "components": [P.component("alpha.example")]}
        removed = {"version": 2, "components": [{**P.component("alpha.example"), "type": "astro"}]}
        for manifest, reason in (
            (old, "has a format this version does not read"),
            (removed, "uses the website type astro"),
        ):
            for skill in WRITING:
                self.assertIn(
                    reason, self.stopped(self.project(manifest), skill=skill), (reason, skill)
                )

    def test_a_damaged_list_is_rejected(self):
        root = self.project()
        (root / ".project" / "specs" / "website.json").write_text("{")
        self.assertIn("is damaged and cannot be read", self.stopped(root))

    def test_a_domain_that_contradicts_the_configuration_is_closed(self):
        root = self.project(
            {"version": 2, "components": [P.component("alpha.example", domain="alpha.example")]}
        )
        (root / "sites" / "alpha.example" / "astro.config.mjs").write_text(
            "export default defineConfig({ site: 'https://other.example' });\n"
        )
        self.assertIn("contradicts the website list", self.stopped(root, skill="review"))

    def test_a_call_without_the_skill_is_rejected(self):
        root = self.project()
        done = subprocess.run(
            [sys.executable, "-I", "-B", str(GATE), "--root", str(root)],
            capture_output=True,
            text=True,
            env=P.clean_env(),
            timeout=60,
        )
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertIn("the call is incomplete", done.stderr)


if __name__ == "__main__":
    unittest.main()
