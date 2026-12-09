#!/usr/bin/env python3
"""Build the hash files of sync templates (R16): skills/<skill>/manifests/<kind>.sync.json from templates/<kind>/sync/,
keeping the `removed` entries. A plugin without such templates has nothing to build. Managed by the plugin manager: do not edit."""

import json
import os
import stat
import sys
import tempfile
from pathlib import Path


def build(root):
    """Writes the hash files only when every kind can be built; returns the failures that stopped the run (a failure of a file
    stays a failure, nothing is guessed) and the paths written. A failed write restores what was written before."""
    from common import failure
    from hashes import kinds, read_sync, render, scan

    problems, planned = [], []
    for base, name in kinds(root):
        sync_path = base / "manifests" / f"{name}.sync.json"
        old, errors = read_sync(sync_path)
        removed = old["removed"] if old else []
        if errors:
            problems += errors
            continue
        files, scan_problems = scan(base / "templates" / name / "sync")
        problems += [
            failure(item.code, **dict(item.facts, path=str(sync_path))) for item in scan_problems
        ]
        both = sorted(set(files) & set(removed))
        if both:
            problems.append(
                failure("SYNC_LISTED_AND_REMOVED", path=str(sync_path), files=", ".join(both))
            )
        if scan_problems or both:
            continue
        text = render(files, removed)
        if not sync_path.exists() or sync_path.read_text(encoding="utf-8") != text:
            planned.append((sync_path, text.encode("utf-8")))
    if problems:
        return problems, []
    done = []
    try:
        for sync_path, content in planned:
            before = (
                (sync_path.read_bytes(), stat.S_IMODE(sync_path.stat().st_mode))
                if sync_path.exists()
                else None
            )
            sync_path.parent.mkdir(parents=True, exist_ok=True)
            replace(sync_path, content, before[1] if before else new_file_mode())
            done.append((sync_path, before))
    except BaseException:
        try:
            for sync_path, before in reversed(done):
                if before:
                    replace(sync_path, *before)
                else:
                    sync_path.unlink()
        except OSError:
            raise failure("UNKNOWN", changed="unsure") from None
        raise
    return [], [path.relative_to(root).as_posix() for path, _ in planned]


def new_file_mode():
    mask = os.umask(0)
    os.umask(mask)
    return 0o666 & ~mask


def replace(path, content, mode):
    """The file with this content and mode, in one step; no temporary file stays behind."""
    descriptor, temporary = tempfile.mkstemp(prefix=".sync-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def add_arguments(parser):
    parser.add_argument(
        "--source",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Plugin root (default: this repository)",
    )


def notice(texts, language, name, **facts):
    """A sentence of the section `notices` of the managed base texts, in the language of the call."""
    from messages_base import pick_language

    data = json.loads(
        (texts.folder / "base" / (pick_language(language) + ".json")).read_text(encoding="utf-8")
    )
    return data["notices"][name].format(**facts)


def operate(args, language, out):
    from common import finding

    problems, written = build(args.source.resolve())
    language = args.failure_language
    for label in written:
        out.write(notice(args.texts, language, "hashes_written", path=label) + "\n")
    for problem in problems:
        sys.stderr.write(finding(problem, args.texts, language) + "\n\n")
    return bool(problems)


def main(argv=None):
    # the command frame and the texts are located from the check scripts beside this one
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent / "verify"))
    from common import run_command

    return run_command(
        Path(__file__).resolve().parent / "verify" / "hashes.py", argv, add_arguments, operate
    )


if __name__ == "__main__":
    sys.exit(main())
