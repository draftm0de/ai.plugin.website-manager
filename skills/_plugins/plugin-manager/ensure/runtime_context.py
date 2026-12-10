"""The one context of a plugin's runtime scripts: where the data they read from their parent lies, the message texts and
the name of the running plugin.

No script keeps a location in a module global and none has a default context: every function that needs it receives it
as a required parameter `ctx`. The entry file of a command line resolves it once through `resolve`, from its own
location; code callers, tests included, build their own. The shipped command lines have no option for it. Shared scripts
are code, never part of the context: the entry file makes its scripts folders importable and the scripts import each other."""

from pathlib import Path

import messages_base


class Context:
    """data: the parent data (templates), `skills/_shared` in production, which a
    plugin need not have; plugin_root: the root of the running plugin
    (never a target); texts: the message texts; plugin: the name of the running plugin. Every part is required."""

    def __init__(self, data, plugin_root, texts, plugin):
        self.data = Path(data).resolve()
        self.templates = self.data / "templates"
        self.plugin_root = Path(plugin_root).resolve()
        self.texts = texts
        self.plugin = plugin


class Failure(messages_base.Failure, ValueError):
    """A failure with a message code and the facts the wording needs. Still a ValueError for existing handlers; its own text
    is technical (code and detail), the wording a person reads is built from the context's texts."""

    def __init__(self, code, **facts):
        super().__init__(code, **{key: str(value) for key, value in facts.items()})

    def __str__(self):
        return self.code + (" [" + self.facts["detail"] + "]" if "detail" in self.facts else "")


def resolve(entry_file, data=None, plugin_root=None, texts=None, plugin=None):
    """The context of one call, from the location of the entry file (its `__file__`). The one place where a location is found.
    The other arguments let a code caller replace a part with its own data; the command line passes none of them."""
    here = Path(entry_file).resolve()
    skills = next(folder for folder in here.parents if (folder / messages_base.HOME).is_dir())
    shared = skills / "_shared"  # the plugin's own; it may be missing
    return Context(
        data if data is not None else shared,
        plugin_root if plugin_root is not None else skills.parent,
        texts if texts is not None else messages_base.Texts.of(skills),
        plugin if plugin is not None else messages_base.plugin_name_from(here),
    )
