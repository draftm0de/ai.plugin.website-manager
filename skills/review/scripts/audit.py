#!/usr/bin/env python3
"""Website plugin, skill `review`: audit, decisions, bounded apply. Driver; prints JSON.

  audit.py audit  [--site S] [--proposals FILE] [--editorial FILE] [--applied ID ...]
  audit.py propose --proposals FILE      (store drafts for existing findings; no audit run)
  audit.py decide ID [ID ...] --status proposed|approved|deferred|wont-do [--reason TEXT] [--change]
  audit.py apply  ID [ID ...]            (only approved findings whose proposal carries a mechanical edit)
  audit.py browser --results FILE [--screenreader]  (judge what the browser showed; browser.py; no build)
  audit.py show                          (validate and summarise the work list; changes nothing)

`--language` sets the language of messages and questions.
Exit codes: 0 clean / clean-with-warnings / done, 1 errors / incomplete / readonly-violated / stopped, 2 a question (site).
An incomplete or readonly-violated result carries the finished message (`code`, `message`); a stop writes it to stderr.

An audit builds into the git-ignored dist/, runs the site's `seo:check` and `a11y:check` independently,
reads their real exit codes and reconciles the one optimize file of the site; no run report is stored. It never
edits site content, never installs dependencies and never runs git write commands.
"""

import difflib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

for _folder in (
    Path(__file__).resolve().parent,
    Path(__file__).resolve().parents[2] / "_shared" / "scripts",
):
    sys.path.insert(0, str(_folder))  # this skill's scripts and the shared package `site_common`

import browser  # noqa: E402
import findings as fx  # noqa: E402
import run_report  # noqa: E402
import store  # noqa: E402
import thirdparty  # noqa: E402
import website_messages  # noqa: E402
import worklist as wl  # noqa: E402
from messages_base import Failure  # noqa: E402
from site_common import manifest, project_files, project_layout, sites  # noqa: E402
from site_common import redact as redaction  # noqa: E402
from site_common.context import context_from  # noqa: E402
from site_common.errors import EXIT_OK, Ask  # noqa: E402

CHECKS = (("seo", "seo:check"), ("a11y", "a11y:check"))
NODE_MIN = (22, 23, 4)
MANUAL = (
    "contrast of text on images and gradients",
    "whether keyboard use and zoom also feel right to a person (their automatic checks are done by review, not by the person)",
    "a screen reader reading the page aloud",
    "whether your texts are correct (read them once)",
    "hero-image alt decisions",
    "redirects, HTTPS/HSTS, headers and the 404 status at the live server (not tested here; the site's requirement note is <site>/rules/serving.md where present)",
    "Search Console / Bing Webmaster registration, DNS",
)
NOT_COVERED = (
    "No Lighthouse run, no live crawling, no ranking or traffic measurement, no GEO criteria (not implemented). "
    "The check scripts are static checks of the built HTML/CSS; contrast, keyboard, zoom and names count only where the browser really showed the page; "
    "editorial suggestions are judgement, not test results."
)


# ------------------------------------------------------------------ helpers


def tail(text: str, lines: int = 40) -> str:
    return redaction.tail("\n".join(text.strip().splitlines()[-lines:]))


def own_files(site: str) -> tuple:
    """What a run writes itself and the read-only guard therefore leaves out; brief and designs beside it stay guarded."""
    return (
        project_layout.optimize_relative(site),
        f"{project_layout.BASE.as_posix()}/{site}/{store.LOCK}",
    )


def source_state(root: Path, exclude: tuple) -> dict:
    """Current project files, independent of Git, excluding local/private output."""
    import hashlib

    hashes = project_files.snapshot(root, exclude=exclude)
    digest = hashlib.sha256(
        "\n".join(f"{k}\0{v}" for k, v in sorted(hashes.items())).encode()
    ).hexdigest()
    return {"digest": digest, "hashes": hashes}


def state_diff(a: dict, b: dict) -> list:
    return project_files.changed(a["hashes"], b["hashes"])


def run_cmd(argv, cwd: Path, timeout: int) -> dict:
    started = time.monotonic()
    rec = {"argv": argv, "exit": None, "error": None, "stdout": "", "stderr": "", "seconds": 0.0}
    try:
        p = subprocess.run(
            argv,
            cwd=cwd,
            capture_output=True,
            timeout=timeout,
            env={**os.environ, "NO_COLOR": "1", "FORCE_COLOR": "0"},
        )
        rec.update(
            exit=p.returncode,
            stdout=p.stdout.decode("utf-8", "replace"),
            stderr=p.stderr.decode("utf-8", "replace"),
        )
    except FileNotFoundError as error:
        rec["error"] = f"cannot start: {error.filename or argv[0]}"
    except subprocess.TimeoutExpired:
        rec["error"] = f"timed out after {timeout} s"
    rec["seconds"] = round(time.monotonic() - started, 1)
    return rec


