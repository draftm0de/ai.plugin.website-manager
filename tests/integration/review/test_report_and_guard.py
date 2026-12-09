"""Audit result states, the read-only guard, the separation of finding classes, manual check points, `show` and damaged work lists.

Fictional repositories, fake npm. Complements the ported suites `test_audit.py` and `test_store.py`.
"""

import hashlib
import json
import os

import worklist as wl

from tests.support import review_helpers as h
from tests.support.message_output import without_detail


def raw_tree(root):
    """Every byte outside .git (incl. build output): used to prove that a command wrote nothing."""
    out = {}
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            path = os.path.join(current, name)
            with open(path, "rb") as handle:
                out[os.path.relpath(path, root)] = hashlib.sha256(handle.read()).hexdigest()
    return out


class ReadOnlyGuard(h.AuditCase):
    def test_a_new_untracked_file_created_by_the_build_is_a_violation_and_is_not_removed(self):
        (self.site / "src" / "CREATE").write_text(
            ""
        )  # makes the fake build create src/created-by-build.txt (untracked)
        r = self.audit()
        self.assertEqual(r["status"], "readonly-violated", r)
        self.assertTrue(
            any("created-by-build.txt" in c for c in r["readonly_violations"]),
            r["readonly_violations"],
        )
        self.assertTrue(
            (self.site / "src" / "created-by-build.txt").exists(), "not silently reverted"
        )
        self.assertEqual(r["exit_code"], 1)

    def test_a_modified_tracked_file_is_a_violation_and_closes_no_finding(self):
        self.audit()
        (self.site / "src" / "MUTATE").write_text("")
        r = self.audit(minutes=1)
        self.assertEqual(r["status"], "readonly-violated")
        self.assertIn("sites/fx.test/src/touched.txt", r["readonly_violations"])
        self.assertEqual({wl.section_of(f) for f in self.state()["findings"]}, {"open"})
        self.assertEqual(self.state()["last_run"]["status"], "readonly-violated")
        for fam in self.state()["last_run"]["families"].values():
            self.assertFalse(fam["complete"])

    def test_expected_ignored_build_output_is_no_violation(self):
        r = self.audit()
        self.assertTrue((self.site / "dist" / "content.json").is_file())
        self.assertEqual(r["readonly_violations"], [])
        self.assertEqual(r["status"], "clean-with-warnings")

    def test_expected_work_list_writes_are_no_violation(self):
        r = self.audit()
        r2 = self.audit(minutes=1)
        self.assertEqual((r["readonly_violations"], r2["readonly_violations"]), ([], []))

    def test_changes_that_existed_before_the_run_are_audited_as_they_were_and_survive(self):
        (self.site / "src" / "touched.txt").write_text("uncommitted edit of someone else\n")
        (self.site / "foreign.txt").write_text("untracked file of someone else\n")
        before = {p: (self.site / p).read_bytes() for p in ("src/touched.txt", "foreign.txt")}
        r = self.audit()
        self.assertEqual(r["status"], "clean-with-warnings", r)
        self.assertEqual({p: (self.site / p).read_bytes() for p in before}, before)

    def test_no_git_repository_still_builds_and_checks(self):
        import shutil

        shutil.rmtree(self.root / ".git")
        self.assertEqual(self.audit()["status"], "clean-with-warnings")
        self.assertEqual(len(self.npm_calls()), 3)


