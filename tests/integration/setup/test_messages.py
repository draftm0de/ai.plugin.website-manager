"""setup refusals: result state and exit code per cause (R8, R9) and the finished message of each (R7)."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

import site_setup_commands as site_setup
import static_setup

from tests.support import setup_helpers as h
from tests.support.context import CONTEXT


def cli(root, *argv, runner=None):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = site_setup.main([*argv, "--root", str(root)], runner, context=CONTEXT)
    return code, out.getvalue(), err.getvalue()


def created():
    root = h.repo()
    assert cli(root, "create", "example.com", "--type", "astro-static")[0] == 0
    return root


def refusal_cases():
    """(label, root, argv, state, exit code) of every kind of refusal."""
    modified = created()
    (modified / "sites" / "example.com" / "package.json").write_text("{}\n")
    occupied = h.repo()
    (occupied / "sites" / "example.com").mkdir(parents=True)
    (occupied / "sites" / "example.com" / "own.txt").write_text("mine\n")
    damaged = created()
    (damaged / ".project" / "specs" / "website.managed.json").write_text("{broken")
    broken_list = created()
    (broken_list / ".project" / "specs" / "website.json").write_text("{broken")
    new = ("create", "example.com", "--type", "astro-static")
    return [
        ("bad site ID", h.repo(), ("create", "Bad", "--type", "astro-static"), "invalid", 1),
        ("bad type", h.repo(), ("create", "example.com", "--type", "astro"), "invalid", 1),
        ("bad port", h.repo(), (*new, "--port", "80"), "invalid", 1),
        ("bad sites folder", h.repo(), (*new, "--path", "../x"), "invalid", 1),
        ("folder occupied", occupied, new, "conflict", 1),
        ("changed generated file", modified, new, "conflict", 1),
        ("adopt missing folder", h.repo(), ("adopt", "example.com"), "invalid", 1),
        ("damaged ownership record", damaged, new, "invalid", 1),
        ("site list not JSON", broken_list, ("verify", "example.com"), "invalid", 1),
        ("not registered", created(), ("verify", "other.example"), "invalid", 1),
        ("domain missing", created(), ("set-domain", "example.com"), "needs-input", 2),
        ("type missing", h.repo(), ("create", "example.com"), "needs-input", 2),
    ]


class StateAndExitTests(unittest.TestCase):
    def test_every_refusal_keeps_its_state_and_exit_code_and_writes_nothing(self):
        for label, root, argv, state, exit_code in refusal_cases():
            before = h.snapshot(root)
            code, out, err = cli(root, *argv, "--json")
            data = json.loads(out)
            self.assertEqual(
                (code, data["state"], data["exit"]),
                (exit_code, state, exit_code),
                (label, out, err),
            )
            self.assertEqual(h.snapshot(root), before, label)

    def test_unavailable_commands_end_with_exit_1_and_write_nothing(self):
        for argv in (
            ("update", "example.com"),
            ("verify", "example.com", "--adopt-edits"),
            ("plan", "example.com"),
        ):
            root = h.repo()
            self.assertEqual(cli(root, *argv)[0], 1, argv)
            self.assertEqual(h.snapshot(root), {}, argv)


if __name__ == "__main__":
    unittest.main()


class MessageTests(unittest.TestCase):
    """R7: every refusal carries the finished message (field `message` and stderr) in the operator language."""

    def assert_message(self, text, language="en", stopped=False):
        first, second = text.split("\n\n")
        if stopped:  # a conflict is a deliberate stop
            starts = (
                "The setup action was stopped, because "
                if language == "en"
                else "Die Aktion setup wurde abgebrochen, weil "
            )
        else:
            starts = (
                "The setup action could not be completed, because "
                if language == "en"
                else "Die Aktion setup konnte nicht abgeschlossen werden, weil "
            )
        self.assertTrue(first.startswith(starts), text)
        self.assertTrue(second.startswith("Please " if language == "en" else "Bitte "), text)
        self.assertIn("/website-manager:setup", second)
        self.assertIn("$website-manager:setup", second)

    def test_every_refusal_has_the_finished_message_in_both_languages(self):
        codes = {
            "bad site ID": "SITE_ID_INVALID",
            "bad type": "TYPE_UNSUPPORTED",
            "bad port": "PORT_RANGE",
            "bad sites folder": "SITES_DIR_INVALID",
            "folder occupied": "FOLDER_OCCUPIED",
            "changed generated file": "REGISTERED_FILES_CHANGED",
            "adopt missing folder": "ADOPT_FOLDER_MISSING",
            "damaged ownership record": "RECORD_UNREADABLE",
            "site list not JSON": "FILE_NOT_JSON",
            "not registered": "NOT_REGISTERED",
        }
        for language in ("en", "de"):
            for label, root, argv, state, exit_code in refusal_cases():
                if state == "needs-input":
                    continue
                code, out, err = cli(root, *argv, "--json", "--language", language)
                data = json.loads(out)
                self.assertEqual(data["codes"][0], codes[label], (label, data))
                self.assert_message(data["message"], language, stopped=state == "conflict")
                self.assertEqual(err, "", label)
                self.assertIn(
                    "Nothing was changed." if language == "en" else "Es wurde nichts geändert.",
                    data["message"],
                    label,
                )

    def test_text_output_keeps_the_report_on_stdout_and_the_message_on_stderr(self):
        code, out, err = cli(h.repo(), "create", "Bad", "--type", "astro-static")
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("setup create Bad: invalid"), out)
        self.assertNotIn("STOP", out + err)
        self.assert_message(err.rstrip("\n"))

    def test_a_missing_input_is_a_question_with_exit_2_and_no_failure_message(self):
        code, out, err = cli(h.repo(), "create", "example.com", "--json", "--language", "de")
        data = json.loads(out)
        self.assertEqual((code, data["state"], err), (2, "needs-input", ""))
        self.assertEqual(data["ask"], "Welcher --type? Unterstützt: astro-static.")
        self.assertNotIn("message", data)

    def test_unavailable_command_is_a_finished_message(self):
        code, out, err = cli(h.repo(), "update", "example.com", "--language", "de")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("setup update nicht verfügbar ist", err)
        self.assert_message(err.rstrip("\n"), "de")
        code, out, err = cli(h.repo(), "create", "example.com", "--add-missing", "--json")
        data = json.loads(out)
        self.assertEqual(
            (code, data["state"], data["codes"]), (1, "not-available", ["NOT_AVAILABLE"])
        )

    def test_failed_build_says_that_the_files_stay(self):
        code, out, err = cli(
            h.repo(),
            "create",
            "example.com",
            "--type",
            "astro-static",
            "--build",
            "--json",
            runner=h.FakeRunner(build=(True, 1, "boom")),
        )
        data = json.loads(out)
        self.assertEqual(
            (code, data["state"], data["codes"]), (1, "failed-build", ["BUILD_FAILED"])
        )
        self.assertIn("The written files and the entry in the website list stay.", data["message"])
        self.assert_message(data["message"])

    def test_a_tool_that_cannot_start_is_named(self):
        code, out, _ = cli(
            h.repo(),
            "create",
            "example.com",
            "--type",
            "astro-static",
            "--build",
            "--json",
            runner=h.FakeRunner(install=(False, None, "command not found: npm")),
        )
        data = json.loads(out)
        self.assertEqual((code, data["codes"]), (1, ["TOOL_NOT_STARTED"]))

    def test_failed_write_says_whether_everything_was_restored(self):
        root = h.repo()

        def fail(*_args):
            raise OSError("injected")

        with mock.patch.object(static_setup, "_replace", fail):
            code, out, _ = cli(root, "create", "example.com", "--type", "astro-static", "--json")
        data = json.loads(out)
        self.assertEqual(
            (code, data["state"], data["codes"]), (1, "failed-rolled-back", ["WRITE_FAILED"])
        )
        self.assertIn("Every file was restored, so nothing was changed.", data["message"])
        self.assertIn("injected", data["error"])
        self.assertEqual(h.snapshot(root), {})

    def test_every_refusal_ends_in_the_command_frame(self):
        import messages_base

        for argv in (
            ("update", "example.com"),
            ("verify", "example.com", "--adopt-edits", "--json"),
            ("plan", "example.com"),
        ):
            with mock.patch.object(messages_base, "run", wraps=messages_base.run) as frame:
                self.assertEqual(cli(h.repo(), *argv, "--language", "de")[0], 1, argv)
            self.assertEqual(frame.call_count, 1, argv)
        err = cli(h.repo(), "plan", "example.com", "--language", "de")[2]
        self.assert_message(err.rstrip("\n"), "de")

    def test_a_package_lock_written_by_npm_is_not_called_unchanged(self):
        root = created()

        def writes_lock(argv, cwd):
            if argv[1] == "install":
                (Path(cwd) / "package-lock.json").write_text("{}\n")
                return True, 0, ""
            return True, 1, "boom"

        code, out, _ = cli(
            root,
            "create",
            "example.com",
            "--type",
            "astro-static",
            "--build",
            "--json",
            runner=writes_lock,
        )
        data = json.loads(out)
        self.assertEqual((code, data["state"]), (1, "failed-build"), data)
        self.assertIn("npm wrote package-lock.json", data["message"])
        self.assertNotIn("No website file was changed", data["message"])

    def test_differences_to_the_stored_values_are_named_as_options_in_the_request(self):
        root = created()
        data = json.loads(
            cli(
                root,
                "create",
                "example.com",
                "--type",
                "astro-static",
                "--title",
                "Other",
                "--json",
            )[1]
        )
        self.assertEqual(data["codes"], ["REGISTERED_DIFFERENTLY"], data)
        first, second = data["message"].split("\n\n")
        self.assertNotIn("title", first)
        self.assertIn("--title", second)
