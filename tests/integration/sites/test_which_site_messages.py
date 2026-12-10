"""Shared runtime (site list, site selection, project files) as a person meets it through the resolver:
exit codes (R7), site selection (R6) and the reason of every stop."""

import json
import subprocess
import sys
import tempfile
import unittest

from tests.support import projects as P
from tests.support.message_output import without_detail

ENTRY = P.SHARED / "scripts" / "which_site.py"


def expected_parts(project):
    """label -> (words of the English cause, words of the German cause); paths and names come from the fixture."""
    specs = project / ".project" / "specs"
    return {
        "no site list": (
            f"no website project is set up here ({specs}/website.json does not exist)",
            "kein Website-Projekt eingerichtet",
        ),
        "site list not JSON": (f"the file {specs}/website.json is damaged", "beschädigt"),
        "schema copy missing": (f"the file {specs}/website.schema.json is missing", "fehlt"),
        "empty site list": ("names no website yet", "noch keine Website nennt"),
        "removed type": (
            "uses the website type astro, which is not supported",
            "den Website-Typ astro",
        ),
        "removed setting": (
            "contains an entry that is not supported",
            "einen Eintrag enthält",
        ),  # the name stands in the request
        "unknown site": (
            "no website matches nope; this project has alpha.example, beta.example",
            "keine Website zu nope passt",
        ),
        "site folder missing": (
            f"the website folder {project}/sites/alpha.example does not exist",
            "nicht existiert",
        ),
        "domain contradiction": (
            f"{project}/sites/alpha.example/astro.config.mjs contradicts the website list for the website alpha.example: "
            "it has the address https://other.example, but no domain is recorded",
            "widerspricht",
        ),
    }


def run(*argv):
    done = subprocess.run(
        [sys.executable, "-B", str(ENTRY), *argv],
        capture_output=True,
        text=True,
        env=P.clean_env(),
        cwd=tempfile.gettempdir(),
    )
    return done.returncode, done.stdout, done.stderr


def broken_projects():
    """(label, project, extra arguments) of every way the shared checks stop."""
    no_list = P.make_project()
    (no_list / ".project" / "specs" / "website.json").unlink()
    not_json = P.make_project()
    (not_json / ".project" / "specs" / "website.json").write_text("{broken")
    no_schema = P.make_project(schema_text=None)
    empty = P.make_project({"version": 2, "components": []}, ())
    old_type = P.make_project(
        {"version": 2, "components": [{**P.component("alpha.example"), "type": "astro"}]}
    )
    removed = P.make_project(
        {"version": 2, "components": [{**P.component("alpha.example"), "serve": {}}]}
    )
    no_folder = P.make_project(P.ONE_SITE, ())
    contradiction = P.make_project(P.ONE_SITE)
    (contradiction / "sites" / "alpha.example" / "astro.config.mjs").write_text(
        "export default { site: 'https://other.example' };\n"
    )
    return [
        ("no site list", no_list, ()),
        ("site list not JSON", not_json, ()),
        ("schema copy missing", no_schema, ()),
        ("empty site list", empty, ()),
        ("removed type", old_type, ()),
        ("removed setting", removed, ()),
        ("unknown site", P.make_project(), ("nope",)),
        ("site folder missing", no_folder, ()),
        ("domain contradiction", contradiction, ()),
    ]


