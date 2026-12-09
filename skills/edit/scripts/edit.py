#!/usr/bin/env python3
"""Guard rails for the `edit` skill of the Website plugin (reference: references/edit.md). Standard library only.

It does NOT decide what to write; the model does. It provides what the contract found missing:

  preflight  site (existing resolver, called as a process), type, rules, target, prerequisites; writes nothing
  begin      resolves the site itself (existing resolver), checks the prerequisites, records the starting state
             (project source hashes and hash of the target) and stores the immutable original backup
  write      replace the target with new content, guarded by the expected hash (conflict = nothing written)
  replace    same, for one text that occurs exactly once
  check      npm run build, then npm run check, real exit codes; stale dist/ is never evidence. The file must
             equal the expected hash before and after the checks; the result is bound to that content
  diff       total diff: original against the current file (only while the file is the one this run wrote)
  finish     report; `complete` only if the last check belongs to the current content; removes only the backup
             folder this run created, and only after a clean, fully checked, visually inspected end

The site is never taken from the caller: the folder comes from the manifest through the resolver, on every command.
There is no command that creates files: `edit` only changes files that exist.

Every command takes `--language <tag>`, the language of messages and questions.
Exit codes as in the other skills: 0 ok, 1 stopped (JSON with `state`, `code` and the finished `message`; a bad call has its
message on stderr), 2 a question (resolver ambiguity).
Writable are the start page src/pages/index.astro and the pages, layouts and components that `implement` wrote into the
site (R14); one session changes one of them. Everything else is refused.
"""

import difflib
import hashlib
import json
import os
import re
import secrets
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SHARED = (
    Path(__file__).resolve().parents[2] / "_shared" / "scripts"
)  # the shared scripts: code, not part of the context
RESOLVER = SHARED / "which_site.py"  # the shared resolver; no copy
sys.dont_write_bytecode = True
sys.path.insert(0, str(SHARED))
import website_messages  # noqa: E402
from messages_base import Failure  # noqa: E402
from site_common import building, flowstate, project_files  # noqa: E402
from site_common.context import context_from  # noqa: E402
from site_common.redact import tail  # noqa: E402

SUPPORTED_TYPE = "astro-static"
ALLOWED = ("src/pages/index.astro",)  # always writable; built files are added per site
BINDING_RULES = ("accessibility.md", "seo.md")
LOCKFILES = ("package-lock.json", "npm-shrinkwrap.json")
REPAIR_LIMIT = 2


class Refused(Exception):
    """A refusal with its result state. `failure` is the coded failure (None when the resolver already worded it: `text`);
    `kept` = (key, facts) of the sentence about what was already changed (website_messages.changed)."""

    def __init__(self, state, failure=None, kept=None, text=None, **extra):
        super().__init__(failure.code if failure else text)
        self.state, self.failure, self.kept, self.text, self.extra = (
            state,
            failure,
            kept,
            text,
            extra,
        )


class SiteRefused(Refused):
    """The site, the manifest or the resolver is not usable. This says nothing about the target file: it is never a
    `conflict` and never changes the state of a session."""


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def out(obj, code=0):
    print(json.dumps(obj, indent=2, ensure_ascii=False))
    return code


def stop_report(failure, language="en", plugin=None, kept=None) -> dict:
    """`code` and the finished `message` of a failure, plus its technical `detail` when it has one."""
    if kept:
        failure.facts["changed"] = website_messages.changed(kept[0], language, **kept[1])
    report = {
        "code": failure.code,
        "message": website_messages.message(failure, language, plugin, "edit"),
    }
    if failure.facts.get("detail") or failure.facts.get("more"):
        report["detail"] = failure.facts.get("detail") or failure.facts["more"]
    return report


def resolver_stop(state, res, kind=Refused):
    """The stop the shared resolver reported: its finished message is passed on, its technical detail stays beside it."""
    try:
        extra = {"detail": json.loads(res.stdout)["detail"]}
    except (ValueError, KeyError, TypeError):
        extra = {}
    return kind(state, text=(res.stderr or res.stdout).strip(), **extra)


def allowed_files(root: Path, site: str) -> tuple:
    """The start page and the pages, layouts and components `implement` recorded for this site; without a readable record
    only the start page."""
    record, problem = flowstate.load_record(Path(root), site)
    built = (record or {}).get("implementation") or {}
    more = sorted(
        rel
        for rel in built.get("files", {})
        if rel.endswith(".astro") and building.ALLOWED_RE.match(rel)
    )
    return ALLOWED if problem else ALLOWED + tuple(rel for rel in more if rel not in ALLOWED)


