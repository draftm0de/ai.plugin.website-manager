"""Static Astro sites: create, adopt, plan and verify (behaviour: references/setup.md).

One planner (`make_plan`) computes everything a run would do and validates it; `setup plan` prints it and stops,
`create`/`adopt` apply exactly that plan. So the pre-write verdict of plan and run cannot differ.
Python standard library only. Nothing here commits, pushes, talks to a server or installs globally.
"""

import copy
import hashlib
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import manifest
import ownership
import scratch
import validate
import website_messages
from clone import TPL, render, unresolved
from errors import Ask
from messages_base import Failure
from site_common import consistency, project_files, project_layout, redact
from site_common import manifest as shared_manifest
from site_common.context import Context

OUTPUT_DIRS = ("node_modules", "dist", ".astro")  # git-ignored local output of install/build
LOCKFILE = "package-lock.json"
SEGMENT_RE = re.compile(r"^[A-Za-z0-9._-]+$")
ENV_RE = re.compile(r"^[A-Za-z0-9._-]+$")
TAIL_LINES = 40
STEPS = ("install", "build", "check")
OPTION_OF = {
    "type": "--type",
    "title": "--title",
    "aliases": "--alias",
    "port": "--port",
    "environment": "--environment",
    "domain": "--domain",
    "path": "--path",
}  # stored setting -> the option of the call that names it

# Injection points for tests (a failing write/rename/removal must roll back).
_replace = os.replace  # commit step: temp file -> final name
_restore = os.replace  # rollback: put the previous content back
_unlink = os.unlink  # rollback: remove a file this run created


def _write_all(fd, data):
    view = memoryview(data)
    while view:
        view = view[os.write(fd, view) :]


_write = _write_all  # test injection: write the bytes of a staged file


class _Halt(Exception):
    """Planning cannot continue; the problem is already recorded."""


@dataclass
class Options:
    operation: str  # create | adopt | verify
    site: str  # stable internal site ID (manifest name, folder name, ownership key)
    root: str = None
    site_type: str = None
    sites_dir: str = None
    title: str = None
    aliases: tuple = ()
    port: int = None
    environment: str = None
    build: bool = False
    domain: str = None  # public domain, only when explicitly given
    language: str = "en"  # language of questions and messages (the operator language)
    context: Context = field(
        kw_only=True
    )  # where the plugin's schema and templates lie, and its name


@dataclass
class Write:
    path: Path
    data: bytes  # None for kind "dir"
    kind: str  # file | dir
    reason: str = ""


@dataclass
class Plan:
    operation: str
    site: str
    problems: list = field(
        default_factory=list
    )  # [(level, Failure | Ask)] level: ask | invalid | conflict
    language: str = "en"
    context: Context = field(kw_only=True)
    changes: list = field(default_factory=list)  # [{"path", "action", "reason"}]
    findings: list = field(default_factory=list)  # [{"level": blocking|warning, "text"}]
    notes: list = field(default_factory=list)
    writes: list = field(default_factory=list)
    unchanged: bool = False
    root: Path = None
    site_dir: Path = None
    rel_site: str = ""
    type_cfg: dict = None
    component: dict = None
    tree_before: str = None
    manifest_file: Path = None
    templates_rendered: dict = field(default_factory=dict)  # site-relative path -> bytes (create)

    def add(self, level, problem):
        self.problems.append((level, problem))

    def change(self, path, action, reason=""):
        self.changes.append({"path": path, "action": action, "reason": reason})

    @property
    def state(self):
        levels = {level for level, _ in self.problems}
        for level, state in (
            ("ask", "needs-input"),
            ("invalid", "invalid"),
            ("conflict", "conflict"),
        ):
            if level in levels:
                return state
        return "unchanged" if self.unchanged else "ok"


# ---------------------------------------------------------------- helpers


def sha_file(path: Path):
    return ownership.sha256(path.read_bytes()) if path.is_file() else None


def tree_hash(folder: Path) -> str:
    """Hash of every file (path, content) and symlink below folder, except node_modules."""
    digest = hashlib.sha256()
    for current, dirs, files in os.walk(folder, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not (Path(current) == folder and d == "node_modules"))
        for name in sorted(files + [d for d in dirs if (Path(current) / d).is_symlink()]):
            path = Path(current) / name
            rel = path.relative_to(folder).as_posix()
            if path.is_symlink():
                digest.update(f"L {rel} {os.readlink(path)}\n".encode())
            else:
                digest.update(f"F {rel} {ownership.sha256(path.read_bytes())}\n".encode())
    return digest.hexdigest()


def check_rel_dir(value, label) -> str:
    why = None
    if not isinstance(value, str) or not value:
        why = "must be a relative folder path inside the repository"
    elif value.startswith("/") or "\\" in value or re.match(r"^[A-Za-z]:", value):
        why = "is an absolute path; it must be relative to the repository root"
    else:
        for part in value.split("/"):
            if part in ("", ".", ".."):
                why = f"contains '{part or 'an empty segment'}'; no '..' or empty segments allowed"
            elif not SEGMENT_RE.match(part):
                why = "contains characters outside A-Z a-z 0-9 . _ -"
            if why:
                break
    if why:
        raise Failure("SITES_DIR_INVALID", value=value, detail=f"{label} {why}")
    return value


def check_no_symlink(root: Path, parts, label):
    current = root
    for part in parts:
        current = current / part
        if current.is_symlink():
            raise Failure("PATH_IS_LINK", path=str(current), detail=label)
        if not current.exists():
            break


def check_root(value) -> Path:
    root = Path(value).resolve() if value else Path.cwd().resolve()
    if not root.is_dir():
        raise Failure("ROOT_NOT_FOLDER", path=str(root))
    return root


def load_schema_bytes(context: Context) -> bytes:
    if not context.schema.is_file():
        raise Failure("PLUGIN_INCOMPLETE", path=str(context.schema))
    return context.schema.read_bytes()  # the one schema of the plugin (skills/_shared/resources)


def template_files(context: Context, type_cfg: dict, values: dict) -> dict:
    """site-relative path -> rendered bytes, from the one complete template folder of the type."""
    layer = context.templates("setup") / type_cfg["template"]
    if not layer.is_dir():
        raise Failure("PLUGIN_INCOMPLETE", path=str(layer))
    chosen = {}
    for src in sorted(p for p in layer.rglob("*") if p.is_file()):
        rel = src.relative_to(layer)
        is_tpl = src.name.endswith(TPL)
        if is_tpl:
            rel = rel.with_name(src.name[: -len(TPL)])
        chosen[rel.as_posix()] = (src, is_tpl)
    rendered = {}
    for rel, (src, is_tpl) in sorted(chosen.items()):
        if ".." in Path(rel).parts or Path(rel).is_absolute():
            raise Failure(
                "PLUGIN_INCOMPLETE",
                path=str(src),
                detail=f"template path escapes the site folder: {rel}",
            )
        if is_tpl:
            text = render(src.read_text(encoding="utf-8"), values)
            left = unresolved(text)
            if left:
                raise Failure(
                    "VALUE_HAS_PLACEHOLDER",
                    value=", ".join(left),
                    detail=f"unresolved placeholders in {src}",
                )
            rendered[rel] = text.encode("utf-8")
        else:
            rendered[rel] = src.read_bytes()
    return rendered


