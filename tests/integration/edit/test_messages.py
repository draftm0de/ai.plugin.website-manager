"""edit refusals: result state and exit code (R14, R15, R22) and the finished message of each (R7)."""

import shutil

from tests.support.edit_helpers import EditCase, delta


class StateAndExitTests(EditCase):
    def assert_state(self, result, code, state):
        self.assertEqual((result[0], result[1].get("state")), (code, state), result[1])

    def test_preflight_and_begin_stop_with_exit_1_and_write_nothing(self):
        shutil.rmtree(self.site / "node_modules")
        before = self.snap()
        self.assert_state(self.preflight(), 1, "stop")
        self.assert_state(
            self.edit("begin", "--root", str(self.root), "--site", self.DOMAIN), 1, "stop"
        )
        self.assert_state(self.preflight("nope.example"), 1, "stop")
        self.assertEqual(delta(before, self.snap()), set())
        self.assertEqual(self.state_files(), {})

    def test_write_refusals_keep_their_states(self):
        state = self.begin()
        self.assert_state(self.replace(state, "does not occur", "x"), 1, "stop")
        self.assert_state(
            self.edit("write", "--state", state, "--content-file", str(self.tmpdir / "missing")),
            1,
            "stop",
        )
        self.assert_state(self.edit("diff", "--state", str(self.tmpdir)), 1, "refused")
        self.index.write_text("someone else\n")
        self.assert_state(self.write(state, "new\n"), 1, "conflict")
        code, report = self.finish(state)
        self.assertEqual((code, report["outcome"]), (1, "conflict: nothing complete"), report)
        self.assertEqual(self.index.read_text(), "someone else\n")

    def test_failed_checks_end_with_exit_1(self):
        state = self.begin()
        self.assert_state(
            self.replace(state, "Training twice a week.", "BREAK_BUILD"), 0, "written"
        )
        self.assert_state(self.check(state), 1, "failed")
        self.assert_state(self.check(state, npm=self.tmpdir / "nonexistent"), 1, "not-run")


class MessageTests(EditCase):
    """R7: the finished message beside the state, in the operator language, saying what was already changed."""

    def assert_message(self, text, language="en", stopped=False):
        start = (
            (
                "The edit action was stopped, because "
                if stopped
                else "The edit action could not be completed, because "
            )
            if language == "en"
            else "Die Aktion edit konnte nicht abgeschlossen werden, weil "
        )
        self.assertTrue(text.startswith(start), text)
        self.assertIn("/website-manager:edit", text)
        self.assertIn("$website-manager:edit", text)

    def test_a_missing_prerequisite_names_the_command(self):
        shutil.rmtree(self.site / "node_modules")
        code, d = self.preflight("--language", "de")
        self.assertEqual((code, d["code"]), (1, "EDIT_NEEDS_PACKAGES"), d)
        self.assert_message(d["message"], "de")
        self.assertIn(f"```bash\ncd {self.rel} && npm ci\n```", d["message"])
        self.assertIn("Es wurde nichts geändert.", d["message"])

    def test_a_conflict_says_that_the_newer_content_is_kept(self):
        state = self.begin()
        self.index.write_text("someone else\n")
        code, d = self.write(state, "new\n")
        self.assertEqual((code, d["state"], d["code"]), (1, "conflict", "EDIT_CHANGED_OUTSIDE"), d)
        self.assert_message(d["message"], stopped=True)  # a conflict is a deliberate stop
        self.assertIn(f"the newer content and the backup in {state} are kept", d["message"])
        code, report = self.finish(state)
        self.assertEqual((code, report["code"]), (1, "EDIT_END_CONFLICT"), report)
        self.assert_message(report["message"], stopped=True)

    def test_failed_checks_say_that_the_written_page_stays(self):
        state = self.begin()
        self.assertEqual(self.replace(state, "Training twice a week.", "BREAK_BUILD")[0], 0)
        code, d = self.check(state)
        self.assertEqual((code, d["code"]), (1, "EDIT_CHECKS_FAILED"), d)
        self.assert_message(d["message"])
        self.assertIn(f"The changes already written to {self.index} are kept.", d["message"])
        code, d = self.check(state, npm=self.tmpdir / "nonexistent")
        self.assertEqual((code, d["code"]), (1, "TOOL_NOT_STARTED"), d)

    def test_a_stop_of_the_resolver_in_a_session_keeps_its_cause_and_names_the_kept_change(self):
        state = self.begin()
        self.assertEqual(self.replace(state, "Training twice a week.", "Once.")[0], 0)
        (self.root / ".project" / "specs" / "website.json").write_text("{broken")
        code, d = self.edit("check", "--state", state, "--language", "de")
        self.assertEqual((code, d["state"]), (1, "refused"), d)
        self.assert_message(d["message"], "de")
        self.assertIn("website.json beschädigt", d["message"])
        self.assertIn(
            f"Die schon in {self.index} geschriebenen Änderungen bleiben erhalten.", d["message"]
        )

    def test_a_bad_call_is_a_finished_message_on_stderr(self):
        done = self.run_edit("create", "--language", "de")
        self.assertEqual((done.returncode, done.stdout), (1, ""), done.stderr)
        self.assert_message(done.stderr, "de")

    def test_a_later_stop_in_a_session_names_the_change_already_written(self):
        state = self.begin()
        self.assertEqual(self.replace(state, "Training twice a week.", "Once.")[0], 0)
        kept = f"The changes already written to {self.index} are kept."
        for argv in (
            ("replace", "--state", state, "--find", "does not occur", "--replace", "x"),
            ("write", "--state", state, "--content-file", str(self.tmpdir / "missing")),
        ):
            code, d = self.edit(*argv)
            self.assertEqual(code, 1, d)
            self.assertIn(kept, d["message"], argv)
        manifest = self.root / ".project" / "specs" / "website.json"
        manifest.write_text(manifest.read_text().replace('"sites/club.test"', '"sites/other"'))
        code, d = self.edit("diff", "--state", state)
        self.assertEqual(code, 1, d)
        self.assertIn(kept, d["message"])

    def test_an_unusable_session_does_not_claim_that_nothing_was_ever_changed(self):
        code, d = self.edit("diff", "--state", str(self.tmpdir), "--language", "de")
        self.assertEqual(code, 1, d)
        self.assertIn(
            "Dieser Aufruf hat nichts geändert; ob die Bearbeitung die Seite vorher geändert hat, ist nicht bekannt.",
            d["message"],
        )

    def test_a_tool_that_never_started_changed_nothing(self):
        state = self.begin()
        code, d = self.check(state, npm=self.tmpdir / "nonexistent")
        self.assertEqual(code, 1, d)
        self.assertIn("Nothing was changed.", d["message"])
