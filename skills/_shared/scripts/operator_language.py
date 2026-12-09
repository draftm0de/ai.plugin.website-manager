"""Project-scoped operator preference; no global state or language inference."""

import json
import os
import re
import sys
import tempfile
from pathlib import Path


class OperatorLanguageError(ValueError):
    """A failure of this helper with a message code (messages/base) and the facts of its wording."""

    def __init__(self, code, **facts):
        super().__init__(code)
        self.code = code
        self.facts = facts


def preference(root, language=None):
    root = Path(root).absolute()
    path = root / ".project" / "operator.json"
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise OperatorLanguageError("LANGUAGE_PATH_UNSAFE", path=str(path))
    if not root.is_dir():
        raise OperatorLanguageError("LANGUAGE_PROJECT_MISSING")
    if path.parent.exists() and not path.parent.is_dir():
        raise OperatorLanguageError("LANGUAGE_PATH_CONFLICT", path=str(path.parent))
    current = None
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            raise OperatorLanguageError("LANGUAGE_FORMAT_UNSUPPORTED", path=str(path)) from None
        except OSError:
            raise OperatorLanguageError("LANGUAGE_FILE_UNUSABLE", path=str(path)) from None
        if (
            not isinstance(data, dict)
            or set(data) != {"version", "language"}
            or type(data["version"]) is not int
            or data["version"] != 1
        ):
            raise OperatorLanguageError("LANGUAGE_FORMAT_UNSUPPORTED", path=str(path))
        current = data["language"]
        try:
            validate_language(current)
        except OperatorLanguageError:  # the saved value is an unsupported setting, not a wrong call
            raise OperatorLanguageError("LANGUAGE_FORMAT_UNSUPPORTED", path=str(path)) from None
    if language is None:
        return {"operator_language": current, "needs_choice": current is None}
    validate_language(language)
    if current != language:
        try:
            write(path, language)
        except OSError:
            raise OperatorLanguageError("LANGUAGE_FILE_UNUSABLE", path=str(path)) from None
    return {"operator_language": language, "needs_choice": False}


def write(path, language):
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".operator-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump({"version": 1, "language": language}, handle, indent=2)
            handle.write("\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def validate_language(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", value):
        raise OperatorLanguageError("LANGUAGE_TAG_INVALID")


def skill_in(argv):
    """The skill named by --skill in an argument list, before the arguments are parsed."""
    for index, item in enumerate(argv[:-1]):
        if item == "--skill":
            return argv[index + 1]
    return None


def main(argv=None):
    here = Path(
        __file__
    ).resolve()  # the entry file locates its own texts and the plugin it belongs to
    sys.path.insert(0, str(here.parent))
    import messages_base

    argv = sys.argv[1:] if argv is None else argv

    def configure(parser):
        parser.add_argument("--root", required=True)
        parser.add_argument(
            "--set", dest="language", help="Only an explicitly selected operator language"
        )
        parser.add_argument(
            "--skill", help="The skill that calls this helper; named in a failure message"
        )

    def operate(args, language, out):
        try:
            out.write(json.dumps(preference(args.root, args.language)) + "\n")
        except OperatorLanguageError as exc:
            raise messages_base.Failure(exc.code, **exc.facts) from None

    def saved(
        args,
    ):  # the language saved in the project, for a message when the call names none (R26)
        return preference(args.root)["operator_language"]

    return messages_base.run(
        skill_in(argv),
        argv,
        messages_base.plugin_name_from(here),
        sys.stdout,
        sys.stderr,
        configure,
        operate,
        messages_base.Texts(here.parents[1] / "messages"),
        saved_language=saved,
    )


if __name__ == "__main__":
    sys.exit(main())