def conformance(root: Path, target: Path, type_cfg: dict, rel_site: str) -> tuple:
    """Read-only findings of an existing site folder (adopt) and the failures of the blocking ones. Never repairs anything."""
    findings, blocking = [], []

    def add(level, text, failure=None):
        findings.append({"level": level, "text": text})
        if failure:
            blocking.append(failure)

    package = target / "package.json"
    scripts = {}
    if not package.is_file():
        add(
            "blocking",
            f"{rel_site}/package.json is missing",
            Failure("PACKAGE_MISSING", path=str(package)),
        )
    else:
        try:
            data = json.loads(package.read_text(encoding="utf-8"))
            scripts = data.get("scripts", {}) if isinstance(data, dict) else {}
            if not isinstance(scripts, dict):
                scripts = {}
        except (json.JSONDecodeError, UnicodeDecodeError):
            add(
                "blocking",
                f"{rel_site}/package.json is not valid JSON",
                Failure("FILE_NOT_JSON", path=str(package)),
            )
        else:
            if "build" not in scripts:
                add(
                    "blocking",
                    f"{rel_site}/package.json has no 'build' script",
                    Failure("PACKAGE_NO_BUILD", path=str(package)),
                )
            if "check" not in scripts:
                add(
                    "warning",
                    "no 'check' script (SEO/accessibility audit); --build will report failed-check. Remedy: add the audit scripts of the astro-static template",
                )
    for rel in type_cfg.get("ignored", []):
        if not project_files.is_ignored(root, f"{rel_site}/{rel}"):
            add(
                "blocking",
                f"build output path not git-ignored: {rel_site}/{rel}",
                Failure("OUTPUT_NOT_IGNORED", path=f"{rel_site}/{rel}"),
            )
    if not (target / LOCKFILE).is_file():
        add(
            "warning",
            f"no {LOCKFILE}: installs are not reproducible. Remedy: run npm install and keep the lockfile in the project",
        )
    for rel in ("rules/accessibility.md", "rules/seo.md"):
        if not (target / rel).is_file():
            add("warning", f"{rel_site}/{rel} is missing (binding site rule)")
    for rel in ("scripts/seo-check.mjs", "scripts/a11y-check.mjs"):
        if not (target / rel).is_file():
            add("warning", f"audit script {rel_site}/{rel} is missing")
    for config in sorted(target.glob("astro.config.*")):
        try:
            text = config.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if re.search(r"\badapter\s*:", text) or re.search(
            r"\boutput\s*:\s*['\"](server|hybrid)['\"]", text
        ):
            add(
                "warning",
                f"{config.name} suggests a non-static build (adapter or server output); heuristic, not verified",
            )
    return findings, blocking


# ---------------------------------------------------------------- planning


def _validate_inputs(opts, config):
    site = validate.check_site_id(opts.site)
    domain = validate.check_domain(opts.domain) if opts.domain is not None else None
    if opts.operation == "create":
        site_type = validate.check_type(opts.site_type, config)
    else:
        site_type = opts.site_type or "astro-static"
        if site_type not in config["types"]:
            raise Failure(
                "TYPE_UNSUPPORTED", value=site_type, types=", ".join(sorted(config["types"]))
            )
    cfg = config["types"][site_type]
    validate.check_port(opts.port)
    if opts.title is not None and not opts.title.strip():
        raise Failure("TITLE_EMPTY")
    aliases = list(opts.aliases)
    for alias in aliases:
        if not alias.strip() or alias != alias.strip() or "\n" in alias:
            raise Failure("ALIAS_INVALID", value=alias)
    if len({a.lower() for a in aliases}) != len(aliases):
        raise Failure("ALIAS_DUPLICATE")
    if opts.environment is not None and not ENV_RE.match(opts.environment):
        raise Failure("ENVIRONMENT_INVALID", value=opts.environment)
    return site, domain, site_type, cfg, aliases


def _schema_plan(plan, root, schema_file, record, new_bytes):
    """Decide what happens to the project's copy of the manifest schema. Returns the schema dict to validate with.
    A file of the project is a seed: created when absent, never written over; a differing copy stops (R4, R5)."""
    rel = schema_file.relative_to(root).as_posix()
    new_sha = ownership.sha256(new_bytes)
    new_schema = json.loads(new_bytes)
    if not schema_file.exists():
        reason = "manifest schema copy is absent"
        plan.change(rel, "create", reason)
        return new_schema, Write(schema_file, new_bytes, "file", reason)
    cur_sha = ownership.sha256(schema_file.read_bytes())
    recorded = record["project_files"].get(rel)
    if cur_sha == new_sha:
        plan.change(
            rel,
            "keep",
            "equals the current plugin schema"
            + ("" if recorded else " (no ownership record: not claimed as managed)"),
        )
        return new_schema, None
    if not recorded:
        plan.add(
            "conflict",
            Failure(
                "SCHEMA_COPY_FOREIGN",
                path=str(schema_file),
                detail=f"current {cur_sha[:12]}, plugin {new_sha[:12]} (skills/_shared/resources/website.schema.json)",
            ),
        )
    else:
        detail = f"recorded {recorded['sha256'][:12]}, current {cur_sha[:12]}"
        plan.add(
            "conflict",
            Failure("SCHEMA_COPY_OUTDATED", path=str(schema_file), detail=detail)
            if recorded["sha256"] == cur_sha
            else Failure("SCHEMA_COPY_MODIFIED", path=str(schema_file), detail=detail),
        )
    plan.change(rel, "conflict", "schema copy is custom, unknown or modified")
    return new_schema, None


def _existing_differences(existing, expected):
    return [
        f"{k}: stored {existing.get(k)!r}, requested {expected.get(k)!r}"
        for k in sorted(set(existing) | set(expected))
        if existing.get(k) != expected.get(k)
    ]


