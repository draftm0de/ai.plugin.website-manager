"""Audit, decisions, bounded apply and recheck, on fictional throw-away repositories with a fake npm (no install, no network).

Ported from the source suite; assertions kept, fixtures fictional. Behaviour evidence only for the fake-driven pipeline."""

import json
import os
import unittest
from unittest import mock

import worklist as wl
from messages_base import Failure

from tests.support import review_helpers as h

GOOD_B = "Metrics for service B: exposes runtime state so monitoring systems can collect it and dashboards can chart it over time."


class FirstAndRepeatedAudit(h.AuditCase):
    def test_first_audit_creates_only_the_work_list_without_touching_the_site(self):
        before = self.tracked_hashes()
        r = self.audit()
        self.assertEqual((r["status"], r["exit_code"]), ("clean-with-warnings", 0))
        self.assertEqual(r["worklist"], ".project/sites/fx.test/optimize.json")
        self.assertEqual([p.name for p in self.state_dir().iterdir()], ["optimize.json"])
        self.assertEqual([f["id"] for f in self.state()["findings"]], ["SEO-001", "SEO-002"])
        self.assertEqual([f["id"] for f in r["new"]], ["SEO-001", "SEO-002"])
        self.assertEqual(self.tracked_hashes(), before)
        status = h.sh(self.root, "git", "status", "--porcelain")
        self.assertEqual([ln for ln in status.splitlines() if ".project/" not in ln], [])
        self.assertNotIn("package-lock", status)
        self.assertEqual(self.npm_calls(), ["run build", "run seo:check", "run a11y:check"])
        for f in self.state()["findings"]:
            self.assertEqual(
                (f["status"], f["class"], f["recorded"]),
                ("proposed", "warning", "2026-11-17T14:44:00+01:00"),
            )

    def test_the_run_result_documents_exit_codes_manual_points_and_limits(self):
        r = self.audit()
        self.assertEqual(
            (r["build_exit"], r["checks"]["seo"]["exit"], r["checks"]["a11y"]["exit"]), (0, 0, 0)
        )
        self.assertIn("contrast of text on images and gradients", r["manual_checks"])
        self.assertIn("No Lighthouse", r["limits"])
        self.assertEqual(r["output"], {})
        self.assertEqual(self.state()["last_run"]["at"], "2026-11-17T14:44:00+01:00")

    def test_repeated_audits_keep_ids_and_capture_date_and_do_not_grow_the_file(self):
        self.audit()
        self.decide(["SEO-001"], "approved")
        self.audit(minutes=1)
        size = len(self.stored())
        for i in range(2, 6):
            r = self.audit(minutes=i)
        self.assertEqual([p.name for p in self.state_dir().iterdir()], ["optimize.json"])
        self.assertEqual(len(self.stored()), size)
        self.assertEqual([f["id"] for f in self.state()["findings"]], ["SEO-001", "SEO-002"])
        self.assertEqual(r["changes"]["unchanged"], ["SEO-001", "SEO-002"])
        self.assertEqual(r["new"], [])
        self.assertEqual([f["id"] for f in r["open"]], ["SEO-001", "SEO-002"])
        self.assertEqual(self.finding("SEO-001")["recorded"], "2026-11-17T14:44:00+01:00")

    def test_decisions_survive_further_runs(self):
        self.audit()
        self.decide(["SEO-001"], "approved")
        self.decide(["SEO-002"], "wont-do", reason="intentional")
        for i in (1, 2):
            r = self.audit(
                minutes=i, proposals={"SEO-002": {"summary": "new idea", "proposed": "x"}}
            )
        a, b = self.finding("SEO-001"), self.finding("SEO-002")
        self.assertEqual((a["status"], b["status"]), ("approved", "wont-do"))
        self.assertEqual(b["reason"], "intentional")
        for dropped in ("proposal", "evidence", "priority"):
            self.assertNotIn(dropped, b)
        self.assertEqual(
            (r["changes"]["rejected"], r["counts"]["rejected"], r["new"]), (["SEO-002"], 1, [])
        )
        self.assertNotIn("SEO-002", [x["id"] for x in r["open"] + r["deferred"]])

    def test_deferred_is_kept_and_wont_do_is_not_reproposed(self):
        self.audit()
        self.decide(["SEO-001"], "deferred")
        self.decide(["SEO-002"], "wont-do")
        r = self.audit(minutes=1)
        s = {f["id"]: f for f in self.state()["findings"]}
        self.assertEqual((s["SEO-001"]["status"], s["SEO-002"]["status"]), ("deferred", "wont-do"))
        self.assertEqual([wl.section_of(s[i]) for i in sorted(s)], ["deferred", "rejected"])
        self.assertEqual(
            ([x["id"] for x in r["deferred"]], r["new"], r["open"]), (["SEO-001"], [], [])
        )

    def test_a_rejected_finding_is_reopened_before_it_can_be_approved(self):
        self.audit(proposals={"seo.description-too-short|/a.html|": self.proposal_for(h.GOOD_A)})
        self.decide(["SEO-001"], "wont-do")
        with self.assertRaises(Failure) as ctx:
            self.decide(["SEO-001"], "approved", change=True)
        self.assertEqual(ctx.exception.code, "DECISION_REOPEN_FIRST")
        self.decide(["SEO-001"], "proposed", change=True)
        self.assertEqual(self.finding("SEO-001")["proposal"]["edits"], [])
        self.audit(minutes=1, proposals={"SEO-001": self.proposal_for(h.GOOD_A)})
        self.assertEqual(self.finding("SEO-001")["proposal"]["proposed"], h.GOOD_A)


