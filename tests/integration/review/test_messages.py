"""review refusals and incomplete runs: exit code and result state (R12, R13) and the finished message of each (R7)."""

import json
import shutil
import subprocess
import sys
from unittest import mock

from messages_base import Failure

from tests.support import review_helpers as h
from tests.support.context import CONTEXT
from tests.support.message_output import without_detail


class StateAndExitTests(h.AuditCase):
    def test_refusals_end_with_exit_1_and_change_nothing(self):
        self.assertEqual(self.cli("audit")[0], 0)
        before = self.tracked_hashes()
        for args in (
            ("decide", "SEO-999", "--status", "approved"),
            ("apply", "SEO-001"),
            ("propose",),
            ("decide",),
            ("apply",),
        ):
            code, out = self.cli(*args)
            self.assertEqual(code, 1, (args, out))
        self.assertEqual(self.tracked_hashes(), before)

    def test_incomplete_and_readonly_violated_end_with_exit_1_and_keep_their_state(self):
        (self.site / "src" / "BREAK").write_text("")
        h.sh(self.root, "git", "add", "-A")
        code, out = self.cli("audit")
        self.assertEqual((code, json.loads(out)["status"]), (1, "incomplete"), out)
        (self.site / "src" / "BREAK").unlink()
        (self.site / "src" / "MUTATE").write_text("")
        code, out = self.cli("audit")
        self.assertEqual((code, json.loads(out)["status"]), (1, "readonly-violated"), out)


class MessageTests(h.AuditCase):
    """R7: the finished message in the operator language; findings stay data."""

    def assert_message(self, text, language="en"):
        start = (
            "The review action could not be completed, because "
            if language == "en"
            else "Die Aktion review konnte nicht abgeschlossen werden, weil "
        )
        self.assertTrue(text.startswith(start), text)
        self.assertIn("/website-manager:review", text)
        self.assertIn("$website-manager:review", text)

    def test_a_refusal_goes_to_stderr_and_nothing_to_stdout(self):
        self.audit()
        done = subprocess.run(
            [
                sys.executable,
                "-B",
                str(h.AUDIT),
                "--root",
                str(self.root),
                "decide",
                "SEO-999",
                "--status",
                "approved",
                "--language",
                "de",
            ],
            capture_output=True,
            text=True,
            cwd=self.tmp,
        )
        self.assertEqual((done.returncode, without_detail(done.stdout)), (1, ""), done.stderr)
        self.assert_message(done.stderr, "de")
        self.assertIn("es keinen Befund 'SEO-999' gibt. Es wurde nichts geändert.", done.stderr)

    def test_an_incomplete_audit_names_the_missing_packages_and_says_that_the_list_was_updated(
        self,
    ):
        shutil.rmtree(self.site / "node_modules")
        code, out = self.cli("audit", "--language", "de")
        result = json.loads(out)
        self.assertEqual(
            (code, result["status"], result["code"]), (1, "incomplete", "AUDIT_NEEDS_PACKAGES"), out
        )
        self.assert_message(result["message"], "de")
        self.assertIn("```bash\nnpm ci\n```", result["message"])
        self.assertIn("Die Liste der Befunde wurde aktualisiert", result["message"])
        self.assertNotIn("failure", result)

    def test_a_failed_build_and_a_changing_check_are_named(self):
        (self.site / "src" / "BREAK").write_text("")
        h.sh(self.root, "git", "add", "-A")
        result = json.loads(self.cli("audit")[1])
        self.assertEqual(result["code"], "AUDIT_BUILD_FAILED", result)
        self.assertIn("```bash\nnpm run build\n```", result["message"])
        self.assert_message(result["message"])
        (self.site / "src" / "BREAK").unlink()
        (self.site / "src" / "MUTATE").write_text("")
        result = json.loads(self.cli("audit")[1])
        self.assertEqual(result["code"], "AUDIT_CHANGED_FILES", result)
        self.assertTrue(
            result["message"].startswith("The review action was stopped, because "),
            result["message"],
        )
        self.assertIn("src/touched.txt", result["message"])

    def test_decision_words_are_worded_in_the_operator_language(self):
        self.audit()
        self.decide(["SEO-001"], "deferred")
        done = subprocess.run(
            [
                sys.executable,
                "-B",
                str(h.AUDIT),
                "--root",
                str(self.root),
                "apply",
                "SEO-001",
                "--language",
                "de",
            ],
            capture_output=True,
            text=True,
            cwd=self.tmp,
        )
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn("SEO-001 nicht freigegeben, sondern zurückgestellt ist", done.stderr)

    def test_a_check_that_changed_files_is_never_reported_as_changing_nothing(self):
        (self.site / "src" / "MUTATE").write_text("")
        message = json.loads(self.cli("audit")[1])["message"]
        self.assertIn(
            "The list of findings was updated; the changed files stay as they are.", message
        )
        self.assertNotIn("no website file was changed", message)

    def run_main(self, *args):
        import io

        import audit_commands as audit

        out, err = io.StringIO(), io.StringIO()
        code = audit.main(["--root", str(self.root), *args], out, err, context=CONTEXT)
        return code, out.getvalue(), err.getvalue()

    def test_a_list_failure_after_the_build_claims_only_what_is_true(self):
        import store
        from messages_base import Failure

        for error in (Failure("FILE_NOT_REGULAR", path="x"), OSError("disk full")):
            with mock.patch.object(store, "replace_worklist", side_effect=error):
                code, _, err = self.run_main("audit")
            self.assertEqual(code, 1, err)
            self.assertIn(
                "No website file was changed; installed packages and build output may have been created.",
                err,
            )
            self.assertNotIn("Nothing was changed", err)

    def test_a_stop_after_the_build_does_not_claim_that_nothing_happened(self):
        import store

        with mock.patch.object(
            store.Lock, "__enter__", side_effect=Failure("WORKLIST_LOCKED", stopped=True, path="x")
        ):
            code, _, err = self.run_main("audit")
        self.assertEqual(code, 1, err)
        self.assertIn(
            "No website file was changed; installed packages and build output may have been created.",
            err,
        )

    def approved(self):
        self.audit()
        self.audit(minutes=1, proposals={"SEO-001": self.proposal_for(h.GOOD_A)})
        self.decide(["SEO-001"], "approved")

    def test_a_failure_after_the_approved_change_says_that_it_was_written(self):
        import audit_commands as audit

        self.approved()
        real, calls = audit.source_state, []

        def after_the_write(*args):
            calls.append(None)
            if len(calls) == 2:
                raise OSError("injected")
            return real(*args)

        with mock.patch.object(audit, "source_state", after_the_write):
            code, _, err = self.run_main("apply", "SEO-001")
        self.assertEqual(code, 1, err)
        self.assertIn("The approved changes were written to the website.", err)

    def test_a_failed_write_of_the_approved_change_says_that_it_was_restored(self):
        import audit_commands as audit

        self.approved()
        before = self.tracked_hashes()
        with mock.patch.object(audit.os, "replace", side_effect=OSError("injected")):
            code, _, err = self.run_main("apply", "SEO-001")
        self.assertEqual(code, 1, err)
        self.assertIn("Every file was restored, so nothing was changed.", err)
        self.assertEqual(self.tracked_hashes(), before)

    def test_results_with_findings_carry_no_failure_message(self):
        result = json.loads(self.cli("audit")[1])
        self.assertNotIn("message", result)
        self.set_content([{"url": "/", "description": ""}], commit=True)
        code, out = self.cli("audit")
        self.assertEqual((code, json.loads(out)["status"]), (1, "errors"))
        self.assertNotIn("message", json.loads(out))
