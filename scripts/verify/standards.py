#!/usr/bin/env python3
"""Standards check: the managed standards and AGENTS.md are present, unchanged and not copied (R27, R28, R41). Read-only.
Usage: python3 -B scripts/verify/standards.py --source <repository>. Managed by the plugin manager: do not edit."""

import hashlib
import json
import sys
from pathlib import Path

from common import Problems, failure, kind_of, outcome, run_command, strict_json

# The managed standard files of each kind, what the managed AGENTS.md must name, and the files that never copy them.
STANDARDS = {
    "plugin": (
        tuple(
            ".plugins/plugin-manager/docs/standards/" + n + ".md"
            for n in ("coding", "messages", "testing", "skills", "documents")
        ),
        ".plugins/plugin-manager/docs/standards",
        ("SCOPE.md", "CUSTOM.AGENTS.md"),
    ),
    "marketplace": (("SCOPE.md",), "SCOPE.md", ("CUSTOM.AGENTS.md",)),
}  # R41: its scope is its standard


def recorded_hashes(root):
    """{path: {sha256}} of the managed files as the plugin's committed skeleton lock records their source; empty when
    there is no readable lock (setup reports a damaged one)."""
    found = {}
    for lock in sorted((root / ".project/plugins").glob("*/skeleton.json")):
        if lock.is_symlink():
            continue
        try:
            files = strict_json(lock.read_text(encoding="utf-8"), lock)["files"]
            found.update(
                {
                    path: {"sha256": entry["source_hash"]}
                    for path, entry in files.items()
                    if entry.get("source_hash")
                }
            )
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return found


def standards(root, kind, managed):
    """R27/R28/R41: the managed standards of the kind and the managed AGENTS.md are in the repository, unchanged, and not
    copied into SCOPE.md or CUSTOM.AGENTS.md. `managed` is the context: the files of the kind with their hashes
    ({path: {'sha256': ...}}), a required parameter without a default: the Manager's own runtime reads it from its manifests, the
    command line of a copy of this script inside a repository (for example in CI) passes what setup recorded in the committed lock."""
    files, named, writable = STANDARDS[kind]
    problems = []
    known = managed
    texts = []
    for name in files:
        path = root / name
        if path.is_symlink() or not path.is_file():
            problems.append(failure("MANAGED_FILE_MISSING", path=str(path)))
            continue
        data = path.read_bytes()
        texts.append(data.decode("utf-8", "replace"))
        expected = known.get(name, {}).get("sha256")
        if expected and hashlib.sha256(data).hexdigest() != expected:
            problems.append(failure("MANAGED_FILE_CHANGED", path=str(path)))
    agents = root / "AGENTS.md"
    agents_data = agents.read_bytes() if agents.is_file() and not agents.is_symlink() else None
    if agents_data is None:
        problems.append(failure("MANAGED_FILE_MISSING", path=str(agents)))
    else:
        expected = known.get("AGENTS.md", {}).get("sha256")
        if expected and hashlib.sha256(agents_data).hexdigest() != expected:
            problems.append(failure("MANAGED_FILE_CHANGED", path=str(agents)))
        if named.encode() not in agents_data:
            problems.append(failure("AGENTS_READING_MISSING", path=str(agents), named=named))
    own = [root / name for name in writable]
    own_texts = {
        path.name: path.read_text(encoding="utf-8", errors="replace")
        for path in own
        if path.is_file() and not path.is_symlink()
    }
    copied = [
        (name, line.strip())
        for text in texts
        for line in text.splitlines()
        if len(line.strip()) >= 60
        for name, own_text in own_texts.items()
        if line.strip() in own_text
    ]
    if copied:
        problems.append(
            failure(
                "STANDARD_TEXT_COPIED",
                path=str(root / copied[0][0]),
                line=copied[0][1][:60] + "...",
            )
        )
    if problems:
        raise Problems(problems)


def add_arguments(parser):
    parser.add_argument("--source", type=Path, default=Path.cwd(), help="Project repository root")
    parser.add_argument("--kind", choices=["auto", "plugin", "marketplace"], default="auto")


def operate(args, language, out):
    result = outcome(
        "standards",
        args.source,
        lambda root: standards(root, kind_of(root, args.kind), recorded_hashes(root)),
        args.texts,
        language,
    )
    out.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return not result["valid"]


def main(argv=None):
    return run_command(__file__, argv, add_arguments, operate)


if __name__ == "__main__":
    sys.exit(main())
