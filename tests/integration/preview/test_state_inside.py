"""R10: the state of the preview never lies inside the website project or the installed plugin."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import control
from messages_base import Failure

from tests.support import preview_helpers  # noqa: F401  (makes `control` importable)
from tests.support.context import CONTEXT


class StateOutsideTests(unittest.TestCase):
    def test_a_state_folder_inside_project_or_plugin_is_refused_and_not_created(self):
        root = Path(tempfile.mkdtemp()).resolve()
        for inside in (root / ".state", root, CONTEXT.root / ".state-of-a-test"):
            existed = inside.exists()
            with (
                mock.patch.dict(os.environ, {"WEBSITE_MANAGER_STATE_DIR": str(inside)}),
                self.assertRaises(Failure) as stop,
            ):
                control.ensure_state_dir(CONTEXT, root)
            self.assertEqual(
                (stop.exception.code, inside.exists()), ("PREVIEW_STATE_INSIDE", existed)
            )


if __name__ == "__main__":
    unittest.main()
