#!/usr/bin/env python3
"""Hash check (R47): skills/<skill>/manifests/<kind>.sync.json names exactly the files of templates/<kind>/sync/. Read-only.
A plugin without such templates has nothing to check. Usage: python3 -B scripts/verify/hashes.py --source <plugin>. Managed by the plugin manager: do not edit."""

import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

from common import failure, finding, run_command

SHA256 = re.compile(r"[0-9a-f]{64}")
KEYS = {"schema_version", "files", "removed"}


def safe(path):
    return (
        isinstance(path, str)
        and path != ""
        and not path.startswith("/")
        and "\\" not in path
        and all(part not in ("", ".", "..") for part in path.split("/"))
    )


def kinds(root):
    """[(skill folder, kind)] of every sync structure: a sync/ folder or a hash file."""
    found = []
    for base in sorted(path for path in (Path(root) / "skills").glob("*") if path.is_dir()):
        names = {path.parent.name for path in base.glob("templates/*/sync")}
        names |= {path.name[: -len(".sync.json")] for path in base.glob("manifests/*.sync.json")}
        found += [(base, name) for name in sorted(names)]
    return found


def counts(parts):
    """The one rule of which entries below sync/ are template files: everything but a compiled-code cache. `setup` applies the
    same rule to the template folder it copies from, so that both report the same."""
    return "__pycache__" not in parts


def linked(path, base):
    """The relative path of the first link on the way from `base` down to `path`, else None."""
    current = Path(base)
    for part in Path(path).relative_to(base).parts:
        current = current / part
        if current.is_symlink():
            return str(current.relative_to(base))
    return None


def scan(sync_dir):
    """Actual files below sync/: ({path: {sha256, executable}}, failures); a link on the way to sync/, a link below it and a special
    file (anything but a regular file or a folder) are failures, found before anything is read."""
    found, problems = {}, []
    base = sync_dir.parents[2]  # skills/<skill>/templates/<kind>/sync
    chain = linked(sync_dir, base)
    if chain:
        return found, [failure("SYNC_FILE_LINK", path=str(sync_dir), file=chain)]
    if not sync_dir.is_dir():
        return found, problems
    for current, directories, names in os.walk(sync_dir):
        for entry in [*directories, *names]:
            full = Path(current) / entry
            relative = str(full.relative_to(sync_dir))
            if full.is_symlink():
                problems.append(failure("SYNC_FILE_LINK", path=str(sync_dir), file=relative))
            elif not (stat.S_ISREG(full.lstat().st_mode) or stat.S_ISDIR(full.lstat().st_mode)):
                problems.append(failure("SYNC_FILE_SPECIAL", path=str(sync_dir), file=relative))
            elif entry in names and counts(full.relative_to(sync_dir).parts):
                mode = full.stat().st_mode
                found[relative] = {
                    "sha256": hashlib.sha256(full.read_bytes()).hexdigest(),
                    "executable": bool(mode & 0o111),
                }
    return found, problems


def render(files, removed):
    return (
        json.dumps(
            {"schema_version": 1, "files": dict(sorted(files.items())), "removed": sorted(removed)},
            indent=2,
        )
        + "\n"
    )


def read_sync(path):
    """(data, failures); a missing file returns (None, []); a link as the file or in its path is a failure."""
    chain = linked(path, path.parents[1])  # skills/<skill>/manifests/<kind>.sync.json
    if chain:
        return None, [failure("SYNC_FILE_LINK", path=str(path.parent), file=chain)]
    if not path.is_file():
        return None, []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None, [failure("FILE_FORMAT_UNSUPPORTED", path=str(path))]
    problems = []
    if not (
        isinstance(data, dict)
        and set(data) == KEYS
        and type(data["schema_version"]) is int
        and data["schema_version"] == 1
        and isinstance(data["files"], dict)
        and isinstance(data["removed"], list)
    ):
        return None, [failure("FILE_FORMAT_UNSUPPORTED", path=str(path))]
    for key, value in data["files"].items():
        if not (
            safe(key)
            and isinstance(value, dict)
            and set(value) == {"sha256", "executable"}
            and isinstance(value["sha256"], str)
            and SHA256.fullmatch(value["sha256"])
            and type(value["executable"]) is bool
        ):
            problems.append(failure("SYNC_ENTRY_INVALID", path=str(path), entry=str(key)))
    if not all(safe(v) for v in data["removed"]) or len(set(data["removed"])) != len(
        data["removed"]
    ):
        problems.append(failure("SYNC_REMOVED_INVALID", path=str(path)))
    return (None if problems else data), problems


def check(root):
    """The failures of every sync structure below `root`; none when all is as the hash files say."""
    problems = []
    for base, name in kinds(root):
        sync_path = base / "manifests" / f"{name}.sync.json"
        data, errors = read_sync(sync_path)
        if data is None and not errors:
            problems.append(failure("SYNC_LIST_MISSING", path=str(sync_path)))
        problems += errors
        if data is None:
            continue
        overlap = sorted(set(data["files"]) & set(data["removed"]))
        if overlap:
            problems.append(
                failure("SYNC_LISTED_AND_REMOVED", path=str(sync_path), files=", ".join(overlap))
            )
        actual, scan_problems = scan(base / "templates" / name / "sync")
        problems += [
            failure(item.code, **dict(item.facts, path=str(sync_path))) for item in scan_problems
        ]
        for path in sorted(set(data["files"]) - set(actual)):
            problems.append(failure("SYNC_FILE_MISSING", path=str(sync_path), file=path))
        for path in sorted(set(actual) - set(data["files"])):
            problems.append(failure("SYNC_FILE_UNLISTED", path=str(sync_path), file=path))
        for path in sorted(set(actual) & set(data["files"])):
            if actual[path]["sha256"] != data["files"][path]["sha256"]:
                problems.append(failure("SYNC_FILE_CHANGED", path=str(sync_path), file=path))
            elif actual[path]["executable"] != data["files"][path]["executable"]:
                problems.append(failure("SYNC_FILE_MODE", path=str(sync_path), file=path))
        if not overlap and sync_path.read_text(encoding="utf-8") != render(
            data["files"], data["removed"]
        ):
            problems.append(failure("SYNC_LIST_FORM", path=str(sync_path)))
    return problems


def add_arguments(parser):
    parser.add_argument("--source", type=Path, default=Path.cwd(), help="Plugin repository root")


def operate(args, language, out):
    root = args.source.resolve()
    problems = check(root)
    result = {
        "valid": not problems,
        "check": "hashes",
        "source": str(root),
        "sync_structures": len(kinds(root)),
        "target_code_executed": False,
    }
    if problems:
        result["errors"] = [finding(item, args.texts, language) for item in problems]
    out.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return bool(problems)


def main(argv=None):
    return run_command(__file__, argv, add_arguments, operate)


if __name__ == "__main__":
    sys.exit(main())