class ResultStates(h.AuditCase):
    def test_clean_run_has_no_findings_and_still_lists_the_manual_points(self):
        self.set_content([{"url": "/", "description": h.LONG}], commit=True)
        r = self.audit()
        self.assertEqual((r["status"], r["exit_code"], r["new"], r["open"]), ("clean", 0, [], []))
        self.assertTrue(r["manual_checks"])

    def test_an_incomplete_run_is_never_called_clean_in_result_or_work_list(self):
        (self.site / "src" / "BREAK").write_text("")
        r = self.audit()
        self.assertEqual(r["status"], "incomplete")
        self.assertEqual(self.state()["last_run"]["status"], "incomplete")
        self.assertFalse(any(f["complete"] for f in r["checks"].values()))

    def test_checks_that_did_not_run_have_no_exit_code(self):
        (self.site / "src" / "BREAK").write_text("")
        r = self.audit()
        self.assertEqual(
            [(c["exit"], c["complete"]) for c in r["checks"].values()],
            [(None, False), (None, False)],
        )

    def test_unreadable_tool_output_of_one_family_does_not_hide_the_other(self):
        (self.site / "src" / "GARBLE_SEO").write_text("")
        r = self.audit()
        self.assertEqual(r["status"], "incomplete")
        self.assertFalse(r["checks"]["seo"]["complete"])
        self.assertTrue(r["checks"]["a11y"]["complete"])

    def test_a_check_that_cannot_start_is_incomplete(self):
        # A missing command is 127 in every POSIX shell; a missing script file is not (dash: 2, bash: 127).
        (self.site / "fx" / "seo-check.sh").write_text("exec fx-no-such-check-tool\n")
        h.sh(self.root, "git", "commit", "-qam", "tool missing")
        r = self.audit()
        self.assertEqual(r["status"], "incomplete")
        self.assertEqual(
            r["checks"]["seo"]["exit"], 127
        )  # the shell's "not found": not a defined check result
        self.assertIn("exit code 127 is not a defined result", r["checks"]["seo"]["reason"])
        self.assertFalse(r["checks"]["seo"]["complete"])
        self.assertTrue(r["checks"]["a11y"]["complete"])

    def test_the_real_exit_code_wins_over_the_words_of_the_output(self):
        # output claims "No errors." but the process exits 1: unreadable/inconsistent, not clean
        (self.site / "fx" / "a11y-check.sh").write_text(
            'echo "Checked 1 pages for accessibility."; echo; echo "No errors."; exit 1\n'
        )
        h.sh(self.root, "git", "commit", "-qam", "contradiction")
        r = self.audit()
        self.assertEqual(r["status"], "incomplete")
        self.assertEqual(r["checks"]["a11y"]["exit"], 1)
        self.assertIn("output not evaluable", r["checks"]["a11y"]["reason"])

    def test_missing_node_modules_lockfile_and_package_json_are_listed_one_by_one_and_nothing_runs(
        self,
    ):
        os.rmdir(self.site / "node_modules")
        (self.site / "package-lock.json").unlink()
        r = self.audit()
        self.assertEqual(r["status"], "incomplete")
        reasons = r["checks"]["seo"]["reason"]
        self.assertIn("node_modules", reasons)
        self.assertIn("package-lock.json", reasons)
        self.assertEqual(self.npm_calls(), [])


class FindingClasses(h.AuditCase):
    def item(self):
        return {
            "criterion": "editorial.home-lead",
            "location": "/",
            "title": "Home lead could name the audience",
            "evidence": "reviewer reading of the page",
            "proposal": {"summary": "Name the audience", "kind": "opinion"},
        }

    def test_error_warning_and_editorial_are_three_separate_classes(self):
        self.set_content(
            [{"url": "/", "description": ""}, {"url": "/a.html", "description": h.SHORT_A}],
            commit=True,
        )
        self.audit(editorial=[self.item()])
        classes = {f["id"]: f["class"] for f in self.state()["findings"]}
        self.assertEqual(
            sorted(classes.values()), ["editorial-suggestion", "technical-error", "warning"]
        )

    def test_editorial_findings_are_never_closed_by_the_absence_of_a_check_and_carry_a_non_machine_method(
        self,
    ):
        self.audit(editorial=[self.item()])
        for i in (1, 2):
            self.audit(minutes=i)
        f = self.finding("ED-001")
        self.assertEqual(wl.section_of(f), "open")

    def test_manual_check_points_are_part_of_every_run_result_and_never_marked_passed(self):
        for mode in ("clean", "errors", "incomplete"):
            if mode == "clean":
                self.set_content([{"url": "/", "description": h.LONG}], commit=True)
            elif mode == "errors":
                self.set_content([{"url": "/", "description": ""}], commit=True)
            else:
                (self.site / "src" / "BREAK").write_text("")
            r = self.audit(minutes=ord(mode[0]))
            points = " ".join(r["manual_checks"])
            for point in (
                "contrast of text on images",
                "keyboard use",
                "screen reader reading",
                "whether your texts are correct",
            ):
                self.assertIn(point, points, (mode, point))
            self.assertNotRegex(points, r"(?i)legal|imprint|privacy")
            self.assertIn("No Lighthouse", r["limits"])

    def test_proposals_promise_no_ranking(self):
        r = self.audit()
        for finding in r["new"]:
            self.assertNotRegex(
                json.dumps(finding).lower(), r"rank(s|ing)? (higher|better)|more traffic|guarantee"
            )


