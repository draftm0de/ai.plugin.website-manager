"""R9: before a run that installs, `setup` checks for Node and npm; if one is missing it writes nothing and says what to run."""

import unittest

import static_setup
import website_messages
from messages_base import Failure

from tests.support import setup_helpers as h
from tests.support.context import CONTEXT


class Without(h.FakeRunner):
    """The fake npm on a computer that lacks the named tools."""

    def __init__(self, *missing):
        super().__init__()
        self.find = lambda tool: None if tool in missing else "/opt/" + tool


class ToolPrecheck(unittest.TestCase):
    def assert_stopped(self, result, runner):
        self.assertEqual((result["state"], result["exit"]), ("invalid", 1), result)
        self.assertTrue(result["codes"][0].startswith("SETUP_TOOLS_"), result)
        self.assertEqual(runner.calls, [])

    def test_create_with_build_writes_nothing(self):
        root, runner = h.repo(), Without("npm")
        result = static_setup.execute(h.opts("create", "demo", root, build=True), runner)
        self.assert_stopped(result, runner)
        self.assertEqual(h.snapshot(root), {})
        self.assertIn("npm", result["message"])

    def test_verify_runs_and_writes_nothing(self):
        root = h.repo()
        static_setup.execute(h.opts("create", "demo", root), h.FakeRunner())
        before, runner = h.snapshot(root), Without("node", "npm")
        result = static_setup.verify(h.opts("verify", "demo", root), runner)
        self.assert_stopped(result, runner)
        self.assertEqual(h.snapshot(root), before)

    def test_create_without_installation_needs_no_tools(self):
        result = static_setup.execute(h.opts("create", "demo", h.repo()), Without("node", "npm"))
        self.assertEqual(result["state"], "created", result)

    def test_present_tools_let_the_run_continue(self):
        runner = Without()
        result = static_setup.execute(h.opts("create", "demo", h.repo(), build=True), runner)
        self.assertEqual(result["state"], "created", result)
        self.assertEqual([name for name, _ in runner.calls], ["install", "build", "check"])

    def test_the_command_to_copy_fits_the_system(self):
        for platform, code, command in (
            ("darwin", "SETUP_TOOLS_MAC", "brew install node"),
            ("win32", "SETUP_TOOLS_WINDOWS", "winget install OpenJS.NodeJS.LTS"),
            ("linux", "SETUP_TOOLS_OTHER", None),
        ):
            with self.assertRaises(Failure) as caught:
                static_setup.require_tools(Without("npm"), platform)
            self.assertEqual(caught.exception.code, code)
            for language in ("de", "en"):
                text = website_messages.message(
                    CONTEXT.texts, caught.exception, language, "website-manager", "setup"
                )
                self.assertIn("22.23.4", text)
                self.assertIn("https://nodejs.org", text)
                self.assertIn("$website-manager:setup", text)
                if command:
                    self.assertIn(f"```bash\n{command}\n```", text)
                else:
                    self.assertNotIn("```", text)

    def test_the_least_version_is_the_one_of_the_site_template(self):
        template = (
            h.helpers.ROOT / "skills/setup/templates/astro-static/package.json.tpl"
        ).read_text()
        self.assertIn(f">={static_setup.NODE_LEAST}", template)


if __name__ == "__main__":
    unittest.main()