def display(argv) -> str:
    return " ".join(Path(argv[0]).name if i == 0 else a for i, a in enumerate(argv))


class Gap(str):
    """A missing prerequisite: the line the run result names, plus the failure a message names."""

    def __new__(cls, text, failure):
        self = super().__new__(cls, text)
        self.failure = failure
        return self


def prerequisites(root: Path, site_path: str, npm) -> tuple:
    """Return (problems, npm_argv0). Nothing is installed; every gap is reported."""
    problems = []
    site = root / site_path
    npm_path = npm or shutil.which("npm")
    if not npm_path:
        problems.append(Gap("npm not found on PATH", Failure("TOOL_MISSING", tool="npm")))
    elif not npm:
        node = shutil.which("node")
        if not node:
            problems.append(Gap("node not found on PATH", Failure("TOOL_MISSING", tool="node")))
        else:
            out = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
            m = re.match(r"v(\d+)\.(\d+)\.(\d+)", out)
            if not m or tuple(int(x) for x in m.groups()) < NODE_MIN:
                least = ".".join(map(str, NODE_MIN))
                failure = (
                    Failure("NODE_TOO_OLD", value=out, least=least)
                    if out
                    else Failure("NODE_VERSION_UNKNOWN", least=least)
                )
                problems.append(
                    Gap(
                        f"Node {out or 'unknown'} is older than {least} (package.json engines)",
                        failure,
                    )
                )
    pkg = site / "package.json"
    scripts = {}
    if not pkg.is_file():
        problems.append(
            Gap(f"{site_path}/package.json missing", Failure("PACKAGE_MISSING", path=str(pkg)))
        )
    else:
        try:
            scripts = json.loads(pkg.read_text(encoding="utf-8")).get("scripts", {})
        except json.JSONDecodeError:
            problems.append(
                Gap(
                    f"{site_path}/package.json is not valid JSON",
                    Failure("FILE_NOT_JSON", path=str(pkg)),
                )
            )
    if "build" not in scripts:
        problems.append(
            Gap("package.json has no 'build' script", Failure("PACKAGE_NO_BUILD", path=str(pkg)))
        )
    if not (site / "node_modules").is_dir():
        problems.append(
            Gap(
                f"dependencies missing: {site_path}/node_modules does not exist. This audit never installs; run `npm ci` in {site_path} yourself, then audit again",
                Failure("AUDIT_NEEDS_PACKAGES", path=str(site)),
            )
        )
    if not (site / "package-lock.json").is_file():
        problems.append(
            Gap(
                "no package-lock.json: dependencies cannot be installed reproducibly",
                Failure("AUDIT_NEEDS_LOCKFILE", path=str(site)),
            )
        )
    for folder in ("dist", "node_modules", ".astro"):
        if not project_files.is_ignored(root, f"{site_path}/{folder}/x"):
            problems.append(
                Gap(
                    f"{site_path}/{folder}/ is not git-ignored: declare build output in the project-local .gitignore",
                    Failure("OUTPUT_NOT_IGNORED", path=f"{site_path}/{folder}"),
                )
            )
    return problems, npm_path


# ------------------------------------------------------------------ execution of one audit


