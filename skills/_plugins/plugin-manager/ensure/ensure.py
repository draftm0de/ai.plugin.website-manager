#!/usr/bin/env python3
"""Bring into a repository what a skill needs, from the template folders of the running plugin (R63).

    ensure.py --skill <name> --target <repository> [--only <path prefix> ...] [--apply]

Templates lie in skills/_shared/templates (every skill) and skills/<skill>/templates. The folder below names the kind, the
path below it is the path in the repository:

    seed/     created when missing, never overwritten
    sync/     created when missing, overwritten when content or executable bit differ
    section/  only the section of this plugin, between its markers, is added or updated; {plugin} stands for its name

Without --apply nothing is written and one line per file says what would happen; no line means nothing is to do. With
--apply the whole change is written or none of it. The folder of this script, skills/_plugins/plugin-manager/ensure, is
meant to be copied into other plugins unchanged and needs nothing outside itself; the templates and own texts of a plugin
in skills/_shared are optional. Where a plugin puts its own texts says messages_base.py."""

import os
import re
import sys
import tempfile
from pathlib import Path

KINDS = ("seed", "sync", "section")  # also the order in which they apply
IGNORED = ("__pycache__", ".DS_Store")
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def failure(code, **facts):
    from runtime_context import Failure

    return Failure(code, **facts)


def linked(path):
    """The first symbolic link on the way to `path`, else None."""
    return next((p for p in (*reversed(path.parents), path) if p.is_symlink()), None)


def template_files(folder):
    """(relative path, file) of every template below `folder`; a link in it is refused."""
    if folder.is_symlink():
        raise failure("ENSURE_LINK", path=folder)
    found = []
    for current, folders, files in os.walk(folder):
        folders[:] = sorted(name for name in folders if name not in IGNORED)
        for name in [*folders, *sorted(files)]:
            if name not in IGNORED and (Path(current) / name).is_symlink():
                raise failure("ENSURE_LINK", path=Path(current) / name)
        for name in sorted(files):
            if name not in IGNORED:
                path = Path(current) / name
                found.append((path.relative_to(folder).as_posix(), path))
    return found


def templates(skill, only, *, ctx):
    """{relative path: {kind: template file}} of the shared templates and those of the skill."""
    folder = ctx.plugin_root / "skills" / skill
    if not NAME.fullmatch(skill) or not (folder / "SKILL.md").is_file():
        raise failure("ENSURE_SKILL_MISSING", path=folder)
    prefixes = [Path(prefix).as_posix() for prefix in only]
    found = {}
    for base in (ctx.templates, folder / "templates"):
        for kind in KINDS:
            for relative, source in template_files(base / kind):
                if prefixes and not any(
                    relative == p or relative.startswith(p + "/") for p in prefixes
                ):
                    continue
                kinds = found.setdefault(relative, {})
                if kind in kinds:
                    raise failure("ENSURE_CONFLICT", path=source)
                kinds[kind] = source
    for kinds in found.values():
        if "sync" in kinds and len(kinds) > 1:  # a synced file belongs to its template alone
            raise failure("ENSURE_CONFLICT", path=kinds["sync"])
    return dict(sorted(found.items()))


def target_root(target, *, ctx):
    root = Path(os.path.abspath(Path(target).expanduser()))
    if linked(root):
        raise failure("ENSURE_LINK", path=linked(root))
    if not root.is_dir():
        raise failure("ENSURE_TARGET_MISSING", path=root)
    if root == ctx.plugin_root or ctx.plugin_root in root.parents:
        raise failure("ENSURE_OWN_INSTALLATION", path=root)
    return root


def current(root, relative):
    """(path, bytes or None) of a file in the repository; a link or something that is not a file is refused."""
    path = root / relative
    if linked(path):
        raise failure("ENSURE_LINK", path=linked(path))
    blocking = next((p for p in path.parents if p.exists() and not p.is_dir()), None)
    if blocking or (path.exists() and not path.is_file()):
        raise failure("ENSURE_NOT_A_FILE", path=blocking or path)
    return path, path.read_bytes() if path.exists() else None


def with_section(path, data, body, plugin):
    """`data` with the section of the plugin added at its end or replaced; every other byte stays."""
    start, end = (("<!-- %splugin:%s -->" % (mark, plugin)).encode() for mark in ("", "/"))
    data = data or b""
    starts, ends = (
        list(re.finditer(rb"^" + re.escape(marker) + rb"[ \t]*(\r?\n|\Z)", data, re.M))
        for marker in (start, end)
    )
    newline = b"\r\n" if b"\r\n" in data else b"\n"
    lines = body.replace(b"\r\n", b"\n").rstrip(b"\n").split(b"\n")
    section = newline.join([start, *lines, end])
    if not starts and not ends:
        if not data:
            return section + newline
        gap = b"" if data.endswith(newline * 2) else newline * (1 if data.endswith(newline) else 2)
        return data + gap + section + newline
    if len(starts) != 1 or len(ends) != 1 or starts[0].start() > ends[0].start():
        raise failure("ENSURE_MARKERS", path=path)
    return data[: starts[0].start()] + section + ends[0].group(1) + data[ends[0].end() :]


