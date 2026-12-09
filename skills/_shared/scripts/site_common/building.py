"""Writing an approved design into the website (R69), the only code of `implement` that changes the site.

Writable are the pages, layouts, components and top level styles of the site. Two files of the site are kept in step by
the code itself, never by the model: the language of the pages (`src/lib/site.ts`, from the brief) and the sitemap
(`src/pages/sitemap.xml.ts`, from the page plan). Every file that is replaced must still be
what it was when the implementation started (or what this implementation wrote last); a new file must not exist. Before a
file is replaced for the first time its original is kept under `.drafts/<site-id>/backup/r<revision>/`. All files of one
call are written or none."""

import json
import re
import shutil
import subprocess
from pathlib import Path

from messages_base import Failure

from . import flowstate
from .project_layout import DRAFTS

INDEX = "src/pages/index.astro"
ALLOWED_RE = re.compile(
    r"^src/(pages/(?:[a-z0-9-]+/)*[a-z0-9-]+\.astro|(?:layouts|components)/[A-Za-z0-9_-]+\.astro|styles/[a-z0-9_-]+\.css)$"
)
AREAS = ("src/pages", "src/layouts", "src/components", "src/styles")
SITE_LIB = "src/lib/site.ts"
SITEMAP = "src/pages/sitemap.xml.ts"
SYNCED = (SITE_LIB, SITEMAP)
LOCALES = {"de": "de_DE", "en": "en_US", "fr": "fr_FR", "es": "es_ES", "it": "it_IT", "pl": "pl_PL"}
LANG_LINE = re.compile(r"^(export const LANG = )'[^']*'", re.M)
LOCALE_LINE = re.compile(r"^(export const LOCALE = )'[^']*'", re.M)
PATHS_LIST = re.compile(
    r"(const paths: \{ path: string; lastmod\?: string \}\[\] = )\[(.*?)\];", re.S
)
ENTRY = re.compile(r"path:\s*'([^']*)'")
CHECK_SECONDS = 900
LOCKFILES = ("package-lock.json", "npm-shrinkwrap.json")
NEEDED_COMMANDS = ("build", "check")


def snapshot(root: Path, component: dict) -> dict:
    """{relative path: sha256} of the files of the site an implementation may replace."""
    site = Path(root) / component["path"]
    found = {}
    for area in AREAS:
        folder = site / area
        for path in sorted(folder.rglob("*")) if folder.is_dir() else []:
            relative = path.relative_to(site).as_posix()
            if ALLOWED_RE.match(relative) and not path.is_dir():
                found[relative] = flowstate.sha256(flowstate.read_bytes(root, path))
    for relative in SYNCED:
        raw = flowstate.read_bytes(root, site / relative)
        if raw is not None:
            found[relative] = flowstate.sha256(raw)
    return found


def digest(files: dict) -> str:
    return flowstate.sha256(flowstate.dumps(files))


def current(root: Path, component: dict, files: dict) -> dict:
    site = Path(root) / component["path"]
    out = {}
    for relative in files:
        raw = flowstate.read_bytes(root, site / relative)
        out[relative] = None if raw is None else flowstate.sha256(raw)
    return out


def preflight(context, root: Path, site: str) -> dict:
    """What `implement-check` needs, tested before anything is written: npm, `package.json` with the commands `build` and `check`,
    installed packages and a lockfile. Reads only; nothing is installed. The first missing prerequisite is the failure."""
    component = flowstate.require_complete(
        context, root, site, "setup is not complete for this site; nothing is written."
    )["component"]
    folder = Path(root) / component["path"]
    if not shutil.which("npm"):
        raise Failure("NPM_MISSING", detail="npm is not installed or not on the PATH")
    try:
        raw = flowstate.read_bytes(root, folder / "package.json")
        package = json.loads(raw.decode("utf-8")) if raw is not None else None
    except (Failure, OSError, ValueError):
        package = None
    if not isinstance(package, dict):
        raise Failure("EDIT_PACKAGE_UNUSABLE", path=str(folder / "package.json"))
    scripts = package.get("scripts") if isinstance(package.get("scripts"), dict) else {}
    for name in NEEDED_COMMANDS:
        if name not in scripts:
            raise Failure("EDIT_NEEDS_COMMAND", path=str(folder / "package.json"), value=name)
    if not (folder / "node_modules").is_dir():
        raise Failure("EDIT_NEEDS_PACKAGES", path=str(folder), site=component["path"])
    if not any((folder / name).is_file() for name in LOCKFILES):
        raise Failure("EDIT_NEEDS_LOCKFILE", path=str(folder), site=component["path"])
    return {"state": "ready", "site": site}