def execute(root: Path, component: dict, npm, hooks) -> dict:
    site, site_path = component["name"], component["path"]
    exclude = own_files(site)
    before = source_state(root, exclude)
    problems, npm_path = prerequisites(root, site_path, npm)
    scripts = {}
    pkg = root / site_path / "package.json"
    if pkg.is_file():
        try:
            scripts = json.loads(pkg.read_text(encoding="utf-8")).get("scripts", {})
        except json.JSONDecodeError:
            pass
    run = {
        "build": None,
        "checks": {},
        "families": {},
        "prereq": problems,
        "before": before,
        "after": None,
        "changed": [],
        "retried": [],
    }
    cwd = root / site_path
    build_ok = False
    if not problems:
        for attempt in (1, 2):  # an aborted step is repeated once, and the run says so (R12)
            run["build"] = run_cmd([npm_path, "run", "build"], cwd, 900)
            build_ok = run["build"]["exit"] == 0 and (cwd / "dist").is_dir()
            if build_ok:
                break
            if attempt == 1:
                run["retried"].append("build")
    for family, script in CHECKS:
        fam = {"complete": False, "reason": "", "raw": [], "exit": None, "pages": None}
        run["families"][family] = fam
        if problems:
            fam["reason"] = "prerequisites missing: " + "; ".join(problems)
        elif not build_ok:
            fam["reason"] = (
                "build failed or produced no dist/; not checking, a stale dist/ from an earlier build must not count"
            )
        elif script not in scripts:
            fam["reason"] = (
                f"site has no '{script}' script: no machine audit available for {family}"
            )
        else:
            for attempt in (1, 2):  # an aborted check is repeated once, and the run says so (R12)
                rec = run_cmd([npm_path, "run", script], cwd, 600)
                parsed = None if rec["error"] else fx.parse_output(rec["stdout"], rec["exit"])
                if parsed and parsed["status"] == "ok":
                    break
                if attempt == 1:
                    run["retried"].append(family)
            run["checks"][family] = rec
            fam["exit"] = rec["exit"]
            if rec["error"]:
                fam["reason"] = rec["error"]
                continue
            fam["pages"] = parsed["pages"]
            if parsed["status"] != "ok":
                fam["reason"] = "output not evaluable: " + parsed["reason"]
                continue
            fam["complete"] = True
            fam["raw"] = fx.collect(family, parsed)
    if hooks and hooks.get("after_checks"):
        hooks["after_checks"]()
    after = source_state(root, exclude)
    run["after"] = after
    run["changed"] = state_diff(before, after)
    if run["changed"]:
        for fam in run["families"].values():
            if fam["complete"]:
                fam["complete"] = False
                fam["reason"] = (
                    "read-only guard violated during the run; results are not trusted for closing findings"
                )
        run["status"] = "readonly-violated"
    elif any(not f["complete"] for f in run["families"].values()):
        run["status"] = "incomplete"
    elif any(r["class"] == fx.ERROR for f in run["families"].values() for r in f["raw"]):
        run["status"] = "errors"
    elif any(f["raw"] for f in run["families"].values()):
        run["status"] = "clean-with-warnings"
    else:
        run["status"] = "clean"
    return run


# ------------------------------------------------------------------ the built site


def built_files(root: Path, site_path: str):
    """(URL, file) of every built page; the URLs are those the preview server answers."""
    dist = root / site_path / "dist"
    for path in sorted(dist.rglob("*.html")) if dist.is_dir() else []:
        rel = path.relative_to(dist).as_posix()
        yield (
            "/"
            + (
                rel[: -len("index.html")]
                if rel == "index.html" or rel.endswith("/index.html")
                else rel[: -len(".html")]
            ),
            path,
        )


VOID_TAGS = frozenset("area base br col embed hr img input link meta source track wbr".split())


