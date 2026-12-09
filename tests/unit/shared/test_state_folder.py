"""R10, R15: where the runtime keeps its state outside the project. The names are literals on purpose."""

import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import edit  # noqa: E402

from tests.support import edit_helpers  # noqa: F401  (puts skills/edit/scripts on sys.path)
from tests.support.context import CONTEXT  # noqa: E402

TEMP = "/fictional/temp"


def environment(**extra):
    env = {k: v for k, v in os.environ.items() if k != "WEBSITE_MANAGER_STATE_DIR"}
    env.update(extra)
    return mock.patch.dict(os.environ, env, clear=True)


class StateFolder(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.object(tempfile, "tempdir", TEMP)
        patch.start()
        self.addCleanup(patch.stop)

    def test_preview_state_lies_in_the_temp_folder_website_manager(self):
        with environment():
            self.assertEqual(CONTEXT.preview_state, Path("/fictional/temp/website-manager"))

    def test_the_variable_overrides_the_preview_state_folder(self):
        with environment(WEBSITE_MANAGER_STATE_DIR="/fictional/state"):
            self.assertEqual(CONTEXT.preview_state, Path("/fictional/state"))

    def test_an_empty_variable_does_not_override(self):
        with environment(WEBSITE_MANAGER_STATE_DIR=""):
            self.assertEqual(CONTEXT.preview_state, Path("/fictional/temp/website-manager"))

    def test_the_edit_backup_area_ignores_the_variable(self):
        root = Path("/fictional/project")
        with environment(WEBSITE_MANAGER_STATE_DIR="/fictional/state"):
            self.assertEqual(
                edit.own_parent(CONTEXT, root),
                Path("/fictional/temp/website-manager")
                / hashlib.sha256(b"/fictional/project").hexdigest()[:12],
            )


if __name__ == "__main__":
    unittest.main()