def _plan_registered(plan, opts, record, existing, expected, target, schema_action):
    """The domain is registered: identical repetition = unchanged, anything else = conflict (never a write)."""
    domain = opts.site  # the site ID (ownership key)
    # Preconditions are re-checked on every repetition: "unchanged" only describes a site that still qualifies.
    if not target.is_dir():
        plan.add("invalid", Failure("REGISTERED_FOLDER_MISSING", path=str(target)))
        return
    if opts.operation == "adopt":
        plan.findings, blocking = conformance(plan.root, target, plan.type_cfg, plan.rel_site)
        if blocking:
            for failure in blocking:
                plan.add("invalid", failure)
            return
    found = consistency.check(plan.root, existing)
    for conflict in found["conflicts"]:
        plan.add("invalid", shared_manifest.contradiction(plan.root, existing, conflict))
    for text in found["unverifiable"]:
        plan.findings.append({"level": "warning", "text": text})
    if found["conflicts"]:
        return
    failures = []
    entry = record["sites"].get(domain)
    want_mode = "created" if opts.operation == "create" else "adopted"
    if entry is None:
        failures.append(Failure("REGISTERED_NO_RECORD", site=domain))
    elif entry["mode"] != want_mode:
        if entry["mode"] == "created":
            failures.append(Failure("REGISTERED_WAS_CREATED", site=domain))
        else:
            failures.append(Failure("REGISTERED_WAS_ADOPTED", site=domain))
    elif entry["type"] != expected["type"]:
        failures.append(Failure("REGISTERED_DIFFERENTLY", site=domain, options="--type"))
    else:
        files = []
        for rel, recorded in sorted(entry["files"].items()):
            path = target / rel
            if not path.is_file() or sha_file(path) != recorded:
                files.append(f"{plan.rel_site}/{rel}")
        if files:
            failures.append(Failure("REGISTERED_FILES_CHANGED", site=domain, what=", ".join(files)))
    diff = _existing_differences(existing, expected)
    different = sorted({line.split(":", 1)[0] for line in diff})
    if different:
        options = ", ".join(OPTION_OF.get(key, key) for key in different)
        failures.append(
            Failure("REGISTERED_DIFFERENTLY", site=domain, options=options, detail="\n".join(diff))
        )
    if schema_action is not None:
        failures.append(
            Failure("REGISTERED_SCHEMA_DIFFERS", site=domain, path=str(schema_action.path))
        )
    if failures:
        for failure in failures:
            plan.add("conflict", failure)
        return
    plan.unchanged = True
    plan.change(".project/specs/website.json", "keep", "entry equals the requested values")
    plan.change(
        plan.rel_site,
        "keep",
        "managed files equal their recorded hashes"
        if entry["files"]
        else "adopted site, untouched",
    )