def page_files(path: str) -> tuple:
    """The two source files Astro would build the page `path` of the plan from."""
    if path == "/":
        return (INDEX,)
    inner = path.strip("/")
    return (f"src/pages/{inner}/index.astro", f"src/pages/{inner}.astro")


def _active(context, root, site):
    record = flowstate._require_writable(root, site)
    approval, component = flowstate._valid_approval(context, root, site, record)
    impl = record["implementation"]
    if (
        not impl
        or impl["approval_revision"] != approval["revision"]
        or impl["variant_sha256"] != approval["variant_sha256"]
        or "base_files" not in impl
    ):
        raise Failure(
            "IMPLEMENTATION_NOT_STARTED",
            detail="no implementation is started for the current approval",
        )
    return record, approval, component, impl


def _sitemap_path(path: str) -> str:
    return path if path == "/" else path.rstrip("/")


def synced_files(root: Path, site: str, component: dict, plan: dict, base_files: dict) -> tuple:
    """The two kept-in-step files: ({path: new bytes} for those that change, names that could not be kept in step).

    Only a file that was part of the website when the implementation started is touched. `LANG` and `LOCALE` follow the
    language of the brief; the sitemap lists every page of the page plan that is built and not marked `noindex`, and keeps
    the entries it already had."""
    site_folder = Path(root) / component["path"]
    brief = flowstate._brief_current(root, site)[0]
    language = brief["fields"]["site_language"]["value"] if brief else None
    pages = flowstate.knowledge_load(root, site).get("plan", {}).get("pages", [])
    out, skipped = {}, []

    def built(page):
        for name in page_files(page["path"]):
            raw = plan.get(name)
            raw = raw if raw is not None else flowstate.read_bytes(root, site_folder / name)
            if raw is not None:
                return raw
        return None

    if SITE_LIB in base_files and language:
        old = flowstate.read_bytes(root, site_folder / SITE_LIB)
        text = old.decode("utf-8")
        if not LANG_LINE.search(text):
            skipped.append(SITE_LIB)
        else:
            text = LANG_LINE.sub(
                lambda m: f"{m.group(1)}'{language.split('-')[0].lower()}'", text, 1
            )
            locale = LOCALES.get(language.split("-")[0].lower())
            text = LOCALE_LINE.sub(lambda m: f"{m.group(1)}'{locale}'", text, 1) if locale else text
            if text.encode("utf-8") != old:
                out[SITE_LIB] = text.encode("utf-8")
    if SITEMAP in base_files and pages:
        old = flowstate.read_bytes(root, site_folder / SITEMAP)
        text = old.decode("utf-8")
        found = PATHS_LIST.search(text)
        if not found:
            skipped.append(SITEMAP)
        else:
            entries = ENTRY.findall(found.group(2))
            for page in pages:
                raw = built(page)
                path = _sitemap_path(page["path"])
                if raw is not None and b"noindex" not in raw and path not in entries:
                    entries.append(path)
            listing = "[\n" + "".join(f"  {{ path: '{entry}' }},\n" for entry in entries) + "]"
            text = text[: found.start()] + found.group(1) + listing + ";" + text[found.end() :]
            if text.encode("utf-8") != old:
                out[SITEMAP] = text.encode("utf-8")
    return out, skipped


