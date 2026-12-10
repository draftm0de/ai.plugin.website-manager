"""The one context of a run: where the plugin lies and what it is called (standards/coding.md).

An entry script builds the default context from its own location (`context_from(__file__)`) and passes it on; code callers, tests
included, pass other data. No command line has an option for it. Shared scripts are code and never part of the context.
"""

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from messages_base import Failure, Texts, plugin_name_from

STATE_VARIABLE = "WEBSITE_MANAGER_STATE_DIR"  # overrides the state folder of `preview` (R10)


@dataclass(frozen=True)
class Context:
    root: Path  # the plugin root, where plugin.json lies; never a place for state or backups
    plugin: str = None  # its name from plugin.json; None when the installation names none
    font_source: str = "https://raw.githubusercontent.com/google/fonts/main/ofl"  # the OFL fonts of Google Fonts (R48)

    @property
    def schema(self) -> Path:
        return self.root / "skills" / "_shared" / "resources" / "website.schema.json"

    @property
    def texts(self) -> Texts:
        """The message texts of the plugin (.plugins/plugin-manager/docs/standards/messages.md)."""
        return Texts(self.root / "skills" / "_shared" / "messages")

    @property
    def fonts(self) -> Path:
        return self.root / "skills" / "_shared" / "resources" / "fonts"

    def templates(self, skill: str) -> Path:
        return self.root / "skills" / skill / "templates"

    @property
    def name(self) -> str:
        """The plugin name where the runtime needs it for its own folders and entries; without it nothing is guessed."""
        if not self.plugin:
            raise Failure("PLUGIN_INCOMPLETE", path=str(self.root / "plugin.json"))
        return self.plugin

    @property
    def temp_area(self) -> Path:
        """The folder of this plugin below the system temp folder."""
        return Path(tempfile.gettempdir()) / self.name

    @property
    def preview_state(self) -> Path:
        override = os.environ.get(STATE_VARIABLE)
        return Path(override) if override else self.temp_area


def context_from(entry_file) -> Context:
    """The default context of an entry file at <root>/skills/<folder>/scripts/<file>."""
    return Context(Path(entry_file).resolve().parents[3], plugin_name_from(entry_file))