class DecisionRules(h.AuditCase):
    def setUp(self):
        super().setUp()
        self.audit()

    def test_same_decision_is_idempotent_and_changes_need_explicit_flag(self):
        self.decide(["SEO-001"], "approved")
        self.assertIn("already approved", self.decide(["SEO-001"], "approved")["messages"][0])
        with self.assertRaises(Failure) as ctx:
            self.decide(["SEO-001"], "deferred")
        self.assertEqual(ctx.exception.code, "DECISION_NEEDS_CHANGE")
        self.assertEqual(self.finding("SEO-001")["status"], "approved")
        self.decide(["SEO-001"], "deferred", change=True, reason="later")
        self.assertEqual(self.finding("SEO-001")["status"], "deferred")
        self.assertEqual(self.finding("SEO-001")["reason"], "later")

    def test_unknown_id_and_unknown_status(self):
        with self.assertRaises(Failure):
            self.decide(["SEO-999"], "approved")
        with self.assertRaises(Failure):
            self.decide(["SEO-001"], "implemented")
        with self.assertRaises(Failure):
            self.decide(["SEO-001"], "verified")
        self.assertEqual(self.finding("SEO-001")["status"], "proposed")

    def test_failed_batch_changes_nothing(self):
        with self.assertRaises(Failure):
            self.decide(["SEO-001", "SEO-999"], "approved")
        self.assertEqual(self.finding("SEO-001")["status"], "proposed")


