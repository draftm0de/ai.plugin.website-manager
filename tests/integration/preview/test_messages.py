"""preview stops: state and exit code (R10, R11) and the finished message of each (R7)."""

import socket
import unittest
from unittest import mock

import control_commands as control

from tests.support.preview_process import ControlBase, run


class StateAndExitTests(ControlBase):
    def test_failure_states_keep_exit_1_and_success_states_exit_0(self):
        root = self.project()
        code, out = run(root, "status")
        self.assertEqual((code, out["state"]), (0, "not-running"), out)
        code, out = run(root, "stop")
        self.assertEqual((code, out["state"]), (0, "not-running"), out)
        code, out = run(root, "inspect", "--expect", "Hello")
        self.assertEqual((code, out["state"]), (1, "page-not-reachable"), out)
        code, out = run(root, "start", "--timeout", "nan")
        self.assertEqual(code, 1, out)

    def test_needs_install_and_busy_port_end_with_exit_1(self):
        root = self.project()
        (root / "sites" / "site.test" / "node_modules").rmdir()
        code, out = run(root, "start")
        self.assertEqual((code, out["state"], out["started"]), (1, "needs-install", False), out)
        (root / "sites" / "site.test" / "node_modules").mkdir()
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", self.port))
            listener.listen()
            code, out = run(root, "start")
        self.assertEqual((code, out["state"], out["started"]), (1, "port-conflict", False), out)
        self.assertEqual(self.spawned, [])


class MessageTests(ControlBase):
    """R7: a failure state carries the finished message in the operator language and says what was already changed."""

    def test_needs_install_names_the_command_in_a_block_in_both_languages(self):
        root = self.project()
        (root / "sites" / "site.test" / "node_modules").rmdir()
        for language, start in (
            ("en", "The preview action could not be completed, because "),
            ("de", "Die Aktion preview konnte nicht abgeschlossen werden, weil "),
        ):
            code, out = run(root, "start", "--language", language)
            self.assertEqual(
                (out["state"], out["code"]), ("needs-install", "PREVIEW_NEEDS_INSTALL"), out
            )
            first, request, block, then = out["message"].split("\n\n")
            self.assertTrue(first.startswith(start), out["message"])
            self.assertTrue(request.endswith(":"), out["message"])
            self.assertEqual(block, "```bash\nnpm install\n```")
            self.assertIn("$website-manager:preview", then)

    def test_a_busy_port_is_a_deliberate_stop(self):
        root = self.project()
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", self.port))
            listener.listen()
            code, out = run(root, "start")
        self.assertEqual((code, out["state"]), (1, "port-conflict"), out)
        self.assertTrue(
            out["message"].startswith("The preview action was stopped, because "), out["message"]
        )
        self.assertIn("only the preview entry in .claude/launch.json was written", out["message"])

    def test_a_stop_after_the_launch_entry_was_written_says_so(self):
        root = self.project()

        def unsafe(*_args):
            raise control.UnsafeState("planted", self.tmp / "log")

        with mock.patch.object(control, "open_log", unsafe):
            code, out = run(root, "start")
        self.assertEqual((code, out["state"]), (1, "unsafe-state"), out)
        self.assertIn("only the preview entry in .claude/launch.json was written", out["message"])
        code, out = run(root, "status")
        self.assertEqual(code, 0, out)

    def test_success_states_carry_no_failure_message(self):
        code, out = run(self.project(), "status", "--language", "de")
        self.assertEqual(code, 0, out)
        self.assertNotIn("message", out)
        self.assertNotIn("code", out)

    def test_a_stop_before_the_site_is_read_is_a_finished_message(self):
        code, out = run(self.project(), "start", "--timeout", "nan", "--language", "de")
        self.assertEqual(code, 1)
        self.assertTrue(
            out.startswith(
                "Die Aktion preview konnte nicht abgeschlossen werden, weil die Wartezeit 'nan' "
            ),
            out,
        )

    def test_a_page_that_does_not_answer_is_named(self):
        code, out = run(self.project(), "inspect", "--expect", "Hello")
        self.assertEqual((code, out["code"]), (1, "PAGE_NOT_REACHABLE"), out)
        self.assertIn(f"no page answers at http://localhost:{self.port}/", out["message"])


if __name__ == "__main__":
    unittest.main()
