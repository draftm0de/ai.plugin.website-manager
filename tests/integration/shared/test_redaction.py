"""R7: every skill that passes tool output on redacts known secret fields before it cuts the text. Fictional secrets."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import audit
import control
import static_setup
from site_common import redact

from tests.support import (
    preview_helpers,  # noqa: F401
    review_helpers,  # noqa: F401  (makes `audit` and the shared package importable)
)
from tests.support import setup_helpers as h

SECRET = 'Authorization: Bearer fake-token-123\n{"api_key": "alpha beta"}'
FRAGMENTS = ("fake-token-123", "alpha", "beta")


class RedactionInEverySkill(unittest.TestCase):
    def assert_hidden(self, text):
        for fragment in FRAGMENTS:
            self.assertNotIn(fragment, text)
        self.assertIn("<redacted>", text)

    def test_review(self):
        self.assert_hidden(audit.tail(SECRET))

    def test_setup(self):
        site = Path(tempfile.mkdtemp()).resolve()
        cfg = {
            "output": "dist",
            "install": "npm install",
            "build": "npm run build",
            "check": "npm run check",
        }
        outcome = static_setup.run_steps(site, cfg, h.FakeRunner(install=(True, 1, SECRET)))
        self.assert_hidden("\n".join(outcome["tail"]))

    def test_preview(self):
        log = Path(tempfile.mkdtemp()).resolve() / "preview.log"
        log.write_text(SECRET + "\n")
        with mock.patch.object(control, "check_state_area"):
            self.assert_hidden("\n".join(control.log_tail(log)))

    def test_the_text_is_redacted_before_it_is_cut(self):
        text = "TOKEN=" + "s" * (redact.TAIL + 100)
        self.assertEqual(redact.tail(text), "TOKEN=<redacted>")


if __name__ == "__main__":
    unittest.main()