class ApplyAndRecheck(h.AuditCase):
    def setUp(self):
        super().setUp()
        self.audit(proposals={"seo.description-too-short|/a.html|": self.proposal_for(h.GOOD_A)})

    def test_apply_refuses_unapproved_and_changes_nothing(self):
        before = self.tracked_hashes()
        with self.assertRaises(Failure) as ctx:
            self.apply(["SEO-001"], minutes=1)
        self.assertEqual(ctx.exception.code, "APPLY_NOT_APPROVED")
        self.assertEqual(self.tracked_hashes(), before)

    def test_concurrent_wont_do_before_apply_blocks_the_source_change(self):
        self.decide(["SEO-001"], "approved")
        before = self.tracked_hashes()

        def rival():
            self.decide(["SEO-001"], "wont-do", change=True)

        with self.assertRaises(Failure) as ctx:
            self.apply(["SEO-001"], minutes=2, hooks={"before_apply": rival})
        self.assertEqual(ctx.exception.code, "APPLY_NOT_APPROVED")
        self.assertEqual(self.tracked_hashes(), before)  # no source change from the stale approval
        self.assertEqual(
            self.finding("SEO-001")["status"], "wont-do"
        )  # the rival decision survived
        self.assertEqual(self.npm_calls().count("run build"), 1)  # only the first audit built

    def test_a_decision_during_the_recheck_does_not_keep_a_done_finding(self):
        self.decide(["SEO-001"], "approved")

        def rival():
            return self.decide(["SEO-001"], "wont-do", change=True)

        r = self.apply(["SEO-001"], minutes=2, hooks={"before_commit": rival})
        self.assertEqual(
            r["changes"]["resolved"], ["SEO-001"]
        )  # the change is in the site: nothing is left to decide
        self.assertEqual([f["id"] for f in self.state()["findings"]], ["SEO-002"])

    def test_apply_is_limited_to_the_approved_proposal_and_recheck_closes_it(self):
        self.decide(["SEO-001"], "approved")
        before = self.tracked_hashes()
        r = self.apply(["SEO-001"], minutes=1)
        changed = {k for k in self.tracked_hashes() if self.tracked_hashes()[k] != before[k]}
        self.assertEqual(changed, {"sites/fx.test/src/content.json"})
        data = json.loads((self.site / "src" / "content.json").read_text())
        self.assertEqual(
            [p["description"] for p in data], [h.LONG, h.GOOD_A, h.SHORT_B]
        )  # SEO-002 page untouched
        self.assertEqual((r["status"], r["exit_code"]), ("clean-with-warnings", 0))
        self.assertEqual(r["changes"]["resolved"], ["SEO-001"])
        self.assertEqual(
            [f["id"] for f in self.state()["findings"]], ["SEO-002"]
        )  # done is removed entirely
        self.assertEqual([x["id"] for x in r["done"]], ["SEO-001"])
        self.assertIn("Short one.", r["applied"]["diff"])

    def test_apply_does_not_run_on_other_ids_or_without_a_mechanical_edit(self):
        self.decide(["SEO-001", "SEO-002"], "approved")
        with self.assertRaises(Failure) as ctx:
            self.apply(["SEO-002"], minutes=1)  # approved, but its proposal has no edit
        self.assertEqual(ctx.exception.code, "APPLY_NO_EDIT")
        self.assertEqual(
            json.loads((self.site / "src" / "content.json").read_text())[2]["description"],
            h.SHORT_B,
        )

    def test_changed_proposal_voids_approval_and_apply_refuses(self):
        self.decide(["SEO-001"], "approved")
        r = self.audit(
            minutes=1,
            proposals={
                "SEO-001": self.proposal_for(
                    "Another draft text that is clearly different from the one that was approved earlier, "
                    "and that therefore needs a fresh decision from the owner."
                )
            },
        )
        self.assertEqual(r["changes"]["approval_void"], ["SEO-001"])
        f = self.finding("SEO-001")
        self.assertEqual(f["status"], "proposed")
        self.assertIn("approval void", f["attention"])
        with self.assertRaises(Failure):
            self.apply(["SEO-001"], minutes=2)

    def test_changed_starting_point_voids_approval(self):
        self.decide(["SEO-001"], "approved")
        self.set_content(
            [
                {"url": "/", "description": h.LONG},
                {"url": "/a.html", "description": "Shorter."},
                {"url": "/b.html", "description": h.SHORT_B},
            ],
            commit=True,
        )
        r = self.audit(minutes=1)
        self.assertEqual(r["changes"]["approval_void"], ["SEO-001"])
        self.assertEqual(self.finding("SEO-001")["status"], "proposed")

    def test_failed_edit_target_changes_nothing(self):
        self.decide(["SEO-001"], "approved")
        self.set_content(
            [
                {"url": "/", "description": h.LONG},
                {"url": "/a.html", "description": h.SHORT_A + "x"},
            ],
            commit=True,
        )
        before = self.tracked_hashes()
        with self.assertRaises(Failure) as ctx:
            self.apply(["SEO-001"], minutes=1)
        self.assertEqual(
            (ctx.exception.code, ctx.exception.facts["count"]), ("APPLY_TEXT_COUNT", 0)
        )
        self.assertEqual(self.tracked_hashes(), before)

    def test_edit_outside_site_or_through_symlink_is_refused(self):
        bad = self.proposal_for(h.GOOD_A)
        bad["edit"]["file"] = ".project/specs/website.json"
        self.audit(minutes=1, proposals={"SEO-001": bad})
        self.decide(["SEO-001"], "approved")
        before = self.tracked_hashes()
        with self.assertRaises(Failure) as ctx:
            self.apply(["SEO-001"], minutes=2)
        self.assertEqual(ctx.exception.code, "APPLY_PATH_OUTSIDE")
        self.assertEqual(self.tracked_hashes(), before)

    def test_recheck_with_build_failure_closes_nothing_and_keeps_approval(self):
        self.decide(["SEO-001"], "approved")
        (self.site / "src" / "BREAK").write_text("")
        r = self.apply(["SEO-001"], minutes=1)
        self.assertEqual((r["status"], r["exit_code"], r["build_exit"]), ("incomplete", 1, 3))
        f = self.finding("SEO-001")
        self.assertEqual(f["status"], "approved")
        self.assertIn("recheck of seo incomplete", f["attention"])
        self.assertEqual(r["changes"]["recheck_incomplete"], ["SEO-001"])
        self.assertEqual(r["applied"]["files"], ["sites/fx.test/src/content.json"])
        self.assertIn(h.GOOD_A, r["applied"]["diff"])
        # the old dist/ (built before the edit) would not report the finding any more, but must not count
        (self.site / "src" / "BREAK").unlink()
        r2 = self.audit(minutes=2)
        self.assertEqual(r2["changes"]["resolved"], ["SEO-001"])
        self.assertEqual([f["id"] for f in self.state()["findings"]], ["SEO-002"])

    def test_recheck_that_still_reports_the_problem_stays_open(self):
        self.audit(
            minutes=1, proposals={"SEO-001": self.proposal_for("Still short.")}
        )  # proposed: replaced silently
        self.decide(["SEO-001"], "approved")
        r = self.apply(["SEO-001"], minutes=3)
        self.assertEqual(r["changes"]["recheck_failed"], ["SEO-001"])
        f = self.finding("SEO-001")
        self.assertEqual(f["status"], "approved")
        self.assertIn("still reports it", f["attention"])
        self.assertEqual(wl.section_of(f), "open")

    def test_manual_applied_flag_requires_approved_finding(self):
        with self.assertRaises(Failure):
            self.audit(minutes=1, applied=("SEO-001",))
        self.decide(["SEO-001"], "approved")
        self.set_content(
            [
                {"url": "/", "description": h.LONG},
                {"url": "/a.html", "description": h.GOOD_A},
                {"url": "/b.html", "description": h.SHORT_B},
            ]
        )
        r = self.audit(minutes=2, applied=("SEO-001",))
        self.assertEqual(r["changes"]["resolved"], ["SEO-001"])
        self.assertEqual([x["id"] for x in r["done"]], ["SEO-001"])