def apply(context, root: Path, site: str, staged: str) -> dict:
    """Write the staged files (paths as in the site) into the website."""
    record, approval, component, impl = _active(context, root, site)
    source = Path(staged)
    if source.is_symlink() or not source.is_dir():
        raise Failure(
            "STAGE_INVALID",
            path=str(source),
            detail="--staged is a folder that holds the files under their paths in the site",
        )
    plan = {}
    for path in sorted(source.rglob("*")):
        if path.is_dir() and not path.is_symlink():
            continue
        relative = path.relative_to(source).as_posix()
        if path.is_symlink() or not ALLOWED_RE.match(relative):
            raise Failure(
                "STAGE_OUTSIDE",
                path=relative,
                detail="only pages, layouts, components and styles of the site are written",
            )
        plan[relative] = path.read_bytes()
    if not plan:
        raise Failure("STAGE_INVALID", path=str(source), detail="the folder holds no file to write")
    extra, skipped = synced_files(root, site, component, plan, impl["base_files"])
    plan.update(extra)
    site_folder = Path(root) / component["path"]
    written_before = impl.get("files", {})
    originals = {}
    for relative in plan:
        old = flowstate.read_bytes(root, site_folder / relative)
        expected = written_before.get(relative, impl["base_files"].get(relative))
        if (None if old is None else flowstate.sha256(old)) != expected:
            raise Failure(
                "PAGE_CHANGED",
                stopped=True,
                path=str(site_folder / relative),
                detail=f"{relative} is not what it was when the implementation started; nothing was written",
            )
        originals[relative] = old
    backup = Path(root) / DRAFTS / site / "backup" / f"r{approval['revision']:03d}"
    flowstate._ignore_drafts(root)
    for relative, old in originals.items():
        if (
            old is not None
            and relative not in written_before
            and flowstate.read_bytes(root, backup / relative) is None
        ):
            flowstate.write_atomic(root, backup / relative, old)
    done = []
    try:
        for relative, raw in plan.items():
            flowstate.write_atomic(root, site_folder / relative, raw)
            done.append(relative)
    except BaseException:
        for relative in done:
            if originals[relative] is None:
                flowstate.remove_new_file(root, site_folder / relative)
            else:
                flowstate.write_atomic(root, site_folder / relative, originals[relative])
        raise
    impl["files"] = dict(
        written_before, **{relative: flowstate.sha256(raw) for relative, raw in plan.items()}
    )
    impl.pop("checked", None)
    impl.update(status="started", result_sha256=None)
    record["checks"] = None
    flowstate.save_record(root, site, record)
    return {
        "state": "written",
        "files": sorted(plan),
        "backup": str(backup.relative_to(root)),
        "kept_in_step": sorted(extra),
        "not_kept_in_step": skipped,
    }


def check(context, root: Path, site: str) -> dict:
    """`npm run build` and `npm run check` of the site, bound to the files this implementation wrote."""
    record, _, component, impl = _active(context, root, site)
    files = impl.get("files")
    if not files or current(root, component, files) != files:
        raise Failure(
            "IMPLEMENTATION_NOT_DONE",
            detail="the written files are missing or were changed; write them again before checking",
        )
    npm = shutil.which("npm")
    if not npm:
        raise Failure("NPM_MISSING", detail="npm is not installed or not on the PATH")
    results = {}
    for name in ("build", "check"):
        try:
            done = subprocess.run(
                [npm, "run", name],
                cwd=Path(root) / component["path"],
                capture_output=True,
                text=True,
                stdin=subprocess.DEVNULL,
                timeout=CHECK_SECONDS,
            )
            results[name] = {"exit": done.returncode, "output": (done.stdout + done.stderr)[-2000:]}
        except subprocess.TimeoutExpired:
            results[name] = {"exit": None, "output": "did not finish in time"}
        if results[name]["exit"] != 0:
            break
    passed = len(results) == 2 and all(r["exit"] == 0 for r in results.values())
    impl["checked"] = {"files": digest(files), "state": "passed" if passed else "failed"}
    flowstate.save_record(root, site, record)
    return {"state": "passed" if passed else "failed", "results": results}


def finish(context, root: Path, site: str) -> dict:
    record, _, component, impl = _active(context, root, site)
    files = impl.get("files", {})
    changed = [
        name
        for name, digest_ in files.items()
        if name not in SYNCED and digest_ != impl["base_files"].get(name)
    ]
    if (
        INDEX not in files or not changed
    ):  # the start page is part of every build, also when its own text stays as it is
        raise Failure(
            "PAGE_UNCHANGED",
            path=str(Path(root) / component["path"] / INDEX),
            detail="the start page was not written; nothing is recorded as done",
        )
    if current(root, component, files) != files:
        raise Failure(
            "PAGE_CHANGED",
            stopped=True,
            path=str(Path(root) / component["path"] / INDEX),
            detail="a written file was changed afterwards; nothing is recorded as done",
        )
    pages = flowstate.knowledge_load(root, site).get("plan", {}).get("pages", [])
    missing = [
        page["path"]
        for page in pages
        if not any(
            (Path(root) / component["path"] / name).is_file() for name in page_files(page["path"])
        )
    ]
    if missing:
        raise Failure(
            "PAGES_MISSING", value=", ".join(missing), detail="pages of the plan have no file yet"
        )
    state = "unchanged" if impl["status"] == "done" else "implemented"
    impl.update(status="done", result_sha256=files[INDEX])
    flowstate.save_record(root, site, record)
    return {"state": state, "files": sorted(files)}
