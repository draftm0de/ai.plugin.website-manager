#!/usr/bin/env python3
"""Conventions check of a plugin (R32): command files, one message layout, a wording per failure code in every language and test folders. Read-only.
Usage: python3 -B scripts/verify/conventions.py --source <plugin>. Managed by the plugin manager: do not edit."""

import json
import re
import sys
from pathlib import Path

from common import Problems, failure, outcome, run_command

LAYOUT_PHRASES = (
    "could not be completed" + ", because",
    "was stopped" + ", because",  # written in two pieces: this file builds no message
    "konnte nicht abgeschlossen werden" + ", weil",
    "wurde abgebrochen" + ", weil",
)


TEST_FOLDERS = {"unit", "integration", "contracts", "behavior", "native", "fixtures", "support"}


MESSAGES = "skills/_shared/messages"


# The texts that come with ensure (from the plugin manager), then base/ (managed) and plugin/ (own).
TEXT_FOLDERS = (
    "skills/_plugins/plugin-manager/ensure/texts",
    MESSAGES + "/base",
    MESSAGES + "/plugin",
)


LANGUAGES = ("de", "en")


PLACEHOLDER = re.compile(r"\{[a-z_]+\}")


CODE_USE = re.compile(r"""(?:Failure|failure|OperatorLanguageError)\(\s*(['"])([A-Za-z0-9_]+)\1""")
CODE_USE_GROUP = 2  # the code is the second group of CODE_USE


FREE_TEXT_RAISE = re.compile(
    r"""\braise\s+(?![\w.]*(?<![\w])(?:Failure|failure|OperatorLanguageError)\()[A-Za-z_][\w.]*\(\s*[fF]?['"]"""
)  # any exception class; the text may start on the next line


CAUGHT_HERE = "# caught here"


def free_text_raises(root, texts):
    """The raises of a free text in runtime code: a person reaches a failure only with a code (coding.md, Failures). A
    raise that the same script catches and turns into a coded failure says so with `# caught here` on its line. Test code (a
    `tests` folder, also inside the templates) is no runtime code; every other shipped script, check scripts and templates included, is."""
    found = []
    for path, text in texts.items():
        parts = path.relative_to(root).parts
        if "tests" in parts:
            continue
        lines = text.splitlines()
        for match in FREE_TEXT_RAISE.finditer(text):
            number = text.count("\n", 0, match.start()) + 1
            if CAUGHT_HERE not in lines[number - 1]:
                found.append(str(path.relative_to(root)) + ":" + str(number))
    return found


def wording(root, problems):
    """The failure codes with a wording in every language, read from every folder of TEXT_FOLDERS that exists."""
    found = {language: {} for language in LANGUAGES}
    for part in TEXT_FOLDERS:
        folder = root / part
        if not folder.is_dir():
            continue
        entries = {}
        for language in LANGUAGES:
            relative = part + "/" + language + ".json"
            try:
                data = json.loads((root / relative).read_text(encoding="utf-8"))
                failures = data.get("failures", {})
                entries[language] = {
                    code: [
                        sorted(set(PLACEHOLDER.findall(entry.get(key, ""))))
                        for key in ("cause", "fix", "after")
                    ]
                    for code, entry in failures.items()
                    if isinstance(entry["cause"], str) and isinstance(entry["fix"], str)
                }
                if len(entries[language]) != len(failures):
                    raise ValueError(relative)
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                problems.append(failure("MESSAGE_TEXTS_UNREADABLE", path=str(root / relative)))
                continue
            if part == MESSAGES + "/plugin" and "layout" in data:
                problems.append(failure("MESSAGE_LAYOUT_OWN", path=str(root / relative)))
            found[language].update(entries[language])
        if len(entries) == len(LANGUAGES):
            first, second = (entries[language] for language in LANGUAGES)
            for code in sorted(set(first) | set(second)):
                if code not in first or code not in second:
                    problems.append(
                        failure(
                            "FAILURE_CODE_LANGUAGE",
                            failure_code=code,
                            folder=str(folder),
                        )
                    )
                elif first[code] != second[code]:
                    problems.append(
                        failure(
                            "FAILURE_CODE_PLACEHOLDERS",
                            failure_code=code,
                            folder=str(folder),
                        )
                    )
    return set.intersection(*(set(entries) for entries in found.values()))


def conventions(root):
    """R32: what the standards fix mechanically, read from the files without running anything: a command file for
    every skill, the failure layout in one place, a wording per failure code in every language, no failure as free text and the test folders by type."""
    problems = []
    skills = sorted(path.parent.name for path in (root / "skills").glob("*/SKILL.md"))
    for name in (
        skills if len(skills) > 1 else ()
    ):  # a plugin with exactly one skill needs no command file
        if not (root / "commands" / (name + ".md")).is_file():
            problems.append(
                failure(
                    "COMMAND_FILE_MISSING",
                    skill_name=name,
                    path=str(root / "commands" / (name + ".md")),
                )
            )
    sources = [
        path
        for path in sorted((root / "skills").rglob("*.py"))
        if "__pycache__" not in path.parts and not path.is_symlink()
    ]
    texts = {path: path.read_text(encoding="utf-8", errors="replace") for path in sources}
    for path, text in texts.items():
        if path.name != "messages_base.py" and any(phrase in text for phrase in LAYOUT_PHRASES):
            problems.append(failure("FAILURE_LAYOUT_REBUILT", path=str(path)))
    free = free_text_raises(root, texts)
    if free:
        problems.append(failure("FAILURE_RAISED_FREE", places=", ".join(free)))
    codes = sorted(
        {
            found.group(CODE_USE_GROUP)
            for text in texts.values()
            for found in CODE_USE.finditer(text)
        }
    )
    worded = wording(root, problems)
    missing = [code for code in codes if code not in worded]
    if missing:
        problems.append(
            failure(
                "FAILURE_WORDING_MISSING",
                codes=", ".join(missing),
                path=str(root / "skills/_shared/messages"),
            )
        )
    tests = root / "tests"
    if tests.is_dir():
        for entry in sorted(tests.iterdir()):
            if (
                entry.is_dir()
                and entry.name not in TEST_FOLDERS
                and entry.name != "__pycache__"
                and not entry.name.startswith(".")
            ):
                problems.append(failure("TEST_FOLDER_UNKNOWN", path=str(entry)))
        for test in sorted(tests.rglob("test_*.py")):
            if "__pycache__" in test.parts:
                continue
            folder = test.parent
            while folder != root:
                if not (folder / "__init__.py").is_file():
                    problems.append(failure("TEST_INIT_MISSING", path=str(folder)))
                    break
                folder = folder.parent
    if problems:
        unique = {
            (item.code, tuple(sorted(item.facts.items()))): item for item in problems
        }  # the same problem once
        raise Problems([unique[key] for key in sorted(unique)])


def add_arguments(parser):
    parser.add_argument("--source", type=Path, default=Path.cwd(), help="Project repository root")


def operate(args, language, out):
    result = outcome("conventions", args.source, conventions, args.texts, language)
    out.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return not result["valid"]


def main(argv=None):
    return run_command(__file__, argv, add_arguments, operate)


if __name__ == "__main__":
    sys.exit(main())