class DoneIsRemoved(h.AuditCase):
    GOOD = [
        {"url": "/", "description": h.LONG},
        {"url": "/a.html", "description": h.GOOD_A},
        {"url": "/b.html", "description": h.SHORT_B},
    ]

    def test_a_finding_is_removed_only_with_complete_evidence(self):
        self.audit()
        self.set_content(self.GOOD, commit=True)
        (self.site / "src" / "BREAK").write_text("")
        r = self.audit(minutes=1)
        self.assertEqual(r["status"], "incomplete")
        self.assertEqual(
            r["changes"].get("kept"), ["SEO-001", "SEO-002"]
        )  # absence in an incomplete run is no evidence
        self.assertEqual(len(self.state()["findings"]), 2)
        (self.site / "src" / "BREAK").unlink()
        r = self.audit(minutes=2)
        self.assertEqual(r["changes"]["resolved"], ["SEO-001"])
        self.assertEqual([f["id"] for f in self.state()["findings"]], ["SEO-002"])
        self.assertNotIn(b"SEO-001", self.stored().split(b'"findings"')[1])

    def test_a_finding_ends_when_its_own_check_was_complete_even_if_the_other_check_was_not(self):
        self.set_content(
            [
                {"url": "/", "description": ""},
                {"url": "/b.html", "description": h.LONG, "alt_missing": True},
            ],
            commit=True,
        )
        self.audit()
        self.assertEqual(sorted(f["id"] for f in self.state()["findings"]), ["A11Y-001", "SEO-001"])
        self.set_content(
            [{"url": "/", "description": ""}, {"url": "/b.html", "description": h.LONG}],
            commit=True,
        )
        (self.site / "src" / "GARBLE_SEO").write_text(
            ""
        )  # the output of the SEO check cannot be read: that check is incomplete
        r = self.audit(minutes=1)
        self.assertEqual(
            (r["status"], r["checks"]["seo"]["complete"], r["checks"]["a11y"]["complete"]),
            ("incomplete", False, True),
        )
        self.assertEqual(r["changes"]["resolved"], ["A11Y-001"])
        self.assertEqual([f["id"] for f in self.state()["findings"]], ["SEO-001"])

    def test_a_problem_that_returns_is_a_new_finding_with_a_new_id(self):
        self.audit()
        self.decide(["SEO-001"], "approved")
        self.set_content(self.GOOD, commit=True)
        self.audit(minutes=1)
        self.set_content(
            [
                {"url": "/", "description": h.LONG},
                {"url": "/a.html", "description": "Short again."},
                {"url": "/b.html", "description": h.SHORT_B},
            ],
            commit=True,
        )
        r = self.audit(minutes=2)
        self.assertEqual(r["changes"]["new"], ["SEO-003"])
        self.assertEqual(self.finding("SEO-003")["status"], "proposed")
        self.assertEqual(len(self.state()["findings"]), 2)

    def test_deferred_and_rejected_findings_that_disappear_are_removed_too(self):
        self.audit()
        self.decide(["SEO-001"], "wont-do", reason="no")
        self.decide(["SEO-002"], "deferred")
        self.set_content([{"url": "/", "description": h.LONG}], commit=True)
        r = self.audit(minutes=1)
        self.assertEqual(r["changes"]["resolved"], ["SEO-001", "SEO-002"])
        self.assertEqual(self.state()["findings"], [])


