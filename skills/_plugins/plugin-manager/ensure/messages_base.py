"""Layout of failure messages and access to the message texts. Part of
skills/_plugins/plugin-manager/ensure, which comes from the plugin manager and is identical in every plugin: change nothing
here, the next setup replaces it.

This module is the only place that builds the layout of a failure message. The wording is data:

    skills/_plugins/plugin-manager/ensure/texts/    the layout and what ensure itself says; comes with this folder
    skills/_shared/messages/plugin/                 the plugin's own texts; optional, never touched by the plugin manager

Both hold de.json, en.json and neutral.json. An own file may add `failures` (code: cause, fix and optionally after) and
further sections, and neutral.json may add `commands` (code: shell lines); an own entry replaces the shipped one of the
same code. The layout is never replaced. A plugin raises Failure with a code and facts and calls render_failure; it never
builds the layout itself."""

import argparse
import json
import sys
from pathlib import Path

LANGUAGES = ("en", "de")
DEFAULT_LANGUAGE = "en"
HOME = Path("_plugins/plugin-manager/ensure")  # where this folder lies below skills/


class Failure(Exception):
    """A failure a person can reach: a catalogue code plus the facts of its wording."""

    def __init__(self, code, **facts):
        super().__init__(code)
        self.code = code
        self.facts = facts


def pick_language(tag):
    """The catalogue language of a language tag (de, en-GB, pt-BR); anything else falls back to English."""
    if isinstance(tag, str):
        primary = tag.split("-")[0].lower()
        if primary in LANGUAGES:
            return primary
    return DEFAULT_LANGUAGE


def saved_language_in(root):
    """The operator language saved in a project folder, else None. Reads only."""
    try:
        return json.loads((Path(root) / ".plugins" / "operator.json").read_text(encoding="utf-8"))[
            "language"
        ]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def plugin_name_from(entry_file):
    """The name of the running plugin from its plugin.json, found from the location of an entry file.
    A local Codex package holds only .codex-plugin/plugin.json.
    Allowed use of the file location: the name is never a constant."""
    for folder in Path(entry_file).resolve().parents:
        for relative in ("plugin.json", ".claude-plugin/plugin.json", ".codex-plugin/plugin.json"):
            path = folder / relative
            if path.is_file():
                try:
                    name = json.loads(path.read_text(encoding="utf-8")).get("name")
                except (OSError, ValueError, AttributeError):
                    name = None
                if isinstance(name, str) and name:
                    return name
    return None


LAYOUT_KEYS = ("failed", "stopped", "then", "nothing", "unsure")
# The one wording in code: used only when the text files themselves are missing or damaged.
EMERGENCY = (
    "The {action} action could not be completed, because the message texts of the plugin cannot be read. "
    "Whether anything was changed is not known."
)
EMERGENCY_FIX = "Please update or reinstall the plugin and open a new session."


class TextsError(ValueError):
    """A text file is missing or has a format this version does not read."""