def _plan(opts, plan):
    templates = opts.context.templates("setup")
    config = validate.load_config(templates)
    defaults = config["defaults"]
    site, domain, site_type, cfg, aliases = _validate_inputs(opts, config)
    root = check_root(opts.root)
    project_layout.require_current_layout(root)
    plan.root, plan.type_cfg = root, cfg
    sites_dir = check_rel_dir(opts.sites_dir or defaults["sites_dir"], "--path")
    check_no_symlink(root, sites_dir.split("/") + [site], "site path")
    check_no_symlink(root, [".project", "specs"], ".project/specs")
    check_no_symlink(root, [*project_layout.BASE.parts, site], "website state folder")
    for leaf in (".gitignore", defaults["tmp_dir"]):
        if (root / leaf).is_symlink():
            raise Failure("PATH_IS_LINK", path=str(root / leaf))
    rel_site = f"{sites_dir}/{site}"
    # Validate existing local ignore syntax before any planned write.
    project_files.IgnoreRules(root).ignored(f"{rel_site}/dist/index.html")
    target = root / rel_site
    plan.site_dir, plan.rel_site = target, rel_site
    manifest_file, schema_file = manifest.files(root)
    plan.manifest_file = manifest_file
    managed_file = root / ownership.MANAGED
    record = ownership.load(managed_file)

    new_bytes = load_schema_bytes(opts.context)
    type_names = list(config["types"])

    if manifest_file.exists():
        data = manifest.load(manifest_file)
        if not isinstance(data, dict):
            raise Failure("FILE_WRONG_CONTENT", path=str(manifest_file))
    else:
        data = json.loads(
            render(
                (templates / "_manifest" / "static" / "website.json.tpl").read_text(
                    encoding="utf-8"
                ),
                {},
            )
        )
    schema_dict, schema_write = _schema_plan(plan, root, schema_file, record, new_bytes)
    errors = manifest.problems(opts.context, data, schema_dict, type_names)
    if errors:
        raise shared_manifest.invalid(manifest_file, errors)

    components = data["components"]
    existing = next((c for c in components if c["name"] == site), None)
    port = opts.port or (existing.get("port") if existing else None)
    if port is None and existing is not None:
        port = manifest.effective_ports(components)[
            components.index(existing)
        ]  # registered without explicit port: compared, never rewritten
    elif port is None:
        port = manifest.next_port(
            components
        )  # 4321 in an empty project, else highest effective port + 1; stops at the range end
    site_url = f"https://{domain}" if domain else None
    values = {
        "name": site,
        "site": site,
        "type": site_type,
        "path": rel_site,
        "title": opts.title or site,
        "aliases": ", ".join(aliases),
        "port": port,
        "site_config": f"  site: '{site_url}',\n" if site_url else "",
        "site_value": json.dumps(site_url),
        "domain_line": f"Domain: {domain}"
        if domain
        else "Domain: not decided yet (manifest has no `domain`; no public URL is configured).",
        "lead_line": f'<p class="page-header__lead">{domain}</p>' if domain else "",
    }
    values.update({f"{k}_json": json.dumps(v) for k, v in list(values.items())})
    values["aliases_json"] = json.dumps(aliases)
    fragment = render(
        (templates / "_manifest" / "component-static.json.tpl").read_text(encoding="utf-8"), values
    )
    left = unresolved(fragment)
    if left:
        raise Failure(
            "VALUE_HAS_PLACEHOLDER",
            value=", ".join(left),
            detail="unresolved placeholders in the manifest fragment",
        )
    expected = json.loads(fragment)
    if domain:
        expected["domain"] = domain
    if opts.environment:
        expected["environment"] = opts.environment
    plan.component = expected

    if existing is not None:
        _plan_registered(plan, opts, record, existing, expected, target, schema_write)
        return

    # ---- not registered
    if opts.operation == "create":
        if target.exists() and (not target.is_dir() or any(target.iterdir())):
            plan.add("conflict", Failure("FOLDER_OCCUPIED", path=str(target)))
            raise _Halt
        plan.templates_rendered = template_files(opts.context, cfg, values)
        planned = consistency.check_texts(
            domain,
            plan.templates_rendered[consistency.CONFIG].decode("utf-8"),
            plan.templates_rendered[consistency.LIB].decode("utf-8"),
        )
        if planned["conflicts"] or planned["unverifiable"]:
            plan.add(
                "invalid",
                Failure(
                    "PLANNED_INCONSISTENT",
                    site=site,
                    detail="\n".join(planned["conflicts"] + planned["unverifiable"]),
                ),
            )
        if plan.problems:
            raise _Halt
    else:
        if not target.is_dir():
            plan.add("invalid", Failure("ADOPT_FOLDER_MISSING", path=str(target)))
            raise _Halt
        plan.findings, blocking = conformance(root, target, cfg, rel_site)
        for failure in blocking:
            plan.add("invalid", failure)
        found = consistency.check(root, expected)
        for conflict in found["conflicts"]:
            plan.add("invalid", shared_manifest.contradiction(root, expected, conflict))
        for text in found["unverifiable"]:
            plan.findings.append({"level": "warning", "text": text})
        plan.tree_before = tree_hash(target)

    # collisions with other sites (conflicts, not input errors)
    own_keys = [site.lower(), *([domain.lower()] if domain else []), *[a.lower() for a in aliases]]
    for other in components:
        for key in [other["name"], other.get("domain", ""), *other.get("aliases", [])]:
            if key and key.lower() in own_keys:
                plan.add("conflict", Failure("NAME_TAKEN", value=key, site=other["name"]))
    if opts.port:
        for other, effective in zip(components, manifest.effective_ports(components)):
            if effective == opts.port:
                plan.add(
                    "conflict",
                    Failure(
                        "PORT_TAKEN",
                        value=opts.port,
                        site=other["name"],
                        detail=""
                        if "port" in other
                        else "effective port derived from its position, the entry has no explicit port",
                    ),
                )
    if plan.problems:
        raise _Halt
    after = copy.deepcopy(data)
    after["components"].append(expected)
    errors = manifest.problems(opts.context, after, schema_dict, type_names)
    if errors:
        plan.add("invalid", shared_manifest.invalid(manifest_file, errors))
        raise _Halt

    # ---- writes (order: site files, scratch, schema, ownership record, manifest last)
    template_version = cfg["template_version"]
    writes = []
    for rel, data_bytes in plan.templates_rendered.items():
        writes.append(Write(target / rel, data_bytes, "file", "from template"))
        plan.change(f"{rel_site}/{rel}", "create", "from template")
    tmp_dir = defaults["tmp_dir"]
    if not (root / tmp_dir).is_dir():
        writes.append(Write(root / tmp_dir, None, "dir", "scratch folder"))
        plan.change(f"{tmp_dir}/", "create", "scratch folder, git-ignored")
    gitignore = root / ".gitignore"
    current = gitignore.read_text(encoding="utf-8") if gitignore.is_file() else ""
    updated = scratch.gitignore_after(current, tmp_dir)
    if updated is not None:
        writes.append(Write(gitignore, updated.encode("utf-8"), "file", f"{tmp_dir}/ ignore entry"))
        plan.change(".gitignore", "modify" if gitignore.exists() else "create", f"adds {tmp_dir}/")
    if schema_write:
        writes.append(schema_write)
    optimize_rel = project_layout.optimize_relative(site)
    if (
        not (root / optimize_rel).exists() and not (root / optimize_rel).is_symlink()
    ):  # never overwritten, never recorded as managed
        writes.append(
            Write(
                root / optimize_rel,
                project_layout.render_optimize(project_layout.new_optimize(site)).encode("utf-8"),
                "file",
                "empty optimize file",
            )
        )
        plan.change(optimize_rel, "create", "empty optimize file")
    new_record = copy.deepcopy(record)
    if schema_write:
        new_record["project_files"][schema_file.relative_to(root).as_posix()] = {
            "sha256": ownership.sha256(new_bytes),
            "template_version": template_version,
        }
    new_record["sites"][site] = {
        "mode": "created" if opts.operation == "create" else "adopted",
        "type": site_type,
        "template_version": template_version,
        "files": {rel: ownership.sha256(b) for rel, b in sorted(plan.templates_rendered.items())},
    }
    writes.append(Write(managed_file, ownership.dumps(new_record), "file", "ownership record"))
    plan.change(
        ownership.MANAGED,
        "modify" if managed_file.exists() else "create",
        "hashes of the files written by this run",
    )
    manifest_bytes = (json.dumps(after, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    writes.append(Write(manifest_file, manifest_bytes, "file", f"registers {site}"))
    plan.change(
        ".project/specs/website.json",
        "modify" if manifest_file.exists() else "create",
        f"registers {site}",
    )
    if opts.operation == "adopt":
        plan.change(rel_site, "keep", "adopt writes no file below the site folder")
    plan.writes = writes


def _plan_set_domain(opts, plan):
    """Later domain assignment: only the manifest `domain` and the two generated files that carry the address change.
    Site ID, folder, port and ownership keys stay. Anything that is not an unmodified generated file is a conflict (no write)."""
    config = validate.load_config(opts.context.templates("setup"))
    site = validate.check_site_id(opts.site)
    if not opts.domain:
        raise Ask("ASK_DOMAIN")  # caught here
    domain = validate.check_domain(opts.domain)
    root = check_root(opts.root)
    project_layout.require_current_layout(root)
    plan.root = root
    manifest_file, schema_file = manifest.files(root)
    plan.manifest_file = manifest_file
    if not manifest_file.is_file():
        raise Failure("NOT_REGISTERED", site=site, path=str(manifest_file))
    data = manifest.load(manifest_file)
    errors = manifest.problems(opts.context, data, schema_file, list(config["types"]))
    if errors:
        raise shared_manifest.invalid(manifest_file, errors)
    components = data["components"]
    component = next((c for c in components if c["name"] == site), None)
    if component is None:
        raise Failure("NOT_REGISTERED", site=site, path=str(manifest_file))
    check_no_symlink(root, component["path"].split("/"), "site path")
    plan.rel_site, plan.site_dir = component["path"], root / component["path"]
    plan.type_cfg = config["types"][component["type"]]
    if component.get("domain") == domain:
        found = consistency.check(root, component)
        if found["conflicts"]:
            plan.add("invalid", shared_manifest.contradictions(root, component, found["conflicts"]))
            return
        plan.unchanged = True
        plan.change(".project/specs/website.json", "keep", f"domain is already {domain}")
        return
    if "domain" in component:
        plan.add("conflict", Failure("DOMAIN_ALREADY_SET", site=site, value=component["domain"]))
        return
    other = next(
        (
            c["name"]
            for c in components
            if c.get("domain") == domain or domain in c.get("aliases", [])
        ),
        None,
    )
    if other:
        plan.add("conflict", Failure("DOMAIN_TAKEN", value=domain, site=other))
        return
    before = consistency.check(root, component)
    if before["conflicts"] or before["unverifiable"]:
        if before["conflicts"]:
            plan.add(
                "invalid", shared_manifest.contradictions(root, component, before["conflicts"])
            )
        else:
            plan.add(
                "invalid",
                Failure("ADDRESS_UNCHECKABLE", site=site, detail="\n".join(before["unverifiable"])),
            )
        return
    record = ownership.load(root / ownership.MANAGED)
    entry = record["sites"].get(site)
    managed = (entry or {}).get("files", {})
    if not entry or entry["mode"] != "created":
        plan.add("conflict", Failure("ADDRESS_NOT_MANAGED", site=site, path=component["path"]))
        return
    index = components.index(component)
    new_record, texts = copy.deepcopy(record), {}
    writes = []
    for rel in (consistency.CONFIG, consistency.LIB):
        path = plan.site_dir / rel
        current = path.read_bytes() if path.is_file() and not path.is_symlink() else None
        new = (
            _with_address(rel, current.decode("utf-8"), f"https://{domain}")
            if current is not None
            else None
        )
        if new is None:
            plan.add("conflict", Failure("ADDRESS_FILE_CHANGED", path=f"{component['path']}/{rel}"))
            continue
        texts[rel] = new
        writes.append(Write(path, new.encode("utf-8"), "file", "address of the site"))
        # a file the person had not touched stays recorded as setup's own; a changed one keeps counting as changed
        if managed.get(rel) == ownership.sha256(current):
            new_record["sites"][site]["files"][rel] = ownership.sha256(new.encode("utf-8"))
        plan.change(f"{component['path']}/{rel}", "modify", "only the site address is filled in")
    if plan.problems:
        return
    expected = {}
    for key, value in component.items():
        expected[key] = value
        if key == "name":
            expected["domain"] = domain
    after = copy.deepcopy(data)
    after["components"][index] = expected
    errors = manifest.problems(opts.context, after, schema_file, list(config["types"]))
    if errors:
        plan.add("invalid", shared_manifest.invalid(manifest_file, errors))
        return
    planned = consistency.check_texts(domain, texts[consistency.CONFIG], texts[consistency.LIB])
    if planned["conflicts"] or planned["unverifiable"]:
        plan.add(
            "invalid",
            Failure(
                "PLANNED_INCONSISTENT",
                site=site,
                detail="\n".join(planned["conflicts"] + planned["unverifiable"]),
            ),
        )
        return
    writes.append(
        Write(root / ownership.MANAGED, ownership.dumps(new_record), "file", "ownership record")
    )
    plan.change(ownership.MANAGED, "modify", "hashes of the changed files that were untouched")
    writes.append(
        Write(
            manifest_file,
            (json.dumps(after, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
            "file",
            f"domain of {site}",
        )
    )
    plan.change(".project/specs/website.json", "modify", f"adds domain {domain} to {site}")
    plan.component, plan.writes = expected, writes


LIB_ADDRESS_RE = re.compile(
    r"(?m)^(export[ \t]+(?:const|let|var)[ \t]+SITE\b[^=\r\n]*=[ \t]*)null\b"
)
CONFIG_OBJECT_RE = re.compile(r"(?m)^export[ \t]+default[ \t]+(?:defineConfig[ \t]*\([ \t]*)?\{")


def _with_address(rel: str, text: str, url: str):
    """`text` with only the web address filled in, every other byte as it was; None where that place is not unambiguous."""
    if rel == consistency.LIB:
        new, found = LIB_ADDRESS_RE.subn(lambda m: m.group(1) + json.dumps(url), text)
        reader = consistency.lib_site
    else:
        line_end = "\r\n" if "\r\n" in text else "\n"

        def insert(match):
            rest = text[match.end() :]
            tail = "" if rest.startswith(("\n", "\r")) else line_end
            return f"{match.group(0)}{line_end}  site: '{url}',{tail}"

        new, found = CONFIG_OBJECT_RE.subn(insert, text)
        reader = consistency.astro_site
    return new if found == 1 and reader(new) == ("site", url) else None


def make_plan(opts) -> Plan:
    plan = Plan(opts.operation, opts.site, language=opts.language, context=opts.context)
    try:
        if opts.operation == "set-domain":
            _plan_set_domain(opts, plan)
            return plan
        _plan(opts, plan)
    except _Halt:
        pass
    except Ask as question:
        plan.add("ask", question)
    except Failure as failure:
        plan.add("invalid", failure)
    return plan


# ---------------------------------------------------------------- writing


def _technical(error) -> str:
    """The technical text of an error, kept beside the message for a diagnosis."""
    if isinstance(error, Failure):
        return error.facts.get("detail") or " ".join([error.code, str(error.facts.get("path", ""))])
    return str(error)


def verify_written(plan: Plan) -> list:
    """Checks after the renames, before any build. Returns problems."""
    problems = []
    for w in plan.writes:
        if w.kind == "dir":
            if not w.path.is_dir():
                problems.append(f"missing folder: {w.path}")
        elif not w.path.is_file():
            problems.append(f"missing file: {w.path}")
        elif w.path.read_bytes() != w.data:
            problems.append(f"content differs from the plan: {w.path}")
    for rel in plan.templates_rendered:
        path = plan.site_dir / rel
        if plan.site_dir not in path.resolve().parents:
            problems.append(f"file outside {plan.site_dir}: {path}")
        elif path.suffix not in {".png", ".webp", ".ico", ".jpg"}:
            try:
                left = unresolved(path.read_text(encoding="utf-8"))
            except (UnicodeDecodeError, OSError):
                continue
            if left:
                problems.append(f"unresolved placeholders {left} in {path}")
    if plan.manifest_file is None:  # complete: no registration and no site file is part of it
        return problems
    try:
        data = manifest.load(plan.manifest_file)
        stored = next((c for c in data["components"] if c["name"] == plan.site), None)
        if stored != plan.component:
            problems.append(f"'{plan.site}' is not registered as planned in {plan.manifest_file}")
    except (Failure, KeyError, TypeError) as error:
        problems.append(f"manifest unreadable after writing: {_technical(error)}")
    for rel in plan.type_cfg.get("ignored", []):
        if not project_files.is_ignored(plan.root, f"{plan.rel_site}/{rel}"):
            problems.append(f"not git-ignored: {plan.rel_site}/{rel}")
    if plan.tree_before is not None and tree_hash(plan.site_dir) != plan.tree_before:
        problems.append(f"{plan.rel_site} changed during adopt (it must stay byte-identical)")
    return problems


def _default_mode() -> int:
    mask = os.umask(0)
    os.umask(mask)
    return 0o666 & ~mask


def _stage(path: Path, data: bytes, mode: int, staged: list) -> Path:
    """Write data to a fresh, exclusively created temporary file next to `path` and return its real path.
    mkstemp creates with O_EXCL under an unpredictable name: an existing file or symlink is never opened.
    The path is recorded in `staged` right after creation, so every failure path can remove exactly this file."""
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".zw-tmp")
    tmp = Path(name)
    staged.append(tmp)
    try:
        _write(fd, data)
        os.fchmod(fd, mode)
    finally:
        os.close(fd)
    return tmp


def _ensure_dirs(path: Path, created: list):
    missing = []
    current = path
    while not current.exists():
        missing.append(current)
        current = current.parent
    for folder in reversed(missing):
        folder.mkdir()
        created.append(folder)


def apply(plan: Plan) -> dict:
    """Write the plan. Returns {"ok": True} or {"ok": False, "state": failed-rolled-back|failed-partial, "error", "remaining"}."""
    snapshots, created_dirs, staged, done, tmps = {}, [], [], [], {}
    for w in plan.writes:
        if w.kind == "file":
            snapshots[w.path] = (
                (w.path.read_bytes(), stat.S_IMODE(w.path.stat().st_mode))
                if w.path.exists()
                else None
            )
    try:
        for w in plan.writes:
            if w.kind == "dir":
                _ensure_dirs(w.path, created_dirs)
        for w in plan.writes:
            if w.kind != "file":
                continue
            _ensure_dirs(w.path.parent, created_dirs)
            mode = snapshots[w.path][1] if snapshots[w.path] else _default_mode()
            tmps[w.path] = _stage(w.path, w.data, mode, staged)
        for w in plan.writes:
            if w.kind != "file":
                continue
            _replace(tmps[w.path], w.path)
            done.append(w.path)
        problems = verify_written(plan)
        if problems:
            raise Failure(
                "WRITE_FAILED",
                site=plan.site,
                detail="verification failed:\n  " + "\n  ".join(problems),
            )
        return {"ok": True}
    except Exception as error:  # every failure before the build is rolled back
        return _rollback(snapshots, created_dirs, staged, done, error)


def _rollback(snapshots, created_dirs, staged, done, error) -> dict:
    failures = []
    for path in reversed(done):
        try:
            previous = snapshots.get(path)
            if previous is None:
                _unlink(path)
            else:
                _restore(_stage(path, previous[0], previous[1], staged), path)
        except Exception as problem:
            failures.append(f"{path}: {problem}")
    for tmp in staged:
        try:
            tmp.unlink(missing_ok=True)
        except Exception as problem:
            failures.append(f"{tmp}: {problem}")
    for folder in reversed(created_dirs):
        try:
            folder.rmdir()
        except FileNotFoundError:
            pass
        except Exception as problem:
            failures.append(f"{folder}: {problem}")
    remaining = []
    for path, previous in snapshots.items():
        now = path.read_bytes() if path.is_file() else None
        if now != (previous[0] if previous else None):
            remaining.append(
                f"{path} ({'created by this run, still present' if previous is None else 'content not restored'})"
            )
    remaining += [f"{t} (temporary file)" for t in staged if t.exists()]
    remaining += [
        f"{d}/ (folder created by this run, still present)" for d in created_dirs if d.exists()
    ]
    state = "failed-partial" if remaining else "failed-rolled-back"
    return {
        "ok": False,
        "state": state,
        "error": _technical(error),
        "remaining": remaining,
        "rollback_errors": failures,
        "unrestored": [
            str(path)
            for path, previous in snapshots.items()
            if (path.read_bytes() if path.is_file() else None)
            != (previous[0] if previous else None)
        ]
        + [str(t) for t in staged if t.exists()]
        + [str(d) for d in created_dirs if d.exists()],
    }


# ---------------------------------------------------------------- install / build / check


def default_runner(argv, cwd):
    """(ran, exit_code, output). A command that cannot be started did not run."""
    try:
        result = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, errors="replace")
    except FileNotFoundError:
        return False, None, f"command not found: {argv[0]}"
    return True, result.returncode, (result.stdout or "") + (result.stderr or "")


default_runner.find = (
    shutil.which
)  # a runner that starts real programs can say whether they are there
NODE_LEAST = "22.23.4"  # `engines` of the site template's package.json


def require_tools(runner=None, platform=None):
    """Before a run that installs: Node and npm must be there, else nothing is written. A runner without `find` (a
    stand-in) needs no real tools. The way to install them depends on the system this runs on."""
    find = getattr(runner or default_runner, "find", None)
    if find is None:
        return
    missing = [tool for tool in ("node", "npm") if not find(tool)]
    if not missing:
        return
    facts = {"tool": ", ".join(missing), "least": NODE_LEAST}
    platform = platform or sys.platform
    if platform == "darwin":
        raise Failure("SETUP_TOOLS_MAC", **facts)
    if platform == "win32":
        raise Failure("SETUP_TOOLS_WINDOWS", **facts)
    raise Failure("SETUP_TOOLS_OTHER", **facts)


def run_steps(site_dir: Path, cfg: dict, runner=None) -> dict:
    """Run install, build, check in order. A step that ran keeps its real exit code; later steps after a failure: ran false."""
    runner = runner or default_runner
    lock = site_dir / LOCKFILE
    lock_before = sha_file(lock)
    steps = {
        name: {
            "command": cfg.get(name, "npm run check" if name == "check" else None),
            "ran": False,
            "exit": None,
        }
        for name in STEPS
    }
    failed, tail, notes = None, [], []
    for name in STEPS:
        if failed:
            continue
        ran, code, output = runner(shlex.split(steps[name]["command"]), site_dir)
        steps[name]["ran"], steps[name]["exit"] = ran, code
        if not ran or code != 0:
            failed, tail = name, redact.tail(output.strip()).splitlines()[-TAIL_LINES:]
        elif name == "build" and not (site_dir / cfg["output"]).is_dir():
            failed, tail = (
                "build",
                [f"build exited 0 but the output folder {cfg['output']}/ does not exist"],
            )
    lock_after = sha_file(lock)
    lockfile = (
        "created"
        if lock_before is None and lock_after
        else "changed"
        if lock_before != lock_after
        else "unchanged"
        if lock_after
        else "absent"
    )
    local = [f"{d}/" for d in OUTPUT_DIRS if (site_dir / d).is_dir()]
    if lockfile in ("created", "changed"):
        notes.append(
            f"{LOCKFILE} was {lockfile} by npm: versioned file, review it; no commit required for local work"
        )
    return {
        "steps": steps,
        "failed": failed,
        "tail": tail,
        "lockfile": lockfile,
        "local_output": local,
        "notes": notes,
    }


def _not_run():
    return {n: {"ran": False, "exit": None} for n in STEPS}


# ---------------------------------------------------------------- results

EXIT = {
    "updated": 0,
    "created": 0,
    "adopted": 0,
    "verified": 0,
    "completed": 0,
    "unchanged": 0,
    "planned": 0,
    "needs-input": 2,
}


def _result(operation, domain, state, plan=None, **extra):
    result = {
        "state": state,
        "operation": operation,
        "site": domain,
        "changes": plan.changes if plan else [],
        "findings": plan.findings if plan else [],
        "notes": list(plan.notes) if plan else [],
        "verification": _not_run(),
        "exit": EXIT.get(state, 1),
    }
    result.update(extra)
    return result


def _report(result, plan_or_opts, failures):
    """Add the codes, the causes (data) and the finished message of the first failure to a refusal result."""
    language, plugin = plan_or_opts.language, plan_or_opts.context.plugin
    texts = plan_or_opts.context.texts
    if result["state"] == "conflict":  # setup stops on purpose to keep what is there
        failures[0].facts["stopped"] = True
    result["codes"] = [f.code for f in failures]
    result["problems"] = [website_messages.cause(texts, f, language, plugin) for f in failures]
    result["message"] = website_messages.message(texts, failures[0], language, plugin, "setup")
    details = [
        f.facts.get("detail") or f.facts["more"]
        for f in failures
        if f.facts.get("detail") or f.facts.get("more")
    ]
    if details:
        result["details"] = details
    return result


def _problem_result(plan, state):
    result = _result(plan.operation, plan.site, state, plan)
    level = {"needs-input": "ask", "invalid": "invalid", "conflict": "conflict"}[state]
    ordered = sorted(
        plan.problems, key=lambda p: p[0] != level
    )  # the problems that decide the state come first
    if state == "needs-input":
        question = ordered[0][1]
        result["ask"] = website_messages.question(
            plan.context.texts, question.code, plan.language, question.facts
        )
        result["codes"], result["problems"] = [question.code], [result["ask"]]
        return result
    return _report(result, plan, [problem for _, problem in ordered])


def _write_failure(plan, outcome):
    result = _result(
        plan.operation,
        plan.site,
        outcome["state"],
        plan,
        error=outcome["error"],
        remaining=outcome["remaining"],
        rollback_errors=outcome["rollback_errors"],
    )
    key, paths = (
        ("not_restored", ", ".join(outcome["unrestored"]))
        if outcome["state"] == "failed-partial"
        else ("restored", "")
    )
    failure = Failure(
        "WRITE_FAILED",
        site=plan.site,
        changed=website_messages.changed(plan.context.texts, key, plan.language, paths=paths),
        detail=outcome["error"],
    )
    return _report(result, plan, [failure])


def plan_only(opts, runner=None) -> dict:
    plan = make_plan(opts)
    if plan.state in ("ok", "unchanged") and opts.build:  # the same verdict as the real run (R8)
        try:
            require_tools(runner)
        except Failure as failure:
            plan.add("invalid", failure)
            return _problem_result(plan, "invalid")
    if plan.state == "ok":
        return _result(opts.operation, opts.site, "planned", plan)
    if plan.state == "unchanged":
        return _result(opts.operation, opts.site, "unchanged", plan)
    return _problem_result(plan, plan.state)


def _attach_build(result, outcome, success_state, plan, site_dir):
    verification = {
        name: {"command": s["command"], "ran": s["ran"], "exit": s["exit"]}
        for name, s in outcome["steps"].items()
    }
    result["verification"] = verification
    result["lockfile"], result["local_output"] = outcome["lockfile"], outcome["local_output"]
    result["notes"] += outcome["notes"]
    if outcome["failed"]:
        result["state"] = "failed-check" if outcome["failed"] == "check" else "failed-build"
        result["failed_step"], result["output_tail"], result["exit"] = (
            outcome["failed"],
            outcome["tail"],
            1,
        )
        result["notes"].append(
            "generated files and registration stay; restart with `setup verify "
            + result["site"]
            + "`"
        )
        step = outcome["failed"]
        written = success_state in ("created", "adopted")
        kept = (
            "registration_kept"
            if written
            else "lockfile_written"
            if outcome["lockfile"] in ("created", "changed")
            else "site_files_kept"
        )
        facts = {
            "site": result["site"],
            "path": str(site_dir),
            "changed": website_messages.changed(plan.context.texts, kept, plan.language),
        }
        if not outcome["steps"][step]["ran"]:
            failure = Failure(
                "TOOL_NOT_STARTED", command=outcome["steps"][step]["command"], **facts
            )
        elif step == "install":
            failure = Failure("INSTALL_FAILED", **facts)
        elif step == "build":
            failure = Failure("BUILD_FAILED", **facts)
        else:
            failure = Failure("CHECK_FAILED", **facts)
        _report(result, plan, [failure])
    else:
        result["state"], result["exit"] = success_state, 0


def execute(opts, runner=None) -> dict:
    """create | adopt. Same planner as `plan`; then write, verify, optionally build."""
    plan = make_plan(opts)
    if plan.state in ("needs-input", "invalid", "conflict"):
        return _problem_result(plan, plan.state)
    if opts.build:
        try:
            require_tools(runner)
        except Failure as failure:
            plan.add("invalid", failure)
            return _problem_result(plan, "invalid")
    if plan.unchanged:
        result = _result(opts.operation, opts.site, "unchanged", plan)
        if opts.build:
            _attach_build(
                result,
                run_steps(plan.site_dir, plan.type_cfg, runner),
                "unchanged",
                plan,
                plan.site_dir,
            )
        return result
    outcome = apply(plan)
    if not outcome["ok"]:
        return _write_failure(plan, outcome)
    final = "created" if opts.operation == "create" else "adopted"
    result = _result(opts.operation, opts.site, final, plan)
    if opts.build:
        _attach_build(
            result, run_steps(plan.site_dir, plan.type_cfg, runner), final, plan, plan.site_dir
        )
    return result


def set_domain(opts, plan_only_mode=False) -> dict:
    """setup set-domain <site> <domain>: later domain assignment; ID, folder, port and other assignments stay."""
    plan = make_plan(opts)
    if plan.state in ("needs-input", "invalid", "conflict"):
        return _problem_result(plan, plan.state)
    if plan.unchanged:
        return _result("set-domain", opts.site, "unchanged", plan)
    if plan_only_mode:
        return _result("set-domain", opts.site, "planned", plan)
    outcome = apply(plan)
    if not outcome["ok"]:
        return _write_failure(plan, outcome)
    return _result("set-domain", opts.site, "updated", plan)


def complete(opts) -> dict:
    """Bring an already set-up project up to date: create what is missing of the plugin's own files (the schema copy and each
    website's empty optimize file). Never overwrites, never touches a site file, installs nothing (R40)."""
    plan = Plan("complete", "", language=opts.language, context=opts.context)
    try:
        root = check_root(opts.root)
        project_layout.require_current_layout(root)
        plan.root = root
        manifest_file, schema_file = manifest.files(root)
        if not manifest_file.is_file():
            plan.notes.append("no website is set up in this project: nothing to complete")
            return _result("complete", "", "unchanged", plan)
        check_no_symlink(root, [".project", "specs"], ".project/specs")
        config = validate.load_config(opts.context.templates("setup"))
        data = manifest.load(manifest_file)
        record = ownership.load(root / ownership.MANAGED)
        writes, schema = [], schema_file
        if not schema_file.exists() and not schema_file.is_symlink():
            new_bytes = load_schema_bytes(opts.context)
            schema, write = _schema_plan(plan, root, schema_file, record, new_bytes)
            record = copy.deepcopy(record)
            record["project_files"][schema_file.relative_to(root).as_posix()] = {
                "sha256": ownership.sha256(new_bytes),
                "template_version": config["types"]["astro-static"]["template_version"],
            }
            writes += [
                write,
                Write(
                    root / ownership.MANAGED, ownership.dumps(record), "file", "ownership record"
                ),
            ]
            plan.change(ownership.MANAGED, "modify", "records the restored schema copy")
        errors = manifest.problems(opts.context, data, schema, list(config["types"]))
        if errors:
            raise shared_manifest.invalid(manifest_file, errors)
        plan.site = ", ".join(component["name"] for component in data["components"])
        for component in data["components"]:
            site = component["name"]
            check_no_symlink(root, [*project_layout.BASE.parts, site], "website state folder")
            rel = project_layout.optimize_relative(site)
            if not (root / rel).exists() and not (root / rel).is_symlink():
                writes.append(
                    Write(
                        root / rel,
                        project_layout.render_optimize(project_layout.new_optimize(site)).encode(
                            "utf-8"
                        ),
                        "file",
                        "empty optimize file",
                    )
                )
                plan.change(rel, "create", "empty optimize file")
    except Failure as failure:
        plan.add("invalid", failure)
        return _problem_result(plan, "invalid")
    if not writes:
        return _result("complete", "", "unchanged", plan)
    plan.writes = writes
    outcome = apply(plan)
    if not outcome["ok"]:
        return _write_failure(plan, outcome)
    return _result("complete", "", "completed", plan)


def verify(opts, runner=None) -> dict:
    """Re-run install/build/check on the current content of a registered static site. Writes no site file."""
    plan = Plan("verify", opts.site, language=opts.language, context=opts.context)
    try:
        config = validate.load_config(opts.context.templates("setup"))
        domain = validate.check_site_id(opts.site)  # the site ID (the manifest name)
        root = check_root(opts.root)
        project_layout.require_current_layout(root)
        manifest_file, schema_file = manifest.files(root)
        if not manifest_file.is_file():
            raise Failure("NOT_REGISTERED", site=domain, path=str(manifest_file))
        data = manifest.load(manifest_file)
        errors = manifest.problems(opts.context, data, schema_file, list(config["types"]))
        if errors:
            raise shared_manifest.invalid(manifest_file, errors)
        component = next((c for c in data["components"] if c["name"] == domain), None)
        if component is None:
            raise Failure("NOT_REGISTERED", site=domain, path=str(manifest_file))
        plan.notes.extend(
            shared_manifest.require_consistent(root, component)
        )  # contradictions stop before install/build
        cfg = config["types"][component["type"]]
        site_dir = root / component["path"]
        check_no_symlink(root, component["path"].split("/"), "site path")
        if not site_dir.is_dir():
            raise Failure("SITE_FOLDER_MISSING", path=str(site_dir))
        if not (site_dir / "package.json").is_file():
            raise Failure("PACKAGE_MISSING", path=str(site_dir / "package.json"))
        record = ownership.load(root / ownership.MANAGED)
        entry = record["sites"].get(domain)
        if entry is None:
            plan.notes.append("no ownership record for this site: nothing is reported as managed")
        for rel, recorded in sorted((entry or {"files": {}})["files"].items()):
            path = site_dir / rel
            if not path.is_file():
                plan.change(
                    f"{component['path']}/{rel}", "keep", "missing (kept as it is, not regenerated)"
                )
            elif sha_file(path) != recorded:
                plan.change(f"{component['path']}/{rel}", "keep", "modified (kept)")
        require_tools(runner)
    except Ask as question:
        plan.add("ask", question)
        return _problem_result(plan, "needs-input")
    except Failure as failure:
        plan.add("invalid", failure)
        return _problem_result(plan, "invalid")
    result = _result("verify", domain, "verified", plan)
    _attach_build(result, run_steps(site_dir, cfg, runner), "verified", plan, site_dir)
    return result


# ---------------------------------------------------------------- text output


def render_text(result: dict) -> str:
    lines = [f"setup {result['operation']} {result['site']}: {result['state']}"]
    for problem in result.get("problems", []):
        lines.append(f"  {problem}")
    if result.get("error"):
        lines.append(f"  error: {result['error']}")
    for key, title in (
        ("remaining", "remaining after the failed rollback"),
        ("rollback_errors", "rollback errors"),
    ):
        if result.get(key):
            lines.append(f"  {title}:")
            lines += [f"    {item}" for item in result[key]]
    for change in result["changes"]:
        lines.append(
            f"  {change['action']:<8} {change['path']}"
            + (f"  ({change['reason']})" if change["reason"] else "")
        )
    for finding in result["findings"]:
        lines.append(f"  {finding['level']}: {finding['text']}")
    for step, info in result["verification"].items():
        lines.append(f"  {step}: " + (f"ran, exit {info['exit']}" if info["ran"] else "not run"))
    if result.get("failed_step"):
        lines.append(f"  {result['failed_step']} failed; last output lines:")
        lines += [f"    {line}" for line in result.get("output_tail", [])]
    if result.get("local_output"):
        lines.append("  local build output (git-ignored): " + ", ".join(result["local_output"]))
    if result.get("lockfile") in ("created", "changed"):
        lines.append(
            f"  {LOCKFILE}: {result['lockfile']} (versioned file created by npm, review; no commit required for local work)"
        )
    for note in result["notes"]:
        lines.append(f"  note: {note}")
    return "\n".join(lines)