class ErrorsAndIncompleteRuns(h.AuditCase):
    def test_seo_error_does_not_suppress_accessibility_run(self):
        self.set_content(
            [
                {"url": "/", "description": ""},
                {"url": "/b.html", "description": h.LONG, "alt_missing": True},
            ],
            commit=True,
        )
        r = self.audit()
        self.assertEqual((r["status"], r["exit_code"]), ("errors", 1))
        self.assertEqual((r["checks"]["seo"]["exit"], r["checks"]["a11y"]["exit"]), (1, 1))
        ids = {f["id"]: f for f in self.state()["findings"]}
        self.assertEqual(sorted(ids), ["A11Y-001", "SEO-001"])
        self.assertEqual(ids["SEO-001"]["class"], "technical-error")
        self.assertEqual(ids["SEO-001"]["priority"]["level"], "high")
        self.assertEqual(self.npm_calls(), ["run build", "run seo:check", "run a11y:check"])

    def test_build_failure_propagates_exit_code_and_skips_checks(self):
        self.audit()
        (self.site / "src" / "BREAK").write_text("")
        r = self.audit(minutes=1)
        self.assertEqual((r["status"], r["exit_code"], r["build_exit"]), ("incomplete", 1, 3))
        self.assertEqual(
            self.npm_calls()[3:], ["run build", "run build"]
        )  # tried twice; checks never ran on the stale dist/
        self.assertEqual((r["retried"], r["aborted"]), (["build"], ["build"]))
        self.assertIn("stale dist/", r["checks"]["seo"]["reason"])
        self.assertIn("build exploded", r["output"]["build"])
        self.assertNotIn(b"build exploded", self.stored())  # shown in the answer, never stored
        self.assertEqual(
            {wl.section_of(f) for f in self.state()["findings"]}, {"open"}
        )  # nothing closed

    def test_an_aborted_check_is_repeated_once_and_the_report_says_so(self):
        import run_report

        (self.site / "src" / "GARBLE_SEO").write_text("")
        r = self.audit()
        self.assertEqual(
            self.npm_calls(), ["run build", "run seo:check", "run seo:check", "run a11y:check"]
        )
        self.assertEqual(
            (r["status"], r["retried"], r["aborted"]), ("incomplete", ["seo"], ["seo"])
        )
        self.assertEqual(
            run_report.broken_off([r], "de"),
            [
                "Abgebrochen und nicht erledigt: die Prüfung der Auffindbarkeit in Suchmaschinen, auch beim zweiten Versuch."
            ],
        )

    def test_a_check_that_runs_on_the_second_try_counts_and_is_named(self):
        import run_report

        (self.site / "fx" / "seo-check.sh").write_text(
            "if [ ! -f dist/.seen ]; then touch dist/.seen; echo broken; exit 0; fi\nexec python3 fx/seo.py\n"
        )
        r = self.audit()
        self.assertEqual(
            (r["retried"], r["aborted"], r["checks"]["seo"]["complete"]), (["seo"], [], True)
        )
        self.assertEqual(
            run_report.broken_off([r], "en"),
            ["Broke off at first and ran on the second try: the check of search visibility."],
        )

    def test_missing_dependencies_are_reported_not_installed(self):
        os.rmdir(self.site / "node_modules")
        r = self.audit()
        self.assertEqual((r["status"], r["exit_code"]), ("incomplete", 1))
        self.assertEqual(self.npm_calls(), [])
        self.assertIn("never installs", " ".join(r["prerequisites"]))
        self.assertIn("npm ci", " ".join(r["prerequisites"]))

    def test_missing_lockfile_and_unignored_outputs_are_incomplete(self):
        (self.site / "package-lock.json").unlink()
        self.assertEqual(self.audit()["status"], "incomplete")
        (self.site / "package-lock.json").write_text("{}\n")
        (self.site / ".gitignore").write_text("")
        r = self.audit(minutes=1)
        self.assertEqual(r["status"], "incomplete")
        self.assertIn("not git-ignored", " ".join(r["prerequisites"]))
        self.assertEqual(self.npm_calls(), [])

    def test_missing_check_script_is_incomplete_not_clean(self):
        (self.site / "package.json").write_text(
            json.dumps({"scripts": {"build": "x", "seo:check": "x"}})
        )
        r = self.audit()
        self.assertEqual(r["status"], "incomplete")
        self.assertFalse(r["checks"]["a11y"]["complete"])
        self.assertTrue(r["checks"]["seo"]["complete"])
        self.assertIn("no 'a11y:check' script", r["checks"]["a11y"]["reason"])

    def test_unparsable_output_is_incomplete_not_clean(self):
        (self.site / "src" / "GARBLE_SEO").write_text("")
        r = self.audit()
        self.assertEqual((r["status"], r["checks"]["seo"]["exit"]), ("incomplete", 0))
        self.assertIn("output not evaluable", r["checks"]["seo"]["reason"])
        self.assertEqual(self.state()["findings"], [])

    def test_missing_npm_is_incomplete(self):
        import audit_commands as a

        with mock.patch("shutil.which", return_value=None):
            r = a.do_audit(self.root, h.COMPONENT, now=self.now())
        self.assertEqual(r["status"], "incomplete")
        self.assertIn("npm not found", r["prerequisites"][0])

    def test_readonly_violation_is_detected_listed_and_not_reverted(self):
        (self.site / "src" / "MUTATE").write_text("")
        self.audit()
        r = self.audit(minutes=1)
        self.assertEqual((r["status"], r["exit_code"]), ("readonly-violated", 1))
        self.assertIn("sites/fx.test/src/touched.txt", r["readonly_violations"])
        self.assertTrue((self.site / "src" / "touched.txt").read_text())  # not silently reverted
        self.assertTrue(all(wl.section_of(f) == "open" for f in self.state()["findings"]))

    def test_secrets_in_output_are_redacted(self):
        (self.site / "src" / "LEAK").write_text("")
        (self.site / "src" / "BREAK").write_text("")
        (self.site / "fx" / "build.sh").write_text("echo TOKEN=abc123secret; exit 3\n")
        r = self.audit()
        self.assertNotIn("abc123secret", json.dumps(r, default=str))
        self.assertIn("TOKEN=<redacted>", r["output"]["build"])

    def test_audit_never_runs_install_or_ci(self):
        self.audit()
        self.audit(minutes=1)
        self.assertTrue(all(c.startswith("run ") for c in self.npm_calls()))