def safe_target(root: Path, site_rel: str, rel: str, allowed: tuple = ALLOWED) -> Path:
    """rel must be on the allow-list; site_rel (from the manifest) must be relative and inside root;
    no component from the root down to the file may be a symlink."""
    clean = Path(rel).as_posix()
    if Path(rel).is_absolute() or ".." in Path(rel).parts or clean not in allowed:
        raise Refused("refused", Failure("EDIT_OUTSIDE_SCOPE", path=rel, value=", ".join(allowed)))
    if not site_rel or Path(site_rel).is_absolute() or ".." in Path(site_rel).parts:
        raise Refused("refused", Failure("EDIT_SITE_PATH_INVALID", path=site_rel))
    cur = root
    for part in (*Path(site_rel).parts, *Path(clean).parts):
        cur = cur / part
        if cur.is_symlink():
            raise Refused("refused", Failure("EDIT_LINK", path=str(cur)))
    if root.resolve() not in cur.resolve().parents:
        raise Refused("refused", Failure("PATH_NOT_IN_PROJECT", path=str(cur)))
    return root / site_rel / clean


def read_regular(path: Path):
    """Bytes of a regular file, None when absent; a symlink or non-file is refused."""
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise Refused("refused", Failure("FILE_NOT_REGULAR", path=str(path)))
    return path.read_bytes() if path.exists() else None


class ChangedMeanwhile(Exception):
    """The file is no longer the one that was to be replaced."""


def atomic_replace(path: Path, data: bytes, expected: str = None):
    """With `expected`, replace `path` only while its content still has that hash; looked at again right before the swap."""
    mode = path.stat().st_mode & 0o7777
    fd, tmp = tempfile.mkstemp(prefix=".edit-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, mode)
        if expected and (
            path.is_symlink() or not path.is_file() or sha(path.read_bytes()) != expected
        ):
            raise ChangedMeanwhile
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


# ---------------------------------------------------------------- state


def area_name(context) -> str:
    """The name of the backup area folder: the plugin's own; without it a stop like every other refusal of this skill."""
    try:
        return context.name
    except Failure as failure:
        raise Refused("stop", failure) from failure


def own_parent(context, root: Path) -> Path:
    area_name(context)
    return context.temp_area / sha(str(root).encode())[:12]


STATE_KEYS = (
    "token",
    "root",
    "site",
    "site_path",
    "file",
    "expected_sha",
    "original_sha",
    "writes",
    "repair_rounds",
    "check_failed_since_write",
    "checks",
    "conflict",
)


def check_state_area(context, root: Path):
    """The backup area <TMPDIR>/<plugin name>/<project hash> must be reached without a symbolic link below the temp folder
    and must lie neither inside the website project nor inside the installed plugin."""
    area = own_parent(context, root)
    cur = Path(tempfile.gettempdir()).resolve()
    for part in area.parts[len(Path(tempfile.gettempdir()).parts) :]:
        cur = cur / part
        if cur.is_symlink():
            raise Refused("refused", Failure("EDIT_BACKUP_LINK", path=str(cur)))
    for other, failure in (
        (root, Failure("EDIT_BACKUP_IN_PROJECT", path=str(cur))),
        (context.root, Failure("EDIT_BACKUP_IN_PLUGIN", path=str(cur))),
    ):
        other = other.resolve()
        if cur == other or other in cur.parents:
            raise Refused("refused", failure)


def safe_read(path: Path, limit: int = 4_000_000) -> bytes:
    """Bytes of a regular file opened without following a link (O_NOFOLLOW) and checked on the open descriptor."""
    if os.path.islink(
        path
    ):  # refused before any open: no access attempt on whatever the link points to
        raise OSError(f"{path} is a symbolic link")
    fd = os.open(
        path, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0)
    )  # O_NOFOLLOW also closes the race after the check
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(f"{path} is not a regular file")
        with os.fdopen(fd, "rb", closefd=False) as fh:
            return fh.read(limit)
    finally:
        os.close(fd)


def is_real_dir(path: Path) -> bool:
    try:
        return stat.S_ISDIR(os.lstat(path).st_mode)
    except OSError:
        return False