class Texts:
    """The message texts of one plugin: the context every message is built from. `shipped` is the folder of the texts that
    come with ensure, `own` that of the plugin's own texts, which may be missing or None. Both are always given: the entry
    file of a command line locates them, code callers, tests included, pass their own. Reads only."""

    def __init__(self, shipped, own):
        self.shipped = Path(shipped)
        self.own = None if own is None else Path(own)

    @classmethod
    def of(cls, skills):
        """The texts of the plugin whose folder skills is `skills`."""
        return cls(Path(skills) / HOME / "texts", Path(skills) / "_shared" / "messages" / "plugin")

    def _read(self, path, required=True):
        if not required and not path.exists():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise TextsError(str(path)) from exc
        if not isinstance(data, dict):
            raise TextsError(str(path))
        return data

    def _shipped(self, language):
        return self._read(self.shipped / (pick_language(language) + ".json"))

    def _own(self, language):
        if self.own is None or not self.own.is_dir():
            return {}
        data = self._read(self.own / (pick_language(language) + ".json"))
        if "layout" in data:  # the layout is managed
            raise TextsError(str(self.own))
        return data

    def layout(self, language):
        found = self._shipped(language).get("layout")
        if not isinstance(found, dict) or any(
            not isinstance(found.get(key), str) for key in LAYOUT_KEYS
        ):
            raise TextsError("layout")  # caught here
        return found

    def failures(self, language):
        """{code: entry}; an own entry replaces the shipped entry of the same code as a whole."""
        found = {}
        for data in (self._shipped(language), self._own(language)):
            entries = data.get("failures", {})
            if not isinstance(entries, dict) or any(
                not isinstance(entry, dict)
                or not isinstance(entry.get("cause"), str)
                or not isinstance(entry.get("fix"), str)
                for entry in entries.values()
            ):
                raise TextsError("failures")  # caught here
            found.update(entries)
        return found

    def findings(self, language):
        """{code: wording} of the findings of a plugin's checks: the section `findings` of its own texts."""
        found = self._own(language).get("findings")
        if not isinstance(found, dict) or any(not isinstance(text, str) for text in found.values()):
            raise TextsError(str(self.own))
        return found

    def section(self, name, language):
        """Any other part of the plugin's own texts of one language."""
        data = self._own(language)
        if name not in data:
            raise TextsError(name)
        return data[name]

    def neutral(self, name, default=None):
        """A part of the neutral texts, what is the same in every language, such as shell commands: neutral.json of the
        shipped and of the own texts. Mappings are merged by key and an own entry replaces the shipped entry."""
        files = [self.shipped / "neutral.json"]
        if self.own is not None:
            files.append(self.own / "neutral.json")
        found = [
            data[name]
            for data in (self._read(path, required=False) for path in files)
            if name in data
        ]
        if not found:
            if default is None:
                raise TextsError(name)
            return default
        if all(isinstance(part, dict) for part in found):
            return {key: value for part in found for key, value in part.items()}
        return found[-1]


def render_failure(
    texts, code, language, plugin, skill, changed=None, stopped=False, unsure=False, **facts
):
    """The finished two-paragraph message from `texts`. A code without an entry is reported as not known.
    `changed` is the sentence about what was already changed; without it the message says that nothing was changed, or,
    with `unsure`, that this is not known. A code with commands in a neutral.json ends its request with a colon, the
    commands stand in one code block and the remaining sentences follow it."""
    try:
        return _build(
            texts, code, pick_language(language), plugin, skill, changed, stopped, unsure, facts
        )
    except (TextsError, KeyError, IndexError, ValueError, TypeError, AttributeError):
        first = EMERGENCY.format(action=skill or "language")
        again = (
            " Then call /{0}:{1} (in Codex: ${0}:{1}) again.".format(plugin, skill)
            if plugin and skill
            else ""
        )
        return first + "\n\n" + EMERGENCY_FIX + again


def _build(texts, code, language, plugin, skill, changed, stopped, unsure, facts):
    entries = texts.failures(language)
    if code not in entries:
        code, facts = "UNKNOWN", {}
    layout, entry = texts.layout(language), entries[code]
    values = _Facts(dict(facts, plugin=plugin or "", skill=skill or ""))
    first = layout["stopped" if stopped else "failed"].format(
        action=skill or "language",
        cause=entry["cause"].format_map(values),
        changed=changed or layout["unsure" if unsure else "nothing"],
    )
    request = entry["fix"].format_map(values)
    rest = [entry["after"].format_map(values)] if entry.get("after") else []
    if plugin and skill:
        rest.append(layout["then"].format(plugin=plugin, skill=skill))
    commands = texts.neutral("commands", {}).get(code)
    if commands:
        block = "\n".join(line.format_map(values) for line in commands)
        return "\n\n".join(
            [first, request + ":\n\n```bash\n" + block + "\n```"]
            + ([" ".join(rest)] if rest else [])
        )
    return first + "\n\n" + " ".join([request + "."] + rest)


def finding_text(texts, code, language, /, **facts):
    """The wording of one finding of a check in the language, its placeholders filled from the facts; a code without wording is
    a damaged text file (TextsError), never a free text."""
    entries = texts.findings(pick_language(language))
    if code not in entries:
        raise TextsError(code)
    return entries[code].format_map(_Facts(facts))