class Editorial(h.AuditCase):
    def item(self):
        return {
            "criterion": "editorial.home-lead",
            "location": "/",
            "title": "Home lead could name the audience",
            "evidence": "reviewer reading of the page",
            "proposal": {
                "summary": "Name the audience in the first sentence",
                "kind": "opinion",
                "verify": {"file": "sites/fx.test/src/content.json", "present": "for operators"},
            },
        }

    def spelling(self, current):
        return {
            "criterion": "editorial.spelling",
            "location": "/",
            "title": f"Mistake: {current}",
            "evidence": "read",
            "proposal": {
                "summary": "Correct it",
                "kind": "draft",
                "current": current,
                "proposed": current + "!",
                "verify": {"file": "sites/fx.test/src/content.json", "absent": current},
            },
        }

    def test_two_mistakes_of_one_kind_on_a_page_stay_two_suggestions(self):
        both = [self.spelling(h.LONG[:20]), self.spelling(h.SHORT_A)]
        self.audit(editorial=both)
        listed = [f for f in self.state()["findings"] if f["family"] == "editorial"]
        self.assertEqual(
            sorted(wl.current_text(f) for f in listed), sorted([h.LONG[:20], h.SHORT_A])
        )
        self.decide(["ED-001"], "wont-do")
        r = self.audit(minutes=1, editorial=both + [self.spelling(h.SHORT_B)])
        self.assertEqual(
            (
                r["changes"]["rejected"],
                len([f for f in self.state()["findings"] if f["family"] == "editorial"]),
            ),
            (["ED-001"], 3),
        )

    def test_a_suggestion_whose_text_is_not_in_the_file_is_refused_before_the_build(self):
        with self.assertRaises(Failure) as stop:
            self.audit(editorial=[self.spelling("a text that stands nowhere")])
        self.assertEqual(
            (stop.exception.code, self.npm_calls(), self.stored()),
            ("EDITORIAL_TEXT_NOT_FOUND", [], None),
        )

    def test_editorial_is_separate_not_closed_by_absence_and_verifiable_by_source_text(self):
        self.audit(editorial=[self.item()])
        f = self.finding("ED-001")
        self.assertEqual(f["class"], "editorial-suggestion")
        r = self.audit(minutes=1)  # not supplied again: stays open
        self.assertEqual(wl.section_of(self.finding("ED-001")), "open")
        self.set_content(
            [
                {"url": "/", "description": h.LONG + " for operators"},
                {"url": "/a.html", "description": h.SHORT_A},
                {"url": "/b.html", "description": h.SHORT_B},
            ]
        )
        r = self.audit(minutes=2)
        self.assertIn("ED-001", r["changes"]["resolved"])
        self.assertNotIn("ED-001", [f["id"] for f in self.state()["findings"]])

    def test_a_rejected_suggestion_is_recognised_when_it_is_worded_differently(self):
        first = self.item()
        first["proposal"]["current"] = h.LONG
        self.audit(editorial=[first])
        self.decide(["ED-001"], "wont-do", reason="keep the lead")
        again = dict(first, criterion="editorial.audience-in-lead", title="Address operators")
        r = self.audit(minutes=1, editorial=[again])
        self.assertEqual((r["changes"]["rejected"], r["changes"].get("new")), (["ED-001"], None))
        self.assertEqual(
            [f["id"] for f in self.state()["findings"] if f["family"] == "editorial"], ["ED-001"]
        )

    def _approved_without_verify(self):
        item = self.item()
        del item["proposal"]["verify"]
        self.audit(editorial=[item])
        self.decide(["ED-001"], "approved")

    def test_a_suggestion_without_verify_ends_only_with_the_valid_recheck_of_its_implementation(
        self,
    ):
        self._approved_without_verify()
        self.audit(minutes=1)  # approved, but nothing was implemented
        self.assertEqual(self.finding("ED-001")["status"], "approved")
        (self.site / "src" / "BREAK").write_text("")
        r = self.audit(minutes=2, applied=("ED-001",))
        self.assertEqual(
            (r["status"], self.finding("ED-001")["status"]), ("incomplete", "approved")
        )
        self.assertIn("ED-001", r["changes"]["recheck_incomplete"])
        (self.site / "src" / "BREAK").unlink()
        r = self.audit(minutes=3, applied=("ED-001",))
        self.assertIn("ED-001", r["changes"]["resolved"])
        self.assertNotIn("ED-001", [f["id"] for f in self.state()["findings"]])

    def _approved_editorial_with_source_fix(self):
        self.audit(editorial=[self.item()])
        self.decide(["ED-001"], "approved")
        self.set_content(
            [
                {"url": "/", "description": h.LONG + " for operators"},
                {"url": "/a.html", "description": h.SHORT_A},
                {"url": "/b.html", "description": h.SHORT_B},
            ]
        )

    def _assert_stays_open_and_approved(self, r, reason_part):
        f = self.finding("ED-001")
        self.assertEqual((wl.section_of(f), f["status"]), ("open", "approved"))
        self.assertNotIn("ED-001", r["changes"].get("resolved", []))
        return f

    def test_editorial_stays_open_when_build_fails_then_closes_on_a_valid_recheck(self):
        self._approved_editorial_with_source_fix()
        (self.site / "src" / "BREAK").write_text("")
        r = self.audit(minutes=1, applied=("ED-001",))
        self.assertEqual(r["status"], "incomplete")
        f = self._assert_stays_open_and_approved(r, "build")
        self.assertIn("ED-001", r["changes"]["recheck_incomplete"])
        self.assertIn("fix the build", f["attention"])
        (self.site / "src" / "BREAK").unlink()
        r = self.audit(minutes=2)
        self.assertIn("ED-001", r["changes"]["resolved"])

    def test_editorial_stays_open_when_prerequisites_are_missing(self):
        self._approved_editorial_with_source_fix()
        os.rmdir(self.site / "node_modules")
        r = self.audit(minutes=1)
        self.assertEqual(r["status"], "incomplete")
        self._assert_stays_open_and_approved(r, "prerequisites")
        self.assertIn("ED-001", r["changes"]["kept"])

    def test_editorial_stays_open_when_the_read_only_guard_is_violated(self):
        self._approved_editorial_with_source_fix()
        (self.site / "src" / "MUTATE").write_text("")
        r = self.audit(minutes=1, applied=("ED-001",))
        self.assertEqual(r["status"], "readonly-violated")
        f = self._assert_stays_open_and_approved(r, "guard")
        self.assertIn("readonly-violated", f["attention"])
        (self.site / "src" / "MUTATE").unlink()
        (self.site / "src" / "touched.txt").unlink(missing_ok=True)
        r = self.audit(minutes=2)
        self.assertIn("ED-001", r["changes"]["resolved"])