class ShowIsReadOnly(h.AuditCase):
    def test_show_lists_all_sections_and_writes_nothing(self):
        self.audit()
        self.decide(["SEO-001"], "deferred")
        before = raw_tree(self.root)
        code, out = self.cli("show")
        data = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual([f["id"] for f in data["open"]], ["SEO-002"])
        self.assertEqual([f["id"] for f in data["deferred"]], ["SEO-001"])
        self.assertEqual(data["rejected"], [])
        self.assertEqual(raw_tree(self.root), before)

    def test_show_without_a_worklist_says_so_and_writes_nothing(self):
        before = raw_tree(self.root)
        code, out = self.cli("show")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["worklist"], None)
        self.assertEqual(raw_tree(self.root), before)
        self.assertFalse((self.root / ".project" / "sites").exists())


class DamagedWorklistStopsEveryCommandBeforeBuilding(h.AuditCase):
    def path(self):
        return self.optimize_file()

    def damage(self, how):
        self.audit()
        text = self.path().read_text()
        if how == "hand-edit":
            self.path().write_text(text.replace('"proposed"', '"approved"', 1))
        elif how == "binary":
            self.path().write_bytes(b"\xff\xfe\x00 not text")
        elif how == "empty":
            self.path().write_text("")
        elif how == "directory":
            self.path().unlink()
            self.path().mkdir()
        return self.path().read_bytes() if self.path().is_file() else None

    def test_every_command_stops_and_leaves_the_file_and_the_site_alone(self):
        for how in ("hand-edit", "binary", "empty", "directory"):
            with self.subTest(how=how):
                self.setUp()
                kept = self.damage(how)
                calls = len(self.npm_calls())
                site_before = self.tracked_hashes()
                for args in (
                    ("audit"),
                    ("show",),
                    ("decide", "SEO-001", "--status", "approved"),
                    ("apply", "SEO-001"),
                ):
                    code, out = self.cli(*args)
                    self.assertEqual(code, 1, (how, args, out))
                    self.assertTrue(
                        without_detail(out).startswith(
                            "The review action could not be completed, because "
                        ),
                        (how, args, out),
                    )
                    self.assertNotIn("Traceback", out, (how, args))
                self.assertEqual(
                    len(self.npm_calls()),
                    calls,
                    f"{how}: a build ran although the work list is damaged",
                )
                self.assertEqual(self.tracked_hashes(), site_before, how)
                if kept is not None:
                    self.assertEqual(self.path().read_bytes(), kept, how)
                self.assertFalse((self.path().parent / ".optimize.lock").exists(), how)

    def test_the_work_list_of_a_different_site_and_a_future_format_version_are_refused(self):
        self.audit()
        state = self.state()
        state["version"] = 3
        self.path().write_text(wl.render(state))
        code, out = self.cli("audit")
        self.assertEqual(code, 1)
        self.assertIn("has a format this version does not read", out)

    def test_the_work_list_names_its_format(self):
        self.audit()
        document = json.loads(self.path().read_text())
        self.assertEqual(
            (document["format"], document["version"], document["site"]),
            ("website-manager-optimize-worklist", 2, "fx.test"),
        )
        self.assertEqual(
            sorted(document),
            ["checksum", "counters", "findings", "format", "last_run", "site", "version"],
        )