class _Facts(dict):
    def __missing__(self, key):
        return "{" + key + "}"


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Failure("ARGS_INVALID")


def language_in(argv):
    """The message language named by --message-language in an argument list, before the arguments are parsed."""
    for index, item in enumerate(argv[:-1]):
        if item == "--message-language":
            return pick_language(argv[index + 1])
    return DEFAULT_LANGUAGE


def _flag(value):
    return value is True or value in ("True", "true", "1")


def failure_message(texts, failure, language, plugin, skill, changed=None):
    """The finished message of a Failure. Its facts may carry `changed` (what was already changed: `none`, `unsure` or a key of
    the plugin's own section `changed`; the call may name it too), `stopped` and `unsure`; every other fact is for the wording.
    A cause that is not known says that it is not known whether anything changed unless the call knows better."""
    facts = dict(failure.facts)
    changed = facts.pop("changed", None) or changed
    stopped, unsure = _flag(facts.pop("stopped", None)), _flag(facts.pop("unsure", None))
    sentence = None
    if changed not in (None, "none", "unsure"):
        try:
            sentence = texts.section("changed", pick_language(language))[changed]
        except (TextsError, KeyError, TypeError):
            sentence = None  # render_failure words the rest
    known = changed == "none" or sentence is not None
    return render_failure(
        texts,
        failure.code,
        language,
        plugin,
        skill,
        changed=sentence,
        stopped=stopped,
        unsure=unsure or changed == "unsure" or (failure.code == "UNKNOWN" and not known),
        **facts,
    )


def run(skill, argv, plugin, out, err, configure, body, texts, saved_language=None):
    """The command frame every skill script uses: parse the arguments (a bad call is ARGS_INVALID), run
    body(args, language, out) and print a failure as its finished message on `err`. Returns the exit status (0 or 1; 1 also
    when body returns something true, for a check that answers with its findings as a result).
    The message language is --message-language, else what `saved_language(args)` returns (the operator language saved in
    the project), else English. A call may name what it already changed with an option `changed` of its own (configure adds it).
    Anything that is not a Failure is reported as not known; no raw error text or traceback reaches the person."""
    language, args = language_in(argv), None
    try:
        parser = _Parser(prog=skill, add_help=False)
        parser.add_argument("--message-language")
        configure(parser)
        for action in parser._actions:  # the option stands before or after a subcommand
            if isinstance(action, argparse._SubParsersAction):
                for subparser in action.choices.values():
                    subparser.add_argument("--message-language", default=argparse.SUPPRESS)
        args = parser.parse_args(argv)
        if args.message_language:
            language = pick_language(args.message_language)
        elif saved_language is not None:
            try:
                language = pick_language(saved_language(args))
            except Exception:
                language = DEFAULT_LANGUAGE
        return (
            1 if body(args, language, out) else 0
        )  # a check with findings answers with its result and returns 1
    except Failure as failure:
        raised = failure
    except Exception:
        raised = Failure("UNKNOWN")
    err.write(
        failure_message(texts, raised, language, plugin, skill, getattr(args, "changed", None))
        + "\n"
    )
    return 1


def main(argv, out, err, texts, plugin):
    """The finished "cause not known" message for a failure no script reported (a command of the host failed):
    python3 -B messages_base.py --skill <skill> [--message-language <tag>]. The model writes it unchanged."""
    language = language_in(argv)
    try:
        parser = _Parser(prog="messages_base", add_help=False)
        parser.add_argument("--skill", required=True)
        parser.add_argument("--message-language")
        args = parser.parse_args(argv)
    except Failure as failure:
        err.write(render_failure(texts, failure.code, language, plugin, None) + "\n")
        return 1
    language = pick_language(args.message_language)
    out.write(render_failure(texts, "UNKNOWN", language, plugin, args.skill, unsure=True) + "\n")
    return 0


if __name__ == "__main__":
    here = Path(
        __file__
    ).resolve()  # the entry file locates its own texts and the plugin it belongs to
    sys.exit(
        main(
            sys.argv[1:],
            sys.stdout,
            sys.stderr,
            Texts.of(here.parents[3]),
            plugin_name_from(here),
        )
    )