class CliTests(h.AuditCase):
    def run_cli(self, *args):
        code, out = self.cli(*args)
        return code, out

    def test_audit_decide_show_via_cli(self):
        code, out = self.run_cli("audit")
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)["counts"], {"open": 2, "deferred": 0, "rejected": 0})
        code, out = self.run_cli("decide", "SEO-001", "--status", "approved", "--reason", "go")
        self.assertEqual(code, 0, out)
        code, out = self.run_cli("decide", "SEO-001", "--status", "wont-do")
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("The review action could not be completed, because "), out)
        code, out = self.run_cli("show")
        self.assertEqual(json.loads(out)["open"][0]["status"], "approved")
        code, out = self.run_cli("apply", "SEO-002")
        self.assertEqual(code, 1)

    def test_errors_exit_one(self):
        self.set_content([{"url": "/", "description": ""}], commit=True)
        code, out = self.run_cli("audit")
        self.assertEqual((code, json.loads(out)["status"]), (1, "errors"))


if __name__ == "__main__":
    unittest.main()


class Propose(h.AuditCase):
    def test_propose_stores_drafts_without_a_new_audit_and_voids_changed_approvals(self):
        self.audit()
        import audit_commands as a

        r = a.do_propose(self.root, h.COMPONENT, {"SEO-001": self.proposal_for(h.GOOD_A)})
        self.assertEqual(r["changes"]["proposal_changed"], ["SEO-001"])
        self.assertEqual(self.finding("SEO-001")["proposal"]["proposed"], h.GOOD_A)
        self.decide(["SEO-001"], "approved")
        r = a.do_propose(
            self.root,
            h.COMPONENT,
            {"seo.description-too-short|/a.html|": self.proposal_for("A different text.")},
        )
        self.assertEqual(r["changes"]["approval_void"], ["SEO-001"])
        self.assertEqual(self.finding("SEO-001")["status"], "proposed")
        with self.assertRaises(Failure):
            a.do_propose(self.root, h.COMPONENT, {"SEO-404": {"summary": "x"}})

    def test_propose_ignores_wont_do(self):
        self.audit()
        self.decide(["SEO-002"], "wont-do")
        import audit_commands as a

        r = a.do_propose(
            self.root, h.COMPONENT, {"SEO-002": self.proposal_for(h.GOOD_A, h.SHORT_B)}
        )
        self.assertEqual(r["changes"], {"ignored": ["SEO-002"]})
        self.assertNotIn("proposal", self.finding("SEO-002"))