def plan(skill, target, only, *, ctx):
    """(root, changes): every file that would be written, as (verb, relative, path, content, executable). Writes
    nothing; everything that can be refused is refused here."""
    found = templates(skill, only, ctx=ctx)
    root = target_root(target, ctx=ctx)
    changes = []
    for relative, kinds in found.items():
        path, before = current(root, relative)
        content, executable = before, None
        for kind in KINDS:
            if kind not in kinds:
                continue
            source = kinds[kind]
            body = source.read_bytes()
            if kind != "sync":
                body = body.replace(b"{plugin}", ctx.plugin.encode())
            if kind == "sync":
                content, executable = body, bool(source.stat().st_mode & 0o111)
            elif kind == "section":
                content = with_section(path, content, body, ctx.plugin)
            elif content is None:
                content, executable = body, bool(source.stat().st_mode & 0o111)
        mode_differs = (
            "sync" in kinds
            and before is not None
            and bool(path.stat().st_mode & 0o111) != executable
        )
        if content == before and not mode_differs:
            continue
        verb = "create" if before is None else "update" if "sync" in kinds else "section"
        changes.append((verb, relative, path, content, executable))
    return root, changes


def new_mode(path, executable):
    """The mode of the written file: an existing one keeps its own, apart from the executable bit a template sets."""
    if path.exists():
        mode = path.stat().st_mode & 0o777
    else:
        mask = os.umask(0)
        os.umask(mask)
        mode = 0o666 & ~mask
    if executable is None:
        return mode
    return mode | ((mode & 0o444) >> 2) if executable else mode & ~0o111


def replace_file(path, content, mode):
    handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(handle.name)
    try:
        with handle:
            handle.write(content)
        os.chmod(temp, mode)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def apply(changes):
    """Write every change or none: on a failed write the files and folders are as before."""
    done, created = [], []
    try:
        for _, _, path, content, executable in changes:
            missing = []
            for parent in path.parents:
                if parent.exists():
                    break
                missing.append(parent)
            path.parent.mkdir(parents=True, exist_ok=True)
            created.extend(reversed(missing))
            previous = (path.read_bytes(), path.stat().st_mode & 0o777) if path.exists() else None
            replace_file(path, content, new_mode(path, executable))
            done.append((path, previous))
    except OSError as exc:
        for path, previous in reversed(done):
            if previous is None:
                path.unlink()
            else:
                replace_file(path, *previous)
        for folder in reversed(created):
            try:
                folder.rmdir()
            except OSError:
                pass
        raise failure("ENSURE_WRITE_FAILED", path=path, changed="none") from exc


def add_arguments(parser):
    parser.add_argument("--skill", required=True, help="The skill that needs the files")
    parser.add_argument("--target", type=Path, required=True, help="The repository")
    parser.add_argument("--only", action="append", default=[], help="Only paths below this one")
    parser.add_argument("--apply", action="store_true", help="Write; without it nothing is written")


def operate(args, out, *, ctx):
    args.changed = "none"  # a refusal comes before the first write, a failed write is rolled back
    _, changes = plan(args.skill, args.target, args.only, ctx=ctx)
    if args.apply:
        apply(changes)
    for verb, relative, *_ in changes:
        out.write("%s %s\n" % (verb, relative))


def called_skill(argv, *, ctx):
    """The skill the arguments name, when the plugin has it; else None."""
    values = [value for option, value in zip(argv, argv[1:]) if option == "--skill"]
    name = values[-1] if values else ""
    if NAME.fullmatch(name) and (ctx.plugin_root / "skills" / name / "SKILL.md").is_file():
        return name
    return None


def main(argv, ctx):
    import messages_base

    # A failure names the call the person made, which is the skill, not this script. Without a skill of the plugin there
    # is no call to name: the plugin is left out, and with it the request to call again.
    skill = called_skill(argv, ctx=ctx)
    return messages_base.run(
        skill or "ensure",
        argv,
        ctx.plugin if skill else None,
        sys.stdout,
        sys.stderr,
        add_arguments,
        lambda args, language, out: operate(args, out, ctx=ctx),
        ctx.texts,
        saved_language=lambda args: messages_base.saved_language_in(args.target),
    )


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from runtime_context import resolve

    sys.exit(main(sys.argv[1:], resolve(__file__)))