def check_session_folder(context, folder: str) -> Path:
    """Before anything inside the session folder is read: it must be a real directory (no link) inside <TMPDIR>/<plugin name>/<12 hex>,
    reached without a symbolic link below the temp folder. Returns the verified folder in its resolved spelling: the temp folder itself
    may be reached through a link (macOS: /var -> /private/var), so both spellings name the same session."""
    path = Path(os.path.abspath(folder))
    area = path.parent
    base = Path(os.path.realpath(tempfile.gettempdir()))
    if not (
        re.fullmatch(r"[0-9a-f]{12}", area.name)
        and area.parent.name == area_name(context)
        and os.path.realpath(area.parent.parent) == str(base)
    ):
        raise Refused("refused", Failure("EDIT_STATE_NOT_OURS", path=str(path)))
    cur = base
    for part in (area.parent.name, area.name, path.name):
        cur = cur / part
        if not is_real_dir(cur):
            raise Refused(
                "refused",
                Failure(
                    "EDIT_STATE_NOT_OURS",
                    path=str(path),
                    detail="missing, or a symbolic link instead of a folder",
                ),
            )
    return cur


def load_state(context, folder: str) -> dict:
    path = check_session_folder(context, folder)
    try:
        st = json.loads(safe_read(path / "index.json").decode("utf-8"))
    except (OSError, ValueError):
        raise Refused("refused", Failure("EDIT_STATE_UNUSABLE", path=str(folder)))
    if not isinstance(st, dict) or any(k not in st for k in STATE_KEYS):
        raise Refused("refused", Failure("EDIT_STATE_NOT_OURS", path=str(folder)))
    if not isinstance(st.get("source_snapshot"), dict):
        raise Refused(
            "refused", Failure("EDIT_STATE_OLD", path=str(folder), detail="source snapshot missing")
        )
    try:
        owner = safe_read(path / ".owner", 256).decode("utf-8").strip()
    except (OSError, ValueError):
        raise Refused("refused", Failure("EDIT_STATE_NOT_OURS", path=str(folder)))
    if (
        st.get("token") != owner
        or not isinstance(st.get("root"), str)
        or path.parent != Path(os.path.realpath(own_parent(context, Path(st["root"]))))
    ):
        raise Refused("refused", Failure("EDIT_STATE_NOT_OURS", path=str(folder)))
    check_state_area(context, Path(st["root"]))
    return st


