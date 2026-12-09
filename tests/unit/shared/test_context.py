"""R10, R15: the one context of a run. Where the plugin lies and its name come from the entry file, nothing else is a constant."""

import json
import tempfile
import unittest
from pathlib import Path

from messages_base import Failure  # noqa: E402
from site_common.context import context_from  # noqa: E402

from tests.support.context import CONTEXT
from tests.support.projects import ROOT

ENTRIES = (
    "_shared/scripts/which_site.py",
    "_shared/scripts/flow.py",
    "_shared/scripts/gate.py",
    "setup/scripts/site_setup.py",
    "preview/scripts/preview.py",
    "preview/scripts/control.py",
    "review/scripts/audit.py",
    "edit/scripts/edit.py",
)


def fictional_plugin(manifest):
    root = Path(tempfile.mkdtemp()).resolve()
    if manifest is not None:
        (root / "plugin.json").write_text(json.dumps(manifest))
    return context_from(root / "skills" / "preview" / "scripts" / "control.py")


class DefaultContext(unittest.TestCase):
    def test_every_entry_file_gives_the_same_context_of_this_repository(self):
        for entry in ENTRIES:
            context = context_from(ROOT / "skills" / entry)
            self.assertEqual((context.root, context.plugin), (ROOT, "website-manager"), entry)

    def test_schema_and_templates_lie_below_the_plugin_root(self):
        self.assertEqual(CONTEXT.schema, ROOT / "skills/_shared/resources/website.schema.json")
        self.assertEqual(CONTEXT.templates("setup"), ROOT / "skills/setup/templates")

    def test_a_renamed_plugin_takes_its_own_folder_without_a_change_in_the_code(self):
        context = fictional_plugin({"name": "other-plugin"})
        self.assertEqual(context.temp_area, Path(tempfile.gettempdir()) / "other-plugin")

    def test_a_plugin_that_names_itself_nowhere_gets_no_guessed_folder(self):
        context = fictional_plugin(None)
        with self.assertRaises(Failure) as caught:
            context.temp_area
        self.assertEqual(
            (caught.exception.code, caught.exception.facts["path"]),
            ("PLUGIN_INCOMPLETE", str(context.root / "plugin.json")),
        )


if __name__ == "__main__":
    unittest.main()