class MessageTests(unittest.TestCase):
    """The finished two-paragraph message on stderr, nothing on stdout (R7)."""

    def test_every_stop_is_one_finished_message_in_both_languages(self):
        for label, project, argv in broken_projects():
            english, german = expected_parts(project)[label]
            code, out, err = run(*argv, "--root", str(project))
            self.assertEqual((code, without_detail(out)), (1, ""), (label, err))
            first, second = err.rstrip("\n").split("\n\n")
            self.assertTrue(
                first.startswith("The review action could not be completed, because "), (label, err)
            )
            self.assertIn(english, first, label)
            self.assertTrue(first.endswith("Nothing was changed."), (label, err))
            self.assertTrue(second.startswith("Please "), (label, err))
            if label == "removed setting":
                self.assertTrue(
                    second.startswith("Please remove serve from that file yourself"), err
                )
            self.assertTrue(
                second.endswith(
                    "Then call /website-manager:review (in Codex: $website-manager:review) again."
                ),
                (label, err),
            )
            code, out, err = run(
                *argv, "--root", str(project), "--language", "de", "--skill", "edit"
            )
            self.assertEqual((code, without_detail(out)), (1, ""), (label, err))
            self.assertTrue(
                err.startswith("Die Aktion edit konnte nicht abgeschlossen werden, weil "),
                (label, err),
            )
            self.assertIn(german, err, label)
            self.assertIn("Es wurde nichts geändert.\n\nBitte ", err, label)

    def test_missing_site_list_points_to_setup_in_both_call_forms(self):
        project = broken_projects()[0][1]
        err = run("--root", str(project))[2]
        self.assertIn(
            "Please call /website-manager:setup (in Codex: $website-manager:setup) first.", err
        )

    def test_a_bad_call_is_a_finished_message_with_exit_1(self):
        code, out, err = run("--nonsense", "--language", "de", "--skill", "edit")
        self.assertEqual((code, out), (1, ""), err)
        self.assertTrue(
            err.startswith(
                "Die Aktion edit konnte nicht abgeschlossen werden, weil der Aufruf unvollständig"
            ),
            err,
        )

    def test_question_is_asked_in_the_operator_language(self):
        code, out, err = run("--root", str(P.make_project()), "--language", "de")
        self.assertEqual((code, json.loads(out)["ask"]), (2, "Welche Website meinst du?"), err)
        code, out, err = run(
            "alpha",
            "--root",
            str(
                P.make_project(
                    {
                        "version": 2,
                        "components": [
                            {**P.component("alpha.example"), "title": "alpha"},
                            {**P.component("alpha.beta.example"), "title": "alpha"},
                        ],
                    },
                    ("alpha.example", "alpha.beta.example"),
                )
            ),
            "--language",
            "de",
        )
        self.assertEqual(code, 2, (out, err))
        self.assertTrue(json.loads(out)["ask"].startswith("alpha passt auf mehrere Websites."), out)

    def test_further_problems_stay_beside_the_message_as_detail(self):
        project = P.make_project(
            {
                "version": 2,
                "components": [{**P.component("alpha.example"), "serve": {}, "extra": 1}],
            }
        )
        code, out, err = run("--root", str(project))
        self.assertEqual((code, len(err.rstrip("\n").split("\n\n"))), (1, 2), err)
        detail = json.loads(out)["detail"]
        self.assertIn("serve", detail)
        self.assertIn("extra", detail)


class ExitCodeTests(unittest.TestCase):
    def test_every_stop_ends_with_exit_1_and_writes_nothing(self):
        for label, project, argv in broken_projects():
            before = P.tree_snapshot(project)
            code, out, err = run(*argv, "--root", str(project))
            self.assertEqual(code, 1, (label, out, err))
            self.assertNotIn("Traceback", out + err, label)
            self.assertEqual(P.tree_snapshot(project), before, label)

    def test_ambiguous_selection_asks_with_exit_2_and_options(self):
        code, out, err = run("--root", str(P.make_project()))
        self.assertEqual(code, 2, (out, err))
        data = json.loads(out)
        self.assertEqual([o["name"] for o in data["options"]], ["alpha.example", "beta.example"])
        self.assertTrue(data["ask"])

    def test_resolved_site_ends_with_exit_0(self):
        code, out, err = run("alpha", "--root", str(P.make_project()))
        self.assertEqual((code, err), (0, ""), out)


if __name__ == "__main__":
    unittest.main()