def save_state(folder, st):
    """Private, exclusively created temp file in the (already validated) session folder, then an atomic replace of index.json.
    An existing link or foreign file is never written through, never used as temp file and never removed."""
    fd, tmp = tempfile.mkstemp(prefix=".index-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(st, indent=2))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, Path(folder) / "index.json")
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def source_snapshot(root):
    try:
        return project_files.snapshot(root)
    except Failure as failure:
        raise Refused("refused", failure) from failure


def bound_target(st, language="en") -> Path:
    """The target, re-derived through the resolver on every use: the state cannot point anywhere else."""
    root = Path(st["root"])
    written = str(root / st["site_path"] / st["file"]) if st.get("writes") else None
    res = resolve(root, st["site"], language=language, written=written)
    if res.returncode != 0:
        raise resolver_stop("refused", res, SiteRefused)
    site = site_json(res)
    if (
        site["site"] != st["site"]
        or site["path"] != st["site_path"]
        or site.get("type") != SUPPORTED_TYPE
    ):
        raise SiteRefused("refused", Failure("EDIT_SITE_CHANGED"))
    return safe_target(root, site["path"], st["file"], allowed_files(root, st["site"]))


def observe(st, language="en"):
    """(sha or None when absent, failure or None) of the target now; never follows a symlink."""
    try:
        data = read_regular(bound_target(st, language))
    except SiteRefused:
        raise  # the site is unusable: not a statement about the file, no conflict is recorded
    except Refused as r:
        return None, r.failure
    return (sha(data) if data is not None else None), None


def page_path(st) -> str:
    return str(Path(st["root"]) / st["site_path"] / st["file"])


def assert_base(st, folder, when="before this step", language="en"):
    found, problem = observe(st, language)
    if problem or found != st["expected_sha"]:
        conflict(st, folder, found, when, problem)


def conflict(st, folder, found, when, problem=None):
    st["conflict"] = True
    save_state(folder, st)
    failure = problem or Failure(
        "EDIT_CHANGED_OUTSIDE",
        path=page_path(st),
        detail=f"{st['file']} {'was removed' if found is None else 'changed outside this run'} {when}",
    )
    raise Refused(
        "conflict",
        failure,
        kept=("newer_kept", {"path": str(folder)}),
        expected=st["expected_sha"],
        found=found or "absent/unusable",
        backup_kept=str(folder),
    )


# ---------------------------------------------------------------- preflight


def resolve(root: Path, site=None, cwd=None, last=None, language="en", written=None):
    if not RESOLVER.is_file():
        raise SiteRefused("stop", Failure("PLUGIN_INCOMPLETE", path=str(RESOLVER)))
    cmd = [
        sys.executable,
        "-I",
        "-B",
        str(RESOLVER),
        "--root",
        str(root),  # -B: never write bytecode into the installed plugin
        "--skill",
        "edit",
        "--language",
        language,
    ]
    for flag, val in (("cwd", cwd), ("last", last), ("written", written)):
        if val:
            cmd += [f"--{flag}", val]
    if site:
        cmd.append(site)
    return subprocess.run(cmd, capture_output=True, text=True)


def site_json(res) -> dict:
    try:
        site = json.loads(res.stdout)
    except ValueError:
        site = None
    if not isinstance(site, dict) or "site" not in site or "path" not in site:
        raise SiteRefused(
            "stop",
            Failure("EDIT_RESOLVER_UNREADABLE", detail=(res.stdout + res.stderr).strip()[:300]),
        )
    return site


def preflight(args):
    root = Path(args.root or os.getcwd()).resolve()
    res = resolve(root, args.site, args.cwd, args.last, language=args.language)
    if res.returncode == 2:
        try:
            asking = "ask" in json.loads(res.stdout)
        except (ValueError, TypeError):
            asking = False
        if asking:
            print(res.stdout.strip())
            return 2
        raise Refused(
            "stop",
            Failure("EDIT_RESOLVER_UNREADABLE", detail=(res.stdout + res.stderr).strip()[:300]),
        )
    if res.returncode != 0:
        raise resolver_stop("stop", res)
    return out(*check_site(args.context, root, site_json(res), args.language))


def check_site(context, root: Path, site: dict, language="en", file=ALLOWED[0]):
    """Everything that must hold before the first content change (flow step 4). Writes nothing."""
    base = {"state": "stop", "site": site["site"], "path": site["path"]}

    def stop(failure, **extra):
        return {**base, **stop_report(failure, language, context.plugin), **extra}, 1

    if site.get("type") != SUPPORTED_TYPE:
        return stop(Failure("EDIT_TYPE_UNSUPPORTED", value=site.get("type")))
    sd = root / site["path"]
    missing = [r for r in BINDING_RULES if r not in site.get("rule_files", [])]
    if missing:
        return stop(
            Failure(
                "SITE_RULES_MISSING", path=", ".join(str(sd / "rules" / name) for name in missing)
            )
        )
    allowed = allowed_files(root, site["site"])
    for rel in (file,):
        try:
            if read_regular(safe_target(root, site["path"], rel, allowed)) is None:
                return stop(Failure("EDIT_PAGE_MISSING", path=str(sd / rel)))
        except Refused as r:
            return stop(r.failure)
    try:
        raw = read_regular(sd / "package.json")  # a symlinked package.json is refused, never read
        pkg = json.loads(raw.decode("utf-8")) if raw is not None else None
    except (Refused, OSError, ValueError):
        pkg = None
    if not isinstance(pkg, dict):
        return stop(Failure("EDIT_PACKAGE_UNUSABLE", path=str(sd / "package.json")))
    scripts = pkg.get("scripts")
    scripts = scripts if isinstance(scripts, dict) else {}
    problems = []  # (what is missing, the way for the person, failure)
    if not (sd / "node_modules").is_dir():
        problems.append(
            (
                "node_modules missing",
                f"cd {site['path']} && npm ci",
                Failure("EDIT_NEEDS_PACKAGES", path=str(sd), site=site["path"]),
            )
        )
    for s in ("build", "check"):
        if s not in scripts:
            problems.append(
                (
                    f"package.json has no '{s}' script",
                    "run `verify` of the `setup` skill of the Website plugin or add the script",
                    Failure("EDIT_NEEDS_COMMAND", path=str(sd / "package.json"), value=s),
                )
            )
    if not any((sd / name).is_file() for name in LOCKFILES):
        problems.append(
            (
                "lockfile missing",
                f"cd {site['path']} && npm install (creates package-lock.json; review it; no commit required for local work)",
                Failure("EDIT_NEEDS_LOCKFILE", path=str(sd), site=site["path"]),
            )
        )
    if problems:
        return stop(
            problems[0][2],
            missing=[p[0] for p in problems],
            commands_for_the_person=[p[1] for p in problems],
        )
    return {
        "state": "ready",
        "site": site["site"],
        "title": site["title"],
        "path": site["path"],
        "reason": site["reason"],
        "confirm": site["confirm"],
        "target": list(allowed),
        "rules": site["rules"],
        "rule_files": site["rule_files"],
        "brand_files": site["brand_files"],
    }, 0


# ---------------------------------------------------------------- begin / write


def begin(args):
    root = Path(args.root).resolve()
    res = resolve(root, args.site, language=args.language)
    if res.returncode != 0:
        raise resolver_stop("stop", res)
    site = site_json(res)
    if site["site"] != args.site:
        raise Refused("refused", Failure("EDIT_NOT_EXACT_NAME", value=args.site, site=site["site"]))
    rel = Path(args.file).as_posix()
    report, code = check_site(
        args.context, root, site, args.language, rel
    )  # prerequisites before any writable session
    if code != 0:
        return out(report, code)
    data = read_regular(safe_target(root, site["path"], rel, allowed_files(root, site["site"])))
    sources = source_snapshot(root)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    check_state_area(
        args.context, root
    )  # before anything is created: outside project and plugin, no symlink
    parent = own_parent(args.context, root)
    parent.mkdir(parents=True, exist_ok=True)
    for n in range(100):
        folder = parent / (f"edit-{site['site']}-{stamp}" + ("" if n == 0 else f"-{n}"))
        try:
            folder.mkdir(mode=0o700)  # exclusive: never reuses a folder
            break
        except FileExistsError:
            continue
    else:
        raise Refused("stop", Failure("EDIT_NO_BACKUP_FOLDER", path=str(parent)))
    token = secrets.token_hex(8)
    (folder / ".owner").write_text(token)
    bak = folder / "original" / rel
    bak.parent.mkdir(parents=True)
    bak.write_bytes(data)
    h = sha(data)
    st = {
        "token": token,
        "root": str(root),
        "site": site["site"],
        "site_path": site["path"],
        "file": rel,
        "source_snapshot": sources,
        "original_sha": h,
        "expected_sha": h,
        "writes": [],
        "repair_rounds": 0,
        "check_failed_since_write": False,
        "checks": [],
        "conflict": False,
    }
    save_state(folder, st)
    return out(
        {
            "state": "begun",
            "state_folder": str(folder),
            "site": site["site"],
            "path": site["path"],
            "original_sha": h,
            "source_files_at_start": sorted(sources),
        }
    )


def guarded_write(args, new_bytes_fn):
    st = load_state(args.context, args.state)
    assert_base(st, args.state, language=args.language)
    target = bound_target(st, args.language)
    cur = read_regular(target)
    cur_sha = None if cur is None else sha(cur)
    if (
        cur_sha != st["expected_sha"]
    ):  # changed since the check above: never written over, never worked on
        conflict(st, args.state, cur_sha, "while this step ran")
    new = new_bytes_fn(cur)
    if new == cur:
        return out(
            {
                "state": "unchanged",
                "sha": cur_sha,
                "detail": "file already equals the intended result; nothing written",
            }
        )
    if st["check_failed_since_write"]:
        if st["repair_rounds"] >= REPAIR_LIMIT:
            raise Refused(
                "repair-limit",
                Failure("EDIT_REPAIR_LIMIT", value=REPAIR_LIMIT),
                kept=("page_written", {"path": page_path(st)}),
            )
        st["repair_rounds"] += 1
    try:
        atomic_replace(target, new, cur_sha)
    except ChangedMeanwhile:
        conflict(
            st,
            args.state,
            None if not target.is_file() else sha(target.read_bytes()),
            "while this step ran",
        )
    except OSError as error:  # the private temp file is removed; the target was not replaced
        raise Refused(
            "stop",
            Failure("EDIT_WRITE_FAILED", path=str(target), detail=str(error)),
            kept=("file_unchanged", {}),
        )
    args.earlier = ("page_written", {"path": page_path(st)})
    st["expected_sha"] = sha(new)
    st["writes"].append(st["expected_sha"])
    st["check_failed_since_write"] = False
    save_state(args.state, st)
    return out(
        {"state": "written", "sha": st["expected_sha"], "repair_rounds": st["repair_rounds"]}
    )


def write(args):
    try:
        data = Path(args.content_file).read_bytes()
    except OSError as error:
        raise Refused(
            "stop",
            Failure("EDIT_CONTENT_UNREADABLE", path=str(args.content_file), detail=str(error)),
        )
    return guarded_write(args, lambda cur: data)


def replace(args):
    def fn(cur):
        try:
            find, repl = args.find.encode("utf-8"), args.replace.encode("utf-8")
        except UnicodeEncodeError:
            raise Refused("stop", Failure("EDIT_TEXT_NOT_UTF8"))
        if not find:
            raise Refused("stop", Failure("EDIT_FIND_EMPTY"))
        n = cur.count(
            find
        )  # on bytes: exactly the named bytes change, line endings stay as they are
        if n != 1:
            raise Refused("stop", Failure("EDIT_FIND_COUNT", value=n))
        return cur.replace(find, repl)

    return guarded_write(args, fn)


# ---------------------------------------------------------------- check / diff / finish


def run_npm(npm, script, cwd):
    try:
        p = subprocess.run(
            [npm, "run", script], cwd=cwd, capture_output=True, text=True, errors="replace"
        )
    except OSError as error:  # the tool cannot be started: not run, never "failed" or "passed"
        return {
            "ran": False,
            "exit": None,
            "unavailable": True,
            "reason": f"could not run: {error}",
        }
    return {"ran": True, "exit": p.returncode, "tail": tail(p.stdout + p.stderr)}


def check(args):
    st = load_state(args.context, args.state)
    assert_base(st, args.state, "before the checks", args.language)
    sd = Path(st["root"]) / st["site_path"]
    build = run_npm("npm", "build", sd)
    if build.get("unavailable"):
        chk = {"ran": False, "exit": None, "reason": "not run: the build could not be started"}
    elif build["exit"] == 0:
        assert_base(st, args.state, "during the build", args.language)
        chk = run_npm("npm", "check", sd)
    else:
        chk = {
            "ran": False,
            "exit": None,
            "reason": "not run: build failed; dist/ of an earlier build is not evidence",
        }
    assert_base(
        st, args.state, "during the checks", args.language
    )  # the result below belongs to exactly this content
    ok = build["exit"] == 0 and chk["exit"] == 0
    unavailable = bool(build.get("unavailable") or chk.get("unavailable"))
    if not unavailable:  # a tool that could not start is no failure of the change: no repair round
        st["check_failed_since_write"] = not ok
    st["checks"].append(
        {
            "build": build["exit"],
            "check": chk["exit"],
            "sha": st["expected_sha"],
            **({"unavailable": True} if unavailable else {}),
        }
    )
    save_state(args.state, st)
    report = {
        "state": "checked" if ok else "not-run" if unavailable else "failed",
        "build": build,
        "check": chk,
        "checked_sha": st["expected_sha"],
        "repair_rounds_used": st["repair_rounds"],
        "repair_rounds_left": max(0, REPAIR_LIMIT - st["repair_rounds"]),
    }
    if not ok:
        kept = (
            ("page_written", {"path": page_path(st)})
            if st["writes"]
            else ("site_files_kept", {})
            if build["ran"]
            else None
        )
        failure = (
            Failure("TOOL_NOT_STARTED", command="npm")
            if unavailable
            else Failure("EDIT_CHECKS_FAILED", site=st["site"])
        )
        report.update(stop_report(failure, args.language, args.context.plugin, kept))
    return out(report, 0 if ok else 1)


def read_backup(folder, st) -> bytes:
    """The original backup, read without following a link in any component below the session folder; it must still be the original."""
    cur = Path(folder)
    for part in ("original", *Path(st["file"]).parts[:-1]):
        cur = cur / part
        if not is_real_dir(cur):
            raise Refused(
                "refused",
                Failure("EDIT_BACKUP_DAMAGED", path=str(folder), detail="not a plain folder"),
            )
    try:
        data = safe_read(cur / Path(st["file"]).name)
    except OSError:
        raise Refused(
            "refused", Failure("EDIT_BACKUP_DAMAGED", path=str(folder), detail="not a plain file")
        )
    if sha(data) != st["original_sha"]:
        raise Refused(
            "refused",
            Failure(
                "EDIT_BACKUP_DAMAGED", path=str(folder), detail="differs from the recorded original"
            ),
        )
    return data


def total_diff(st, folder, language="en") -> str:
    orig = (
        read_backup(folder, st).decode("utf-8", "replace").splitlines(True)
    )  # bytes: a line-ending change shows up
    now = read_regular(bound_target(st, language)).decode("utf-8", "replace").splitlines(True)
    return "".join(difflib.unified_diff(orig, now, "original/" + st["file"], "final/" + st["file"]))


def diff(args):
    st = load_state(args.context, args.state)
    assert_base(
        st, args.state, language=args.language
    )  # a foreign state of the file is never presented as this run's diff
    return out({"file": st["file"], "diff": total_diff(st, args.state, args.language)})


class CleanupRefused(OSError):
    """The backup tree is not exactly what this run created; nothing was removed."""


def plan_own_removal(folder: Path, st: dict) -> list:
    """Checks the WHOLE backup tree against the exact expected objects (names, types, original content) and returns the removal
    order. Any unexpected entry, replaced object or link stops everything, before the first deletion."""
    parts = Path(st["file"]).parts
    expected = {folder: {".owner": "f", "index.json": "f", "original": "d"}}
    cur = folder / "original"
    for part in parts[:-1]:
        expected[cur] = {part: "d"}
        cur = cur / part
    expected[cur] = {parts[-1]: "f"}
    if not is_real_dir(folder):
        raise CleanupRefused("the session folder is not a plain folder")
    for directory, names in expected.items():
        if not is_real_dir(directory):
            raise CleanupRefused(
                f"{directory.relative_to(folder)} is missing or replaced (not a plain folder)"
            )
        found = {p.name: p for p in directory.iterdir()}
        if set(found) != set(names):
            odd = sorted(set(found) ^ set(names))
            raise CleanupRefused(
                f"unexpected or missing entries in {directory.relative_to(folder) if directory != folder else '.'}: {', '.join(odd)}"
            )
        for name, kind in names.items():
            mode = os.lstat(found[name]).st_mode
            if (kind == "f" and not stat.S_ISREG(mode)) or (kind == "d" and not stat.S_ISDIR(mode)):
                raise CleanupRefused(
                    f"{found[name].relative_to(folder)} was replaced by another kind of object"
                )
    backup = folder / "original" / Path(*parts)
    try:
        if sha(safe_read(backup)) != st["original_sha"]:
            raise CleanupRefused("the backup file no longer equals the recorded original")
    except OSError as error:
        raise CleanupRefused(f"the backup file cannot be verified ({error})")
    chain = [backup]
    cur = backup.parent
    while cur != folder:
        chain.append(cur)
        cur = cur.parent
    return chain + [folder / ".owner", folder / "index.json", folder]


def remove_own_folder(folder: Path, st: dict):
    """Removes exactly the objects `begin` and the run created, and only after the complete tree has been verified."""
    steps = plan_own_removal(folder, st)
    for step in steps:
        step.rmdir() if step.is_dir() and not step.is_symlink() else step.unlink()


def finish(args):
    st = load_state(args.context, args.state)
    found, problem = observe(st, args.language)
    if problem or found != st["expected_sha"]:
        st["conflict"] = True
        save_state(args.state, st)
    base = {
        "file": st["file"],
        "writes": len(st["writes"]),
        "repair_rounds": st["repair_rounds"],
        "backup": "kept",
        "backup_folder": args.state,
    }
    if st["conflict"]:
        reason = (
            website_messages.cause(problem, args.language)
            if problem
            else "the file differs from what this run last wrote or checked; its state is not attributed to this run"
        )
        return out(
            {
                **base,
                "outcome": "conflict: nothing complete",
                "technical": "invalid",
                "visual": "performed" if args.visual_done else "open",
                **stop_report(
                    Failure("EDIT_END_CONFLICT", path=page_path(st), stopped=True),
                    args.language,
                    args.context.plugin,
                    ("newer_kept", {"path": str(args.state)}),
                ),
                "detail": reason,
                "total_diff": "withheld: the file no longer is this run's result",
            },
            1,
        )
    last = st["checks"][-1] if st["checks"] else None
    if not last:
        tech = "not run"
    elif last["sha"] != st["expected_sha"]:
        tech = "stale: the file was written after the last check"
    elif last.get("unavailable"):
        tech = "not run: npm could not be started"
    else:
        tech = "passed" if last["build"] == 0 and last["check"] == 0 else "failed"
    ok = tech == "passed"
    now = source_snapshot(Path(st["root"]))
    if not ok:
        outcome = f"technical checks {tech}: not complete"
    elif args.visual_done:
        outcome = "complete"
    else:
        outcome = "technically checked, visual check open"
    report = {
        **base,
        "outcome": outcome,
        "technical": tech,
        "visual": "performed" if args.visual_done else "open",
        "visual_substitutes": list(args.visual_substitute),
        "visual_not_done": list(args.visual_not_done),
        "source_changes_since_begin": project_files.changed(st["source_snapshot"], now),
        "total_diff": total_diff(st, args.state, args.language),
    }
    if ok and args.visual_done:
        folder = Path(args.state)
        if folder.name.startswith("edit-") and not folder.is_symlink():
            try:
                remove_own_folder(folder, st)
                report["backup"] = "removed (own folder only)"
                del report["backup_folder"]
            except CleanupRefused as e:
                report["backup"] = f"kept (nothing removed); cleanup refused: {e}"
            except OSError as e:
                left = (
                    sorted(str(p.relative_to(folder)) for p in folder.rglob("*"))
                    if folder.is_dir()
                    else []
                )
                report["backup"] = (
                    f"kept; cleanup failed part-way ({e}); remaining: {', '.join(left) if left else 'nothing'}"
                )
    return out(report)


# ---------------------------------------------------------------- cli

COMMANDS = ("preflight", "begin", "write", "replace", "check", "diff", "finish")
WRITING = (
    "begin",
    "write",
    "replace",
    "check",
    "finish",
)  # after an unexpected error, whether they changed something is not known


def configure(p):
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("preflight")
    s.add_argument("site", nargs="?")
    s.add_argument("--cwd")
    s.add_argument("--last")
    s.add_argument("--root")
    s = sub.add_parser("begin")
    s.add_argument("--root", required=True)
    s.add_argument("--site", required=True, help="exact site name as the resolver reports it")
    s.add_argument("--file", default=ALLOWED[0], help="one of the `target` files preflight reports")
    for name in ("write", "replace", "check", "diff", "finish"):
        s = sub.add_parser(name)
        s.add_argument("--state", required=True)
        if name == "write":
            s.add_argument("--content-file", required=True)
        if name == "replace":
            s.add_argument("--find", required=True)
            s.add_argument("--replace", required=True)
        if name == "finish":
            s.add_argument("--visual-done", action="store_true")
            s.add_argument(
                "--visual-substitute",
                action="append",
                default=[],
                help="a check done in place of the real one, e.g. 'narrow window instead of browser zoom' (repeatable)",
            )
            s.add_argument(
                "--visual-not-done",
                action="append",
                default=[],
                help="an optional or impossible visual check that was not done (repeatable)",
            )
    for s in sub.choices.values():
        s.add_argument("--language", default=website_messages.SUPPRESS)


def earlier_changes(args):
    """What earlier calls of this session left changed, as (key, facts) of the sentence; None when nothing or no session."""
    if not getattr(args, "state", None):
        return None
    try:
        st = load_state(args.context, args.state)
        return ("page_written", {"path": page_path(st)}) if st["writes"] else None
    except Exception:  # the command itself reports why the session cannot be used
        return ("earlier_unknown", {})


def after_error(args, language) -> dict:
    """The fact `changed` after an unexpected error."""
    if args.earlier and args.earlier[0] == "page_written":
        kept = args.earlier
    else:
        kept = ("unsure", {}) if args.cmd in WRITING else args.earlier
    return {"changed": website_messages.changed(kept[0], language, **kept[1])} if kept else {}


def refusal(args, refused) -> int:
    if refused.failure is None:  # the resolver already worded the finished message
        return out({"state": refused.state, "message": refused.text, **refused.extra}, 1)
    if refused.state in ("conflict", "repair-limit"):  # a deliberate stop
        refused.failure.facts["stopped"] = True
    kept = refused.kept
    if not kept or (
        kept[0] == "file_unchanged" and args.earlier and args.earlier[0] == "page_written"
    ):
        kept = args.earlier or kept
    return out(
        {
            "state": refused.state,
            **stop_report(refused.failure, args.language, args.context.plugin, kept),
            **refused.extra,
        },
        1,
    )


def main(argv=None, context=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    context = context or context_from(__file__)

    def body(args, language, stream):
        args.language, args.context = language, context
        args.earlier = earlier_changes(args)
        try:
            return globals()[args.cmd](args)
        except Refused as r:
            return refusal(args, r)
        except (OSError, UnicodeError, ValueError) as error:
            failure = Failure(
                "FILE_OPERATION_FAILED", detail=str(error), **after_error(args, language)
            )
            return out({"state": "stop", **stop_report(failure, language, context.plugin)}, 1)
        except Failure as failure:
            if args.earlier:
                failure.facts.setdefault(
                    "changed",
                    website_messages.changed(args.earlier[0], language, **args.earlier[1]),
                )
            raise
        except Exception as error:
            raise Failure("UNKNOWN", **after_error(args, language)) from error

    return website_messages.run_command(
        "edit", argv, context.plugin, configure, body, sys.stdout, sys.stderr
    )


if __name__ == "__main__":
    sys.exit(main())