class _Placeholders(HTMLParser):
    """The text of every element marked `data-open-fact`: a fact the owner has not given yet (design rules)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found, self.depth, self.text = [], 0, []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID_TAGS and (self.depth or "data-open-fact" in dict(attrs)):
            self.depth += 1

    def handle_endtag(self, tag):
        if self.depth and tag not in VOID_TAGS:
            self.depth -= 1
            if not self.depth:
                text = " ".join("".join(self.text).split())
                self.found, self.text = self.found + ([text] if text else []), []

    def handle_data(self, data):
        if self.depth:
            self.text.append(data)


def placeholders(root: Path, site_path: str) -> list:
    """[{"page", "text"}] for every placeholder a visitor of a built page sees, each once per page."""
    found = []
    for url, path in built_files(root, site_path):
        parser = _Placeholders()
        parser.feed(path.read_text(encoding="utf-8", errors="replace"))
        found += [{"page": url, "text": text} for text in dict.fromkeys(parser.found)]
    return found


def built_pages(root: Path, site_path: str) -> dict:
    """{URL: visible text} of every built page."""
    pages = {}
    for url, path in built_files(root, site_path):
        body = re.sub(
            r"(?is)<(script|style)\b.*?</\1>",
            " ",
            path.read_text(encoding="utf-8", errors="replace"),
        )
        pages[url] = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", body)).split())
    return pages


# ------------------------------------------------------------------ commit


def load_state(root, site):
    text, sha = store.read_worklist(root, site)
    if text is None:
        return wl.new_state(site), None
    return wl.parse(text, site), sha


def make_verify(root: Path):
    def verify(spec):
        path = (root / spec["file"]).resolve()
        if root.resolve() not in path.parents or not path.is_file():
            return False, f"{spec['file']} not readable"
        content = path.read_text(encoding="utf-8")
        if "present" in spec:
            return spec["present"] in content, f"{spec['file']} contains the proposed text"
        if "absent" in spec:
            return spec["absent"] not in content, f"{spec['file']} no longer contains the old text"
        return False, "no verify condition"

    return verify


def require_texts_found(root: Path, state: dict, editorial) -> None:
    """A new suggestion that ends when a text is gone must find that text now, else it would count as done at once."""
    verify = make_verify(root)
    for item in editorial or []:
        proposal = item.get("proposal") or {}
        spec = proposal.get("verify") or {}
        if "absent" not in spec or wl.find_editorial(
            state, wl.editorial_raw(item), proposal.get("current")
        ):
            continue
        held, _ = verify(spec)
        path = root / spec["file"]
        if held or not path.is_file():
            raise Failure("EDITORIAL_TEXT_NOT_FOUND", path=str(path), value=spec["absent"])


def do_audit(
    root: Path,
    component: dict,
    *,
    npm=None,
    now=None,
    proposals=None,
    editorial=None,
    applied=(),
    mode="audit",
    applied_info=None,
    hooks=None,
) -> dict:
    root = root.resolve()
    now = now or datetime.now().astimezone()
    site = component["name"]
    store.site_root(root, site)
    state0, sha0 = load_state(root, site)  # a damaged list stops the run before anything is built
    for fid in applied:
        f = next((x for x in state0["findings"] if x["id"] == fid), None)
        if mode == "apply":
            break  # do_apply already checked under the lock; re-validated at commit
        if not f or f["status"] != "approved":
            raise Failure("APPLIED_NOT_APPROVED", value=fid)
    require_texts_found(root, state0, editorial)
    run = execute(root, component, npm, hooks)
    try:
        return _commit(
            root,
            component,
            run,
            sha0,
            now=now,
            proposals=proposals,
            editorial=editorial,
            applied=applied,
            mode=mode,
            applied_info=applied_info,
            hooks=hooks,
        )
    except Exception as error:  # say what this run left behind (read by main)
        if run["build"]:
            error.kept = ("unsure" if run["changed"] else "site_files_kept", {})
        raise


def step_output(run: dict) -> dict:
    """The end of the output of every step that failed, for the answer of this run only; secrets redacted."""
    records = ([("build", run["build"])] if run["build"] else []) + list(run["checks"].items())
    return {
        name: tail(rec["stdout"] + "\n" + rec["stderr"])
        for name, rec in records
        if rec["exit"] != 0 or not run["families"].get(name, {"complete": True})["complete"]
    }


def _commit(
    root, component, run, sha0, *, now, proposals, editorial, applied, mode, applied_info, hooks
) -> dict:
    """Reconcile the work list with one audit run and report the run; nothing else is stored."""
    site = component["name"]
    if hooks and hooks.get("before_commit"):
        hooks["before_commit"]()
    with store.Lock(root, site):
        state, sha = load_state(root, site)
        rebased = sha != sha0
        # a decision made meanwhile wins: only findings still approved count as applied
        still = tuple(
            i
            for i in applied
            if any(x["id"] == i and x["status"] == "approved" for x in state["findings"])
        )
        changes, done = wl.reconcile(
            state,
            run,
            now=now,
            proposals=proposals,
            editorial=editorial,
            applied=still,
            root=root,
            site_path=component["path"],
            verify_fn=make_verify(root),
        )
        pages = (
            built_pages(root, component["path"])
            if run["build"] and run["build"]["exit"] == 0 and not run["changed"]
            else {}
        )
        if pages:
            for finding in [
                x
                for x in state["findings"]
                if x["family"] == "browser" and x["location"] not in pages
            ]:
                state["findings"].remove(finding)  # the page is gone
                done.append(finding)
                changes["resolved"].append(finding["id"])
        if hooks and hooks.get("before_replace"):
            hooks["before_replace"]()
        store.replace_worklist(root, site, wl.render(state), sha)
    ordered = sorted(state["findings"], key=lambda f: f["id"])
    sections = {
        s: [f for f in ordered if wl.section_of(f) == s] for s in ("open", "deferred", "rejected")
    }
    result = {
        "site": site,
        "status": run["status"],
        "exit_code": 0 if run["status"] in ("clean", "clean-with-warnings") else 1,
        "worklist": project_layout.optimize_relative(site),
        "checks": {
            f: {"complete": v["complete"], "exit": v["exit"], "reason": v["reason"]}
            for f, v in run["families"].items()
        },
        "build_exit": run["build"]["exit"] if run["build"] else None,
        "retried": run["retried"],
        "aborted": (
            ["build"]
            if "build" in run["retried"]
            and run["build"]
            and (run["build"]["exit"] != 0 or not pages)
            else [name for name, fam in run["families"].items() if not fam["complete"]]
        ),
        "changes": {k: v for k, v in changes.items() if v},
        "new": [wl.view(f) for f in sections["open"] if f["id"] in changes["new"]],
        "open": [wl.view(f) for f in sections["open"] if f["id"] not in changes["new"]],
        "deferred": [wl.view(f) for f in sections["deferred"]],
        "done": [
            {k: f[k] for k in ("id", "title", "location", "family", "criterion")} for f in done
        ],
        "counts": {s: len(v) for s, v in sections.items()},
        "rebased": rebased,
        "readonly_violations": run["changed"],
        "prerequisites": [str(p) for p in run["prereq"]],
        "output": step_output(run),
        "pages": sorted(pages),
        "browser_checks": list(browser.CHECKS),
        "on_request": list(browser.ON_REQUEST),
        "manual_checks": list(MANUAL),
        "limits": NOT_COVERED,
    }
    if pages:
        result["placeholders"] = placeholders(
            root, component["path"]
        )  # open facts a visitor sees (R46)
        result["external"] = thirdparty.scan(
            root / component["path"] / "dist", component.get("domain")
        )  # R49
    if editorial is not None:
        result["texts_read"] = (
            True  # the texts were read and what was noticed (maybe nothing) was passed (R46)
        )
    if applied:
        result["rechecked"] = list(applied)  # the run after an implementation
    if applied_info:
        result["applied"] = applied_info
    failure = run_failure(component, run, root)
    if (
        failure
    ):  # incomplete or readonly-violated: the finished message is added where it is printed (R7)
        if run["changed"]:
            failure.kept = (
                "approved_files_changed" if mode == "apply" else "files_changed_list",
                {},
            )
        else:
            failure.kept = ("approved_written" if mode == "apply" else "list_written", {})
        result["code"], result["failure"] = failure.code, failure
    return result


def run_failure(component: dict, run: dict, root: Path):
    """The failure of a run that could not vouch for the site; None for a run with a result (findings are data)."""
    site, folder = component["name"], str(root / component["path"])
    if run["status"] == "readonly-violated":
        return Failure("AUDIT_CHANGED_FILES", path=", ".join(run["changed"]), stopped=True)
    if run["status"] != "incomplete":
        return None
    if run["prereq"]:
        first = run["prereq"][0].failure
        return Failure(first.code, **first.facts)
    if (
        not run["build"]
        or run["build"]["exit"] != 0
        or not (root / component["path"] / "dist").is_dir()
    ):
        return Failure("AUDIT_BUILD_FAILED", site=site, path=folder)
    family = next(name for name, result in run["families"].items() if not result["complete"])
    return Failure(
        "AUDIT_CHECK_INCOMPLETE",
        value=website_messages.term(family),
        site=site,
        path=folder,
        script=dict(CHECKS)[family],
    )


# ------------------------------------------------------------------ decide / apply / show


def do_decide(
    root: Path, component: dict, ids, status, *, reason=None, change=False, hooks=None
) -> dict:
    root = root.resolve()
    site = component["name"]
    store.site_root(root, site)
    with store.Lock(root, site):
        text, sha = store.read_worklist(root, site)
        if text is None:
            raise Failure("NO_WORKLIST", site=site)
        state = wl.parse(text, site)
        messages = wl.decide(state, ids, status, reason=reason, change=change)
        if hooks and hooks.get("before_replace"):
            hooks["before_replace"]()
        if wl.render(state) != text:
            store.replace_worklist(root, site, wl.render(state), sha)
    return {"site": site, "messages": messages}


def do_propose(root: Path, component: dict, proposals: dict) -> dict:
    root = root.resolve()
    site = component["name"]
    store.site_root(root, site)
    with store.Lock(root, site):
        text, sha = store.read_worklist(root, site)
        if text is None:
            raise Failure("NO_WORKLIST", site=site)
        state = wl.parse(text, site)
        changes = wl.propose(state, proposals)
        if changes["proposal_changed"]:
            store.replace_worklist(root, site, wl.render(state), sha)
    return {"site": site, "changes": {k: v for k, v in changes.items() if v}}


def _change_list(root: Path, component: dict, change):
    """Read the work list, let `change(state)` alter it and store it; the result of `change` and the new state."""
    site = component["name"]
    store.site_root(root, site)
    with store.Lock(root, site):
        text, sha = store.read_worklist(root, site)
        if text is None:
            raise Failure("NO_WORKLIST", site=site)
        state = wl.parse(text, site)
        value = change(state)
        if wl.render(state) != text:
            store.replace_worklist(root, site, wl.render(state), sha)
    return value, state


def do_browser(
    root: Path, component: dict, document, *, path="browser results", screenreader=False, now=None
) -> dict:
    """Store what the browser showed for the pages of the last build. A check without data stays open and is named."""
    root = root.resolve()
    now = now or datetime.now().astimezone()
    judged = browser.evaluate(document, path, screenreader)
    checks = browser.CHECKS + (browser.ON_REQUEST if screenreader else ())
    pages = built_pages(root, component["path"])
    named = {url for _, url in (*judged["covered"], *judged["half"])} | {
        item["location"] for item in judged["raw"]
    }
    unknown = sorted(named - set(pages))
    if unknown:
        raise Failure("BROWSER_PAGE_UNKNOWN", value=", ".join(unknown))
    (changes, done), state = _change_list(
        root,
        component,
        lambda s: wl.reconcile_browser(s, judged, now=now, root=root, site_path=component["path"]),
    )
    mine = sorted((f for f in state["findings"] if f["family"] == "browser"), key=lambda f: f["id"])
    return {
        "site": component["name"],
        "checked": {c: sorted(u for check, u in judged["covered"] if check == c) for c in checks},
        "not_checked": {
            c: sorted(u for u in pages if (c, u) not in judged["covered"]) for c in checks
        },
        "half": {
            c: {u: s for (check, u), s in judged["half"].items() if check == c and u in pages}
            for c in checks
        },
        "found": {
            c: sum(
                1 for f in mine if f["status"] != "wont-do" and f["criterion"].split(".")[1] == c
            )
            for c in checks
        },
        "left": {
            c: sum(
                1 for f in mine if f["status"] == "wont-do" and f["criterion"].split(".")[1] == c
            )
            for c in checks
        },
        "unmeasured": judged["unmeasured"],
        "changes": {k: v for k, v in changes.items() if v},
        "new": [wl.view(f) for f in mine if f["id"] in changes["new"]],
        "open": [
            wl.view(f) for f in mine if f["id"] not in changes["new"] and wl.section_of(f) == "open"
        ],
        "done": [
            {k: f[k] for k in ("id", "title", "location", "family", "criterion")} for f in done
        ],
        "rejected_count": sum(1 for f in mine if f["status"] == "wont-do"),
        **({} if screenreader else {"on_request": list(browser.ON_REQUEST)}),
    }


def do_report(
    root: Path, component: dict, runs, browser_run=None, *, language="en", plugin="", paths=()
) -> dict:
    """The finished report of this call: the work list plus what the audit, apply and browser results say. Writes nothing."""
    root = root.resolve()
    given = [*runs, *([browser_run] if browser_run is not None else [])]
    problem = Failure(
        "INPUT_UNREADABLE",
        path=", ".join(str(p) for p in paths),
        more="not the result of this site's audit or browser call",
    )
    if not all(isinstance(r, dict) and r.get("site") == component["name"] for r in given):
        raise problem
    text, _ = store.read_worklist(root, component["name"])
    state = (
        wl.parse(text, component["name"]) if text is not None else wl.new_state(component["name"])
    )
    try:
        return {
            "site": component["name"],
            "report_text": run_report.render(language, state, list(runs), browser_run, plugin),
        }
    except (KeyError, TypeError, AttributeError) as error:
        raise problem from error


def _edit_target(root: Path, site_path: str, rel: str) -> Path:
    p = Path(rel)
    if p.is_absolute() or ".." in p.parts:
        raise Failure("APPLY_PATH_INVALID", path=rel)
    if not rel.startswith(site_path.rstrip("/") + "/"):
        raise Failure("APPLY_PATH_OUTSIDE", path=rel, site=site_path)
    current = root
    for part in p.parts:
        current = current / part
        if current.is_symlink():
            raise Failure("APPLY_PATH_LINK", path=rel)
    if not current.is_file():
        raise Failure("APPLY_FILE_MISSING", path=rel)
    if project_files.private(p.parts) or project_files.IgnoreRules(root).ignored(rel):
        raise Failure("APPLY_FILE_PRIVATE", path=rel)
    return current


def _read_exact(path: Path, rel: str) -> str:
    """The file as UTF-8 text with its line endings untouched (no newline translation); anything else is refused."""
    try:
        return path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise Failure("APPLY_FILE_NOT_TEXT", path=rel, more=str(error)) from error


def do_apply(root: Path, component: dict, ids, *, npm=None, now=None, hooks=None) -> dict:
    root = root.resolve()
    now = now or datetime.now().astimezone()
    site, site_path = component["name"], component["path"]
    ids = list(dict.fromkeys(ids))  # a repeated ID is applied once
    store.site_root(root, site)
    if hooks and hooks.get("before_apply"):
        hooks["before_apply"]()
    # Approval check and source change happen under one lock, on the freshly read work list: a decision made
    # meanwhile (wont-do, deferred, new proposal) is seen before anything is written, and no decision is overwritten.
    with store.Lock(root, site):
        state, _ = load_state(root, site)
        by_id = {f["id"]: f for f in state["findings"]}
        plan = []
        for fid in ids:
            f = by_id.get(fid)
            if f is None:
                raise Failure("FINDING_UNKNOWN", value=fid)
            if f["status"] != "approved":
                raise Failure(
                    "APPLY_NOT_APPROVED", value=fid, status=website_messages.term(f["status"])
                )
            if f["approved_basis"] != wl.basis_hash(f):
                raise Failure("APPLY_APPROVAL_VOID", value=fid)
            if not f["proposal"]["edits"]:
                raise Failure("APPLY_NO_EDIT", value=fid)
            plan.append(f)
        problems, _ = prerequisites(root, site_path, npm)
        if problems:
            first = problems[0].failure  # a change that cannot be verified is not written
            more = {"more": "; ".join(problems)} if len(problems) > 1 else {}
            raise Failure(first.code, **more, **first.facts)
        originals, spans = {}, {}
        for f in plan:
            for e in f["proposal"]["edits"]:
                path = _edit_target(root, site_path, e["file"])
                if path not in originals:
                    originals[path] = _read_exact(path, e["file"])
                content = originals[path]
                if not e["find"]:
                    raise Failure("APPLY_EMPTY_TEXT", value=f["id"])
                if e["find"] == e["replace"]:
                    raise Failure("APPLY_NO_CHANGE", value=f["id"])
                n = content.count(e["find"])
                if n != 1:
                    raise Failure("APPLY_TEXT_COUNT", value=f["id"], count=n, path=e["file"])
                start = content.find(e["find"])
                spans.setdefault(path, []).append(
                    (start, start + len(e["find"]), e["replace"], f["id"], e["file"])
                )
        # every span refers to the ORIGINAL content; overlapping or contradicting spans are refused before the first write
        for path, items in spans.items():
            items.sort()
            for (s1, e1, _, id1, rel), (s2, e2, _, id2, _) in zip(items, items[1:]):
                if s2 < e1:
                    raise Failure("APPLY_OVERLAP", first=id1, second=id2, path=rel)
        exclude = own_files(site)
        s0 = source_state(root, exclude)
        contents = dict(originals)
        for path, items in spans.items():
            new = originals[path]
            for start, end, replace, _, _ in sorted(
                items, reverse=True
            ):  # from the end: earlier offsets stay valid
                new = new[:start] + replace + new[end:]
            contents[path] = new
        written = []
        try:
            for path, new in contents.items():
                if new == originals[path]:
                    continue
                fd, tmp = tempfile.mkstemp(prefix=".optimize-apply-", dir=path.parent)
                try:
                    with os.fdopen(fd, "wb") as h:
                        h.write(new.encode("utf-8"))
                    os.chmod(tmp, path.stat().st_mode & 0o7777)
                    os.replace(tmp, path)
                except BaseException:
                    Path(tmp).unlink(missing_ok=True)
                    raise
                written.append(path)
        except BaseException as error:
            for path in written:
                path.write_bytes(originals[path].encode("utf-8"))
            error.kept = (
                "restored",
                {},
            )  # not reached when restoring itself fails: then "not known"
            raise
        try:
            files = sorted(p.relative_to(root).as_posix() for p in written)
            diff = ""
            for p in written:
                rel = p.relative_to(root).as_posix()
                diff += "".join(
                    difflib.unified_diff(
                        originals[p].splitlines(True),
                        contents[p].splitlines(True),
                        f"a/{rel}",
                        f"b/{rel}",
                    )
                )
            s1 = source_state(root, exclude)
            stray = [
                c for c in state_diff(s0, s1) if c not in files and not c.startswith("git status")
            ]
            if stray:
                failure = Failure("APPLY_OTHER_FILES_CHANGED", path=", ".join(stray), stopped=True)
                failure.kept = ("approved_files_changed", {})
                raise failure
        except Exception as error:  # the source change is already on disk
            if not hasattr(error, "kept"):
                error.kept = ("approved_written", {})
            raise
    try:
        return do_audit(
            root,
            component,
            npm=npm,
            now=now,
            applied=tuple(ids),
            mode="apply",
            applied_info={"ids": list(ids), "files": files, "diff": diff},
            hooks=hooks,
        )
    except Exception as error:  # the source change is already on disk
        error.kept = ("approved_written", {})
        raise


def summarize(root: Path, component: dict) -> dict:
    site = component["name"]
    text, _ = store.read_worklist(root.resolve(), site)
    if text is None:
        return {"site": site, "worklist": None, "detail": "no work list yet"}
    state = wl.parse(text, site)

    def rows(sec):
        return [
            wl.view(f)
            for f in sorted(state["findings"], key=lambda x: x["id"])
            if wl.section_of(f) == sec
        ]

    return {
        "site": site,
        "worklist": project_layout.optimize_relative(site),
        "last_run": state["last_run"],
        "open": rows("open"),
        "deferred": rows("deferred"),
        "rejected": rows("rejected"),
    }


# ------------------------------------------------------------------ CLI


def configure(p):
    p.add_argument(
        "command", choices=["audit", "propose", "decide", "apply", "show", "browser", "report"]
    )
    p.add_argument("ids", nargs="*", help="finding IDs (decide, apply)")
    p.add_argument("--site")
    p.add_argument("--cwd")
    p.add_argument("--last")
    p.add_argument("--root")
    p.add_argument("--status")
    p.add_argument("--reason")
    p.add_argument("--change", action="store_true", help="explicitly change an earlier decision")
    p.add_argument("--proposals", help="JSON file: {identity key or finding ID: proposal}")
    p.add_argument("--editorial", help="JSON file: list of editorial suggestions")
    p.add_argument(
        "--applied", nargs="*", default=[], help="approved IDs implemented by hand, to be rechecked"
    )
    p.add_argument(
        "--results", help="browser: JSON file with what the browser showed (see browser.py)"
    )
    p.add_argument(
        "--screenreader",
        action="store_true",
        help="browser: the person asked for the screen reader check",
    )
    p.add_argument(
        "--run",
        action="append",
        help="report: file with the output of an audit or apply of this call (repeatable)",
    )
    p.add_argument("--browser-run", help="report: file with the output of `browser` of this call")


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise Failure("INPUT_UNREADABLE", path=str(path), more=str(error)) from error


def run(context, args, language="en") -> dict:
    root = Path(args.root).resolve() if args.root else Path.cwd().resolve()
    component = sites.resolve(sites.load(context, root), root, args.site, args.cwd, args.last)[
        "component"
    ]
    manifest.require_consistent(
        root, component
    )  # contradictions stop before build, report or worklist
    if args.command == "audit":
        return do_audit(
            root,
            component,
            applied=tuple(args.applied),
            proposals=read_json(args.proposals) if args.proposals else None,
            editorial=read_json(args.editorial) if args.editorial else None,
        )
    if args.command == "propose":
        if not args.proposals:
            raise Failure("ARGS_INVALID")
        return do_propose(root, component, read_json(args.proposals))
    if args.command == "decide":
        if not args.ids or not args.status:
            raise Failure("ARGS_INVALID")
        return do_decide(
            root, component, args.ids, args.status, reason=args.reason, change=args.change
        )
    if args.command == "browser":
        if not args.results:
            raise Failure("ARGS_INVALID")
        return do_browser(
            root,
            component,
            read_json(args.results),
            path=args.results,
            screenreader=args.screenreader,
        )
    if args.command == "report":
        if not args.run:
            raise Failure("ARGS_INVALID")
        return do_report(
            root,
            component,
            [read_json(p) for p in args.run],
            read_json(args.browser_run) if args.browser_run else None,
            language=language,
            plugin=context.plugin,
            paths=[*args.run, *([args.browser_run] if args.browser_run else [])],
        )
    if args.command == "apply":
        if not args.ids:
            raise Failure("ARGS_INVALID")
        return do_apply(root, component, args.ids)
    return summarize(root, component)


def _say_kept(failure, language):
    kept = getattr(failure, "kept", None)
    if kept:
        failure.facts["changed"] = website_messages.changed(kept[0], language, **kept[1])


def main(argv=None, out=None, err=None, context=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    context = context or context_from(__file__)

    def body(args, language, stream):
        try:
            result = run(context, args, language)
        except Failure as failure:
            _say_kept(failure, language)
            raise
        except Ask:
            raise
        except Exception as error:  # reports or sources may be written already
            kept = getattr(error, "kept", ("unsure", {}))
            raise Failure(
                "FILE_OPERATION_FAILED",
                changed=website_messages.changed(kept[0], language, **kept[1]),
                more=str(error),
            ) from error
        if (
            "report_text" in result
        ):  # the person reads it as it is, so it is printed as text, not as data
            stream.write(result["report_text"] + "\n")
            return EXIT_OK
        if "on_request" in result:  # the screen reader check did not run in this call (R38)
            result["hint"] = website_messages.screenreader_hint(
                language, context.plugin, result["site"]
            )
        if "not_checked" in result:  # what the browser part of the answer says, word for word (R38)
            result["summary"] = website_messages.browser_summary(
                language,
                result["checked"],
                result["found"],
                result["unmeasured"],
                result["left"],
                result["half"],
            )
            result["unchecked"] = website_messages.browser_unchecked(
                language, result["not_checked"], result["half"], result["unmeasured"]
            )
        failure = result.pop("failure", None)
        if failure:
            _say_kept(failure, language)
            result["message"] = website_messages.message(
                failure, language, context.plugin, "review"
            )
        stream.write(sites.as_json(result) + "\n")
        return result.get("exit_code", EXIT_OK)

    return website_messages.run_command(
        "review", argv, context.plugin, configure, body, out or sys.stdout, err or sys.stderr, Ask
    )


if __name__ == "__main__":
    sys.exit(main())
