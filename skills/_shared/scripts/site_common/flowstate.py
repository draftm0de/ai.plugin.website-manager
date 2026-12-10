"""Versioned project state of the guided website flow (`.project/sites/<site-id>/`). Standard library only.

Layout (all inside the selected website project, never in the installed plugin, never inside `sites/`):

    .project/sites/<site-id>/flow.json            state record (schema_version 1), written only by this module
    .project/sites/<site-id>/brief.json           the current brief (schema_version 1)
    .project/sites/<site-id>/brief-history/rNNN.json   every saved brief revision (kept)
    .project/sites/<site-id>/knowledge.json       facts the person confirmed for good, the chosen design direction, whether
                                                  the directions may leave the colours of the brief and the page plan
    .drafts/<site-id>/designs/directions/         three draft directions A.html, B.html, C.html (replaceable)
    .drafts/<site-id>/designs/rNNN/               one immutable design revision: A.html, ..., index.html (comparison),
                                                  manifest.json, feedback.jsonl (append only); A.<kind>.html is the
                                                  template of variant A for another kind of page (R68)

Drafts may be deleted at any time: a revision folder that is gone as a whole is not damage.

Principles (.plugins/plugin-manager/docs/development/guided-flow.md):
* A file never proves a finished step. Every derived state is computed from the record AND the hashes of the real artifacts.
* Nothing is deleted or overwritten automatically. A changed brief or a newer design revision marks dependent results *stale*;
  variants, approvals and implementation records stay.
* Unknown or damaged formats are reported (`unreadable`) and block writes; they are never repaired or migrated.
* An approval is bound to one revision, one variant, one variant hash and one confirmed brief hash.
"""

import difflib
import hashlib
import json
import os
import re
import stat
import tempfile
from contextlib import contextmanager
from html.parser import HTMLParser
from pathlib import Path

import website_messages
from messages_base import Failure

from . import consistency, sites
from . import manifest as manifest_lib
from .project_layout import BASE, DRAFTS, designs_dir, require_current_layout

SCHEMA_VERSION = 1
FLOW = "flow.json"
BRIEF = "brief.json"
KNOWLEDGE = "knowledge.json"
DIRECTIONS = ("A", "B", "C")
COLOUR_MODES = (
    "brief",
    "free",
)  # keep the colours of the brief, or let the directions choose their own
STRUCTURES = ("onepage", "hybrid", "multipage")
PAGE_PATH_RE = re.compile(r"^/([a-z0-9]+(-[a-z0-9]+)*/)*$")
KIND_RE = re.compile(r"^[a-z]{2,20}$")
START_KIND = "start"
MAX_PAGES = 30
SITE_ID_RE = re.compile(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$")
VARIANT_RE = re.compile(r"^[A-Z]$")
MAX_BYTES = 512 * 1024
FIELD_STATUS = ("confirmed", "proposed", "open")
REQUIRED_FIELDS = (
    "purpose",
    "audience",
    "offer",
    "message",
    "visitor_action",
    "tone",
    "site_language",
    "design_direction",
    "palette",
)
OPTIONAL_FIELDS = ("materials", "notes")
BRIEF_KEYS = {"schema_version", "revision", "fields", "palette_proposals"}
LANG_RE = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


# ------------------------------------------------------------------ file helpers


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def project_dir(root: Path, site: str) -> Path:
    if not SITE_ID_RE.match(site or ""):
        raise Failure("SITE_ID_INVALID", value=site, detail=f"'{site}' is not a valid site ID")
    return Path(root) / BASE / site


def _no_links(root: Path, path: Path):
    """Refuse any symlink between the project root and path (itself included)."""
    current = Path(root)
    for part in path.relative_to(root).parts:
        current = current / part
        try:
            mode = os.lstat(current).st_mode
        except FileNotFoundError:
            return
        if stat.S_ISLNK(mode):
            raise Failure(
                "FLOW_LINK",
                path=str(current),
                detail=f"{current} is a symlink; the flow state is neither read nor written through links",
            )


def read_bytes(root: Path, path: Path):
    """Bytes of a regular file inside the project, or None when absent. A coded failure for links, non-files and oversized files."""
    _no_links(root, path)
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        raise Failure("FILE_NOT_REGULAR", path=str(path), detail=f"{path} is not a regular file")
    if info.st_size > 8 * MAX_BYTES:
        raise Failure(
            "FLOW_FILE_TOO_LARGE",
            path=str(path),
            detail=f"{path} is larger than {8 * MAX_BYTES} bytes and is not read",
        )
    return path.read_bytes()


def revision_dir(root: Path, site: str, number: int) -> Path:
    project_dir(root, site)  # refuses an invalid site ID
    return designs_dir(root, site) / f"r{number:03d}"


def _removed(root: Path, site: str, number: int) -> bool:
    """The person deleted the drafts of this revision as a whole."""
    return not os.path.lexists(revision_dir(root, site, number))


def _ignore_drafts(root: Path):
    """`.drafts/` ignores itself, so that no file of the person is changed to keep drafts out of Git."""
    path = Path(root) / DRAFTS / ".gitignore"
    if read_bytes(root, path) is None:
        write_atomic(root, path, b"*\n")


def write_atomic(root: Path, path: Path, data: bytes):
    _no_links(root, path.parent)
    path.parent.mkdir(parents=True, exist_ok=True)
    _no_links(root, path.parent)
    if path.exists() and (path.is_symlink() or not path.is_file()):
        raise Failure(
            "FILE_NOT_REGULAR", path=str(path), detail=f"{path} is not a regular file; not replaced"
        )
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def remove_new_file(root: Path, path: Path):
    """Take back a file the running operation created itself (R69 rollback)."""
    _no_links(root, path)
    Path(path).unlink(missing_ok=True)


@contextmanager
def _tracked():
    """For an operation that writes several files: what was already written goes with a failure (`written`)."""
    done = []
    try:
        yield done
    except (Failure, OSError) as error:
        if done:
            error.written = [str(path) for path in done]
        raise


def _reason(failure) -> str:
    """The technical line of a failure, used where a state report lists problems."""
    if failure.facts.get("detail"):
        return failure.facts["detail"]
    facts = ", ".join(f"{name}={value}" for name, value in failure.facts.items())
    return f"{failure.code} ({facts})" if facts else failure.code


def dumps(data) -> bytes:
    return (json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def _load_json(raw: bytes, label: str):
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise Failure(
            "FILE_NOT_JSON",
            path=label,
            detail=f"{label} is not valid JSON ({error}); not repaired, not overwritten",
        ) from error


def _point(text, point, **facts):
    """A problem of a brief or a variant: its technical line and the point a message names."""
    return website_messages.Point(text, point, **facts)


# ------------------------------------------------------------------ brief


def validate_brief(brief, stored=False) -> list:
    """Problems of a brief document (strict; unknown keys are rejected, never dropped)."""
    errors = []
    if not isinstance(brief, dict):
        return [_point("the brief must be a JSON object", "FORM")]
    if not _int(brief.get("schema_version")) or brief["schema_version"] != SCHEMA_VERSION:
        errors.append(_point(f"schema_version must be the integer {SCHEMA_VERSION}", "FORM"))
    if "revision" in brief and not _int(brief["revision"], 1 if stored else 0):
        errors.append(
            _point("revision must be an integer" + (" of at least 1" if stored else ""), "FORM")
        )
    elif stored and "revision" not in brief:
        errors.append(_point("revision is missing", "FORM"))
    for key in set(brief) - BRIEF_KEYS:
        errors.append(_point(f"unknown top-level key '{key}'", "EXTRA"))
    fields = brief.get("fields")
    if not isinstance(fields, dict):
        return errors + [_point("'fields' must be an object", "FORM")]
    for key in set(fields) - set(REQUIRED_FIELDS) - set(OPTIONAL_FIELDS):
        errors.append(_point(f"unknown field '{key}'", "EXTRA"))
    for key, field in fields.items():
        label = website_messages.term(key)
        first = len(errors)
        if not isinstance(field, dict) or set(field) - {"value", "status", "note"}:
            errors.append(
                _point(
                    f"field '{key}' must be an object with value, status and optional note",
                    "ENTRY",
                    label=label,
                )
                if key in REQUIRED_FIELDS + OPTIONAL_FIELDS
                else _point(
                    f"field '{key}' must be an object with value, status and optional note", "EXTRA"
                )
            )
            continue
        if field.get("status") not in FIELD_STATUS:
            errors.append(
                _point(
                    f"field '{key}': status must be one of {', '.join(FIELD_STATUS)}",
                    "STATE",
                    label=label,
                )
            )
        if field.get("status") != "open" and field.get("value") in (None, "", [], {}):
            errors.append(
                _point(
                    f"field '{key}': a {field.get('status')} field needs a value",
                    "VALUE",
                    label=label,
                )
            )
        if key not in REQUIRED_FIELDS + OPTIONAL_FIELDS:  # a message never names such an entry
            errors[first:] = [_point(str(error), "EXTRA") for error in errors[first:]]
    lang = (
        fields.get("site_language", {}).get("value")
        if isinstance(fields.get("site_language"), dict)
        else None
    )
    if lang is not None and not (isinstance(lang, str) and LANG_RE.match(lang)):
        errors.append(
            _point(
                "site_language must be a language tag such as de, en or pt-BR (the language of the website, not of the operator)",
                "LANGUAGE_CODE",
            )
        )
    palette = (
        fields.get("palette", {}).get("value") if isinstance(fields.get("palette"), dict) else None
    )
    if palette is not None:
        errors += _palette_problems(palette, "palette", website_messages.term("palette"))
    proposals = brief.get("palette_proposals", [])
    if not isinstance(proposals, list):
        errors.append(_point("palette_proposals must be a list", "FORM"))
    else:
        for index, item in enumerate(proposals):
            errors += _palette_problems(
                item,
                f"palette_proposals[{index}]",
                _point("", "PROPOSAL", number=index + 1),
                need_reason=True,
            )
    return errors


def _palette_problems(palette, where, said, need_reason=False) -> list:
    if not isinstance(palette, dict) or set(palette) - {"name", "colors", "rationale"}:
        return [
            _point(
                f"{where} must be an object with name, colors and rationale",
                "PALETTE_FORM",
                where=said,
            )
        ]
    out = []
    if not isinstance(palette.get("name"), str) or not palette["name"].strip():
        out.append(_point(f"{where}.name is required", "PALETTE_NAME", where=said))
    colors = palette.get("colors")
    if not isinstance(colors, dict) or "primary" not in colors or "background" not in colors:
        out.append(
            _point(
                f"{where}.colors needs at least primary and background", "PALETTE_BASE", where=said
            )
        )
    else:
        for role, value in colors.items():
            if not (isinstance(value, str) and HEX_RE.match(value)):
                out.append(
                    _point(
                        f"{where}.colors.{role} must be a #rrggbb colour", "PALETTE_HEX", where=said
                    )
                )
    if need_reason and not (
        isinstance(palette.get("rationale"), str) and palette["rationale"].strip()
    ):
        out.append(
            _point(f"{where}.rationale (short reason) is required", "PALETTE_REASON", where=said)
        )
    return out


def brief_open_items(brief) -> list:
    items = []
    fields = brief.get("fields", {})
    for key in REQUIRED_FIELDS:
        field = fields.get(key)
        if not field:
            items.append(f"{key}: missing")
        elif field.get("status") != "confirmed":
            items.append(f"{key}: {field.get('status')}")
    return items


# ------------------------------------------------------------------ record


def empty_record(site: str) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "site": site,
        "brief": {"revision": 0, "confirmed": None},
        "design": {"revisions": [], "approval": None},
        "implementation": None,
        "checks": None,
    }


SHA_RE = re.compile(r"^[0-9a-f]{64}$")


def _int(value, minimum=0) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


def _sha(value, nullable=False) -> bool:
    return (nullable and value is None) or (isinstance(value, str) and bool(SHA_RE.match(value)))


def _exact(obj, keys, where, errors) -> bool:
    if not isinstance(obj, dict):
        errors.append(f"{where} must be an object")
        return False
    for key in sorted(set(obj) - set(keys)):
        errors.append(f"{where}: unknown key '{key}'")
    for key in sorted(set(keys) - set(obj)):
        errors.append(f"{where}: missing key '{key}'")
    return set(obj) == set(keys)


def validate_record(record: dict, site: str) -> list:
    """Every field of flow.json, nested types and the relations between them. Returns problems; the record is not modified."""
    errors = []
    _exact(
        record,
        ("schema_version", "site", "brief", "design", "implementation", "checks"),
        "flow.json",
        errors,
    )
    brief = record.get("brief")
    if _exact(brief, ("revision", "confirmed"), "brief", errors):
        if not _int(brief["revision"]):
            errors.append("brief.revision must be a non-negative integer")
        confirmed = brief["confirmed"]
        if confirmed is not None and _exact(
            confirmed, ("revision", "sha256", "statement"), "brief.confirmed", errors
        ):
            if not _int(confirmed["revision"], 1) or (
                _int(brief["revision"]) and confirmed["revision"] > brief["revision"]
            ):
                errors.append(
                    "brief.confirmed.revision must be an integer between 1 and brief.revision"
                )
            if not _sha(confirmed["sha256"]):
                errors.append("brief.confirmed.sha256 must be a sha256")
            if not (isinstance(confirmed["statement"], str) and confirmed["statement"].strip()):
                errors.append("brief.confirmed.statement must be a non-empty string")
    design = record.get("design")
    revisions = {}
    if _exact(design, ("revisions", "approval"), "design", errors) and isinstance(
        design["revisions"], list
    ):
        for index, rev in enumerate(design["revisions"], 1):
            where = f"design.revisions[{index - 1}]"
            if not _exact(
                rev,
                ("revision", "brief_revision", "brief_sha256", "variants", "comparison_sha256"),
                where,
                errors,
            ):
                continue
            if not _int(rev["revision"], 1) or rev["revision"] != index:
                errors.append(
                    f"{where}.revision must be {index} (revisions are numbered without gaps)"
                )
            if not _int(rev["brief_revision"], 1) or (
                isinstance(brief, dict)
                and _int(brief.get("revision"))
                and rev["brief_revision"] > brief["revision"]
            ):
                errors.append(
                    f"{where}.brief_revision must be an integer between 1 and brief.revision"
                )
            for key in ("brief_sha256", "comparison_sha256"):
                if not _sha(rev[key]):
                    errors.append(f"{where}.{key} must be a sha256")
            variants = rev["variants"]
            if not isinstance(variants, dict) or not variants:
                errors.append(f"{where}.variants must be an object with at least one variant")
                continue
            for name, entry in variants.items():
                if not VARIANT_RE.match(str(name)):
                    errors.append(f"{where}.variants: invalid variant name '{name}'")
                    continue
                keys = (
                    ("file", "sha256", "templates")
                    if isinstance(entry, dict) and "templates" in entry
                    else ("file", "sha256")
                )
                if not _exact(entry, keys, f"{where}.variants.{name}", errors):
                    continue
                templates = entry.get("templates", {})
                if not isinstance(templates, dict) or not all(
                    KIND_RE.match(str(k)) and _sha(v) for k, v in templates.items()
                ):
                    errors.append(
                        f"{where}.variants.{name}.templates must map kinds of pages to sha256 values"
                    )
                if entry["file"] != f"{name}.html":
                    errors.append(f"{where}.variants.{name}.file must be '{name}.html'")
                if not _sha(entry["sha256"]):
                    errors.append(f"{where}.variants.{name}.sha256 must be a sha256")
            revisions[index] = rev
    elif isinstance(design, dict):
        errors.append("design.revisions must be a list")
    approval = design.get("approval") if isinstance(design, dict) else None
    if approval is not None and _exact(
        approval,
        (
            "revision",
            "variant",
            "variant_sha256",
            "brief_sha256",
            "statement",
            "index_sha256_at_approval",
        ),
        "design.approval",
        errors,
    ):
        rev = revisions.get(approval["revision"]) if _int(approval["revision"], 1) else None
        if rev is None:
            errors.append("design.approval.revision refers to a revision that does not exist")
        else:
            entry = (
                rev["variants"].get(approval["variant"])
                if isinstance(rev.get("variants"), dict) and isinstance(approval["variant"], str)
                else None
            )
            if not isinstance(entry, dict) or entry.get("sha256") != approval["variant_sha256"]:
                errors.append(
                    "design.approval.variant does not exist in that revision or its hash differs from the registered one"
                )
            if approval["brief_sha256"] != rev.get("brief_sha256"):
                errors.append(
                    "design.approval.brief_sha256 differs from the brief the revision was made from"
                )
        if (
            not _sha(approval["variant_sha256"])
            or not _sha(approval["brief_sha256"])
            or not _sha(approval["index_sha256_at_approval"], nullable=True)
        ):
            errors.append("design.approval hashes must be sha256 values")
        if not (isinstance(approval["statement"], str) and approval["statement"].strip()):
            errors.append("design.approval.statement must be a non-empty string")
    impl = record.get("implementation")
    extra = tuple(key for key in ("files", "checked") if isinstance(impl, dict) and key in impl)
    if impl is not None and _exact(
        impl,
        (
            "status",
            "approval_revision",
            "variant",
            "variant_sha256",
            "base_sha256",
            "result_sha256",
            "base_files",
        )
        + extra,
        "implementation",
        errors,
    ):
        for key in ("base_files", "files"):
            if key in impl and not (
                isinstance(impl[key], dict)
                and all(isinstance(k, str) and _sha(v) for k, v in impl[key].items())
            ):
                errors.append(f"implementation.{key} must map files to sha256 values")
        if "checked" in impl and not (
            isinstance(impl["checked"], dict)
            and set(impl["checked"]) == {"files", "state"}
            and _sha(impl["checked"]["files"])
            and impl["checked"]["state"] in ("passed", "failed")
        ):
            errors.append("implementation.checked must be {files, state}")
        if impl["status"] not in ("started", "done"):
            errors.append("implementation.status must be started or done")
        rev = (
            revisions.get(impl["approval_revision"]) if _int(impl["approval_revision"], 1) else None
        )
        entry = (
            rev["variants"].get(impl["variant"])
            if rev and isinstance(rev.get("variants"), dict) and isinstance(impl["variant"], str)
            else None
        )
        if not isinstance(entry, dict) or entry.get("sha256") != impl["variant_sha256"]:
            errors.append(
                "implementation refers to a revision/variant that does not exist or whose hash differs"
            )
        if not _sha(impl["base_sha256"], nullable=True):
            errors.append("implementation.base_sha256 must be a sha256 or null")
        if impl["status"] == "done" and not _sha(impl["result_sha256"]):
            errors.append("a done implementation needs result_sha256")
        if impl["status"] == "started" and impl["result_sha256"] is not None:
            errors.append("a started implementation has no result_sha256")
        if impl["status"] == "done" and "files" not in impl:
            errors.append(
                "a done implementation without the list of written files (files) comes from an older format and is not read; the record is not changed"
            )
    checks = record.get("checks")
    if checks is not None and _exact(
        checks, ("for_sha256", "technical", "visual", "visual_note"), "checks", errors
    ):
        if not _sha(checks["for_sha256"]):
            errors.append("checks.for_sha256 must be a sha256")
        for key in ("technical", "visual"):
            if checks[key] not in ("open", "passed", "failed"):
                errors.append(f"checks.{key} must be open, passed or failed")
        if not isinstance(checks["visual_note"], str):
            errors.append("checks.visual_note must be a string")
        if not isinstance(impl, dict) or impl.get("status") != "done":
            errors.append("checks are recorded without a finished implementation")
    if record.get("site") != site:
        errors.append(f"flow.json belongs to site {record.get('site')!r}, not {site!r}")
    if not _int(record.get("schema_version")) or record["schema_version"] != SCHEMA_VERSION:
        errors.append(f"schema_version must be the integer {SCHEMA_VERSION}")
    return errors


def load_record(root: Path, site: str):
    """(record | None when absent, problem | None). A damaged or unknown record is a problem, never replaced."""
    path = project_dir(root, site) / FLOW
    try:
        raw = read_bytes(root, path)
    except Failure as error:
        return None, _reason(error)
    if raw is None:
        return None, None
    try:
        record = _load_json(raw, str(path))
    except Failure as error:
        return None, _reason(error)
    if not isinstance(record, dict):
        return None, f"{path} is not a JSON object"
    if not _int(record.get("schema_version")) or record.get("schema_version") != SCHEMA_VERSION:
        return None, (
            f"{path} has schema_version {record.get('schema_version')!r}; this plugin reads version {SCHEMA_VERSION} only. "
            "Nothing is migrated or overwritten."
        )
    if record.get("site") != site:
        return None, f"{path} belongs to site {record.get('site')!r}, not {site!r}"
    errors = validate_record(record, site)
    if errors:
        return None, f"{path} is damaged or inconsistent: " + "; ".join(errors[:8]) + (
            " ..." if len(errors) > 8 else ""
        ) + " Nothing is repaired or overwritten."
    return record, None


def save_record(root: Path, site: str, record: dict):
    write_atomic(root, project_dir(root, site) / FLOW, dumps(record))


def _require_writable(root: Path, site: str):
    record, problem = load_record(root, site)
    if problem:
        raise Failure(
            "FLOW_RECORD_UNREADABLE",
            path=str(project_dir(root, site) / FLOW),
            detail=f"the flow state is unreadable: {problem} Nothing was written.",
        )
    return record or empty_record(site)


# ------------------------------------------------------------------ derived status


def existing_artifacts(root: Path, site: str = None) -> list:
    """Names (not contents) of website/flow artifacts that exist although there is no manifest, so a project is not 'new'."""
    root = Path(root)
    found = []

    def present(rel):
        return os.path.lexists(root / rel)

    for rel in (".project/specs",):
        folder = root / rel
        if os.path.lexists(folder):
            try:
                if folder.is_symlink() or any(folder.iterdir()):
                    found.append(rel + "/")
            except OSError:
                found.append(rel + "/ (unreadable)")
    flow = root / BASE
    if os.path.lexists(flow):
        try:
            names = [p.name for p in flow.iterdir()] if not flow.is_symlink() else ["(symlink)"]
        except OSError:
            names = ["(unreadable)"]
        if site is None and names:
            found.append(f"{BASE.as_posix()}/{', '.join(sorted(names))}")
        elif site is not None and (
            site in names or "(symlink)" in names or "(unreadable)" in names
        ):
            found.append(f"{BASE.as_posix()}/{site}")
    sites_dir = root / "sites"
    if os.path.lexists(sites_dir):
        try:
            names = (
                [p.name for p in sites_dir.iterdir()]
                if not sites_dir.is_symlink()
                else ["(symlink)"]
            )
        except OSError:
            names = ["(unreadable)"]
        if site is None and names:
            found.append("sites/" + ", ".join(sorted(names)))
        elif site is not None and (
            site in names or "(symlink)" in names or "(unreadable)" in names
        ):
            found.append(f"sites/{site}")
    return found


def setup_state(context, root: Path, site: str) -> dict:
    """missing | complete | contradictory, from the manifest, the configuration and the site folder (not from one file's existence)."""
    root = Path(root)
    manifest_file = root / manifest_lib.SPECS / manifest_lib.FILE
    if not manifest_file.is_file():
        leftovers = existing_artifacts(root, site)
        if leftovers:
            return {
                "state": "contradictory",
                "problems": [
                    "website or flow artifacts exist ("
                    + "; ".join(leftovers)
                    + ") but .project/specs/website.json is missing. "
                    "This is not a new project, so no new setup is started; nothing was changed. Restore the manifest or tell the person."
                ],
            }
        return {"state": "missing", "problems": []}
    try:
        data = manifest_lib.load(manifest_file)
        errors = manifest_lib.problems(
            context, data, root / manifest_lib.SPECS / manifest_lib.SCHEMA
        )
    except Failure as error:
        return {"state": "contradictory", "problems": [_reason(error)]}
    if errors:
        return {"state": "contradictory", "problems": errors}
    component = next((c for c in data["components"] if c["name"] == site), None)
    if component is None:
        leftovers = [x for x in existing_artifacts(root, site) if x.endswith(f"/{site}")]
        if leftovers:
            return {
                "state": "contradictory",
                "problems": [
                    f"the manifest has no site '{site}' but artifacts of it exist ({'; '.join(leftovers)}); no new setup is started and nothing was changed."
                ],
            }
        return {
            "state": "missing",
            "problems": [],
            "note": f"the project has a manifest but no site '{site}'",
        }
    problems = []
    folder = root / component["path"]
    if not folder.is_dir() or folder.is_symlink():
        problems.append(f"site folder {component['path']} is missing or a link")
    else:
        for rel in ("package.json", "src/pages/index.astro"):
            if not (folder / rel).is_file():
                problems.append(f"{component['path']}/{rel} is missing")
    found = consistency.check(root, component)
    problems += found["conflicts"]
    unverifiable = found["unverifiable"]
    if problems:
        return {
            "state": "contradictory",
            "problems": problems,
            "unverifiable": unverifiable,
            "component": component,
        }
    return {
        "state": "complete",
        "problems": [],
        "unverifiable": unverifiable,
        "component": component,
    }


def require_complete(context, root: Path, site: str, detail: str) -> dict:
    """The setup state of a site that must be complete. Missing files of a registered website get their own failure: setup
    does not write them again."""
    setup = setup_state(context, root, site)
    if setup["state"] == "complete":
        return setup
    if "component" in setup:
        folder = Path(root) / setup["component"]["path"]
        if folder.is_dir() and not folder.is_symlink():
            missing = [
                str(folder / rel)
                for rel in ("package.json", "src/pages/index.astro")
                if not (folder / rel).is_file()
            ]
            if missing:
                raise Failure("SITE_FILES_MISSING", path=", ".join(missing), detail=detail)
    raise Failure("SETUP_INCOMPLETE", site=site, detail=detail)


def require_for(context, root: Path, site: str, skill: str) -> None:
    """What `brief` and `design` need before their first step: the failure their work would end with, before any question.
    Read-only."""
    if skill == "brief":
        require_complete(
            context, root, site, "setup is not complete for this site; no brief is worked out."
        )
    elif skill == "design":
        _require_confirmed_brief(root, site, _require_writable(root, site))
        require_complete(
            context,
            root,
            site,
            "setup is not complete for this site; no design revision is started.",
        )


def require_set_up(context, root: Path, query=None, cwd=None, last=None) -> tuple:
    """The gate before a writing skill (R35): the selected site is registered in a readable manifest, its folder exists and its
    domain configuration agrees. Returns (resolver result, unverifiable notes); otherwise a Failure or Ask. Read-only.

    Deliberately not `setup_state == complete`: an adopted site without package or start page is set up too; what a skill needs
    beyond the registration is checked by that skill."""
    root = Path(root)
    require_current_layout(root)
    manifest_file = root / manifest_lib.SPECS / manifest_lib.FILE
    if not manifest_file.is_file():
        if existing_artifacts(root):  # not a new project: the list got lost
            raise Failure("GATE_SITE_LIST_LOST", path=str(manifest_file))
        raise Failure("SITE_LIST_MISSING", path=str(manifest_file))
    components = sites.load(context, root)
    try:
        result = sites.resolve(components, root, query, cwd, last)
    except Failure as failure:
        if failure.code != "SITE_UNKNOWN":
            raise
        raise Failure("GATE_SITE_UNKNOWN", **failure.facts) from None
    component = result["component"]
    if not (root / component["path"]).is_dir():
        raise Failure("SITE_FOLDER_MISSING", path=str(root / component["path"]))
    return result, manifest_lib.require_consistent(root, component)


def _brief_current(root: Path, site: str):
    path = project_dir(root, site) / BRIEF
    raw = read_bytes(root, path)
    if raw is None:
        return None, None, None
    document = _load_json(raw, str(path))
    errors = validate_brief(document, stored=True)
    if errors:
        raise Failure(
            "BRIEF_DAMAGED",
            path=str(path),
            detail=f"{path} is damaged: "
            + "; ".join(errors)
            + " It is not repaired or overwritten.",
        )
    return document, sha256(raw), raw


def derive(context, root: Path, site: str) -> dict:
    """The complete derived state of one site. Read-only."""
    root = Path(root)
    result = {"site": site, "setup": setup_state(context, root, site), "problems": [], "stale": []}
    record, problem = load_record(root, site)
    if problem:
        result.update(state="unreadable", next_step="report-damaged-state", problems=[problem])
        return result
    record = record or empty_record(site)
    result["problems"] += (
        result["setup"].get("problems", []) if result["setup"]["state"] == "contradictory" else []
    )
    brief_state = _derive_brief(root, site, record, result)
    design_state = _derive_design(root, site, record, brief_state, result)
    impl_state = _derive_implementation(root, site, record, design_state, result)
    checks = _derive_checks(root, site, record, impl_state, result)
    result.update(brief=brief_state, design=design_state, implementation=impl_state, checks=checks)
    result["next_step"] = _next_step(result)
    result["state"] = "ok" if not [p for p in result["problems"] if p] else "problems"
    return result


def _derive_brief(root, site, record, result) -> dict:
    try:
        document, sha, _ = _brief_current(root, site)
    except Failure as error:
        result["problems"].append(_reason(error))
        return {"state": "damaged"}
    if document is None:
        if record["brief"]["revision"]:
            result["problems"].append("flow.json records a brief but brief.json is missing")
            return {"state": "damaged"}
        return {"state": "missing"}
    errors = validate_brief(document)
    if errors:
        result["problems"].append("brief.json is invalid: " + "; ".join(errors))
        return {"state": "damaged"}
    if document.get("revision") != record["brief"]["revision"]:
        result["problems"].append(
            f"brief.json is revision {document.get('revision')} but flow.json records {record['brief']['revision']}"
        )
        return {"state": "damaged"}
    confirmed = record["brief"]["confirmed"]
    state = {
        "state": "in-progress",
        "revision": document["revision"],
        "sha256": sha,
        "open_items": brief_open_items(document),
    }
    if confirmed:
        if confirmed["sha256"] == sha:
            state["state"] = "confirmed"
        else:
            state["changed_since_confirmation"] = True
            state["confirmed_revision"] = confirmed["revision"]
    return state


def _lost_assets(root, folder, raw, number, name) -> list:
    try:
        lost = [
            ref
            for ref in page_references(raw.decode("utf-8", "replace"))
            if ref.startswith("assets/") and _asset(root, folder, ref) is None
        ]
    except Failure as error:
        return [_reason(error)]
    return [
        f"design revision {number}: the image {ref} of variant {name} is missing or changed"
        for ref in lost
    ]


def _variant_problems(root, site, revision) -> list:
    folder = revision_dir(root, site, revision["revision"])
    out = []
    if _removed(root, site, revision["revision"]):
        return out
    for name, entry in sorted(revision["variants"].items()):
        try:
            raw = read_bytes(root, folder / entry["file"])
        except Failure as error:
            out.append(_reason(error))
            continue
        if raw is None:
            out.append(
                f"design revision {revision['revision']}: variant {name} ({entry['file']}) is missing"
            )
        elif sha256(raw) != entry["sha256"]:
            out.append(
                f"design revision {revision['revision']}: variant {name} was changed after it was registered"
            )
        else:
            out += _lost_assets(root, folder, raw, revision["revision"], name)
        for kind, expected in sorted(entry.get("templates", {}).items()):
            try:
                template = read_bytes(root, folder / f"{name}.{kind}.html")
            except Failure as error:
                out.append(_reason(error))
                continue
            if template is None or sha256(template) != expected:
                out.append(
                    f"design revision {revision['revision']}: the {kind} template of variant {name} is missing or was changed"
                )
            else:
                out += _lost_assets(root, folder, template, revision["revision"], name)
    for label, name, expected in (
        ("comparison page", "index.html", revision["comparison_sha256"]),
        ("revision manifest", "manifest.json", None),
    ):
        try:
            raw = read_bytes(root, folder / name)
        except Failure as error:
            out.append(_reason(error))
            continue
        if raw is None:
            out.append(f"design revision {revision['revision']}: the {label} ({name}) is missing")
        elif expected is not None and sha256(raw) != expected:
            out.append(
                f"design revision {revision['revision']}: the {label} ({name}) was changed after it was registered"
            )
        elif expected is None and raw != dumps(revision):
            out.append(
                f"design revision {revision['revision']}: the {label} ({name}) differs from the registered record"
            )
    return out


def _feedback_count(root, site, number) -> int:
    path = revision_dir(root, site, number) / "feedback.jsonl"
    try:
        raw = read_bytes(root, path)
    except Failure:
        return 0
    return len(
        [line for line in (raw or b"").decode("utf-8", "replace").splitlines() if line.strip()]
    )


def _derive_design(root, site, record, brief_state, result) -> dict:
    revisions = record["design"]["revisions"]
    if not revisions:
        return {"state": "missing", "revisions": 0}
    latest = revisions[-1]
    state = {
        "revisions": len(revisions),
        "latest": latest["revision"],
        "variants": sorted(latest["variants"]),
        "feedback_on_latest": _feedback_count(root, site, latest["revision"]),
    }
    damaged = [p for rev in revisions for p in _variant_problems(root, site, rev)]
    if damaged:
        result["problems"] += damaged
        state["state"] = "damaged"
        return state
    confirmed = record["brief"]["confirmed"]
    basis_ok = (
        brief_state.get("state") == "confirmed"
        and confirmed
        and latest["brief_sha256"] == confirmed["sha256"]
    )
    if not basis_ok:
        state["state"] = "stale"
        state["reason"] = "the brief changed or is not confirmed since these variants were made"
        result["stale"].append("design")
    approval = record["design"]["approval"]
    if approval:
        state["approval"] = {k: approval[k] for k in ("revision", "variant")}
        reason = None
        if approval["revision"] != latest["revision"]:
            reason = f"revision {latest['revision']} was made after the approval of revision {approval['revision']}"
        elif not basis_ok or approval["brief_sha256"] != (confirmed or {}).get("sha256"):
            reason = "the brief changed after the approval"
        state["approval"]["stale"] = bool(reason)
        if reason:
            state["approval"]["reason"] = reason
            result["stale"].append("approval")
        if not reason:
            state["state"] = "approved"
    if _removed(root, site, latest["revision"]):
        state["drafts_removed"] = True
        built = record["implementation"] and record["implementation"]["status"] == "done"
        if (
            state.get("state") != "approved" or not built
        ):  # nothing left to look at, to approve or to build from
            state["state"] = "missing"
        return state
    if state.get("state") == "approved":
        return state
    if "state" not in state:
        state["state"] = "revising" if state["feedback_on_latest"] else "variants"
    return state


def _index_sha(root, component) -> str:
    raw = read_bytes(root, Path(root) / component["path"] / "src" / "pages" / "index.astro")
    return sha256(raw) if raw is not None else None


def _derive_implementation(root, site, record, design_state, result) -> dict:
    impl = record.get("implementation")
    if not impl:
        return {"state": "missing"}
    if design_state.get("state") == "damaged":
        return {
            "state": "blocked",
            "reason": "a registered design artifact is missing or changed; the implementation record is kept but not used",
        }
    component = result["setup"].get("component")
    current = _index_sha(root, component) if component else None
    approval_ok = design_state.get("state") == "approved"
    same_approval = (
        bool(record["design"]["approval"])
        and impl["approval_revision"] == record["design"]["approval"]["revision"]
        and impl["variant_sha256"] == record["design"]["approval"]["variant_sha256"]
    )
    state = {"approval_revision": impl["approval_revision"], "variant": impl["variant"]}
    if not approval_ok or not same_approval:
        written = impl["result_sha256"] if impl["status"] == "done" else impl["base_sha256"]
        if component and current != written:
            state["page_changed"] = (
                True  # changed by someone else; a later design has to say so (R32)
            )
        state["state"] = "stale"
        state["reason"] = (
            "the approved design or the brief changed after the implementation was started; the written page is kept"
        )
        result["stale"].append("implementation")
        return state
    if impl["status"] == "started":
        state["state"] = "started"
        if current != impl["base_sha256"]:
            state["page_changed_since_start"] = (
                True  # edit result or change by the person: not decided without an edit result
            )
        return state
    from . import building

    files = impl.get("files")
    if current != impl["result_sha256"] or (
        files and component and building.current(root, component, files) != files
    ):
        state["state"] = "user-changed"
        state["reason"] = "a file differs from the one this flow wrote; it is not overwritten"
        return state
    state["state"] = "done"
    return state


def _built_sha(root, component, impl) -> str:
    """What recorded checks are bound to: all written files."""
    from . import building

    return building.digest(building.current(root, component, impl["files"]))


def _derive_checks(root, site, record, impl_state, result) -> dict:
    checks = record.get("checks")
    base = {"technical": "open", "visual": "open"}
    if impl_state.get("state") != "done" or not checks:
        return base
    component = result["setup"].get("component")
    if not component or checks["for_sha256"] != _built_sha(
        root, component, record["implementation"]
    ):
        return {**base, "outdated": True}
    return {"technical": checks["technical"], "visual": checks["visual"]}


def _next_step(result) -> str:
    setup, brief, design = result["setup"]["state"], result["brief"], result["design"]
    if setup == "missing":
        return "setup"
    if setup == "contradictory":
        return "resolve-setup"
    if (
        brief["state"] == "damaged"
        or design.get("state") == "damaged"
        or result["implementation"].get("state") == "blocked"
    ):
        return "report-damaged-state"
    if brief["state"] in ("missing", "in-progress"):
        return "brief"
    if design["state"] in ("missing", "stale"):
        return "design"
    if design["state"] == "variants":
        return "design-choose"
    if design["state"] == "revising":
        return "design-revise"
    impl, checks = result["implementation"], result["checks"]
    if design["state"] == "approved":
        if impl["state"] == "started" and impl.get("page_changed_since_start"):
            return "resolve-implementation-conflict"
        if impl["state"] in ("missing", "started", "stale"):
            return "implement"
        if impl["state"] == "user-changed":
            return "resolve-user-change"
        if checks["technical"] != "passed" or checks["visual"] != "passed":
            return "checks"
        return "done"
    return "design"


def blocker(context, root: Path, site, derived: dict):
    """The coded failure behind a state in which the flow cannot simply go on (`resolve-*`, `report-damaged-state`), else
    None. `site` is None when the project has website files but no website list. Read-only; `problems` stays diagnosis."""
    root, step = Path(root), derived["next_step"]
    if step == "resolve-setup":
        return _setup_blocker(context, root, site, derived["setup"])
    if step == "report-damaged-state":
        return _damage_blocker(root, site, derived)
    if step in ("resolve-implementation-conflict", "resolve-user-change"):
        folder = root / derived["setup"]["component"]["path"]
        return Failure(
            "PAGE_CHANGED", path=str(folder / "src" / "pages" / "index.astro"), stopped=True
        )
    return None


def _setup_blocker(context, root: Path, site, setup: dict) -> Failure:
    manifest_file = root / manifest_lib.SPECS / manifest_lib.FILE
    if not manifest_file.is_file():
        return Failure("GATE_SITE_LIST_LOST", path=str(manifest_file))
    try:
        data = manifest_lib.load(manifest_file)
        errors = manifest_lib.problems(
            context, data, root / manifest_lib.SPECS / manifest_lib.SCHEMA
        )
    except Failure as error:
        return error
    if errors:
        return manifest_lib.invalid(manifest_file, errors)
    component = setup.get("component")
    if component is None:
        return Failure("SITE_NOT_LISTED", site=site, path=str(manifest_file))
    folder = root / component["path"]
    if not folder.is_dir() or folder.is_symlink():
        return Failure("SITE_FOLDER_MISSING", path=str(folder))
    missing = [
        str(folder / rel)
        for rel in ("package.json", "src/pages/index.astro")
        if not (folder / rel).is_file()
    ]
    if missing:
        return Failure("SITE_FILES_MISSING", path=", ".join(missing))
    return manifest_lib.contradictions(
        root, component, consistency.check(root, component)["conflicts"]
    )


def _damage_blocker(root: Path, site: str, derived: dict) -> Failure:
    base = project_dir(root, site)
    record, problem = load_record(root, site)
    if problem:
        return Failure("FLOW_RECORD_UNREADABLE", path=str(base / FLOW))
    if derived["brief"]["state"] == "damaged":
        path = base / BRIEF
        try:
            document = _brief_current(root, site)[0]
        except Failure as error:
            return error
        if document is None:
            return Failure("BRIEF_FILE_MISSING", path=str(path))
        return Failure("BRIEF_REVISION_MISMATCH", path=str(path))
    changed = next(
        rev["revision"]
        for rev in record["design"]["revisions"]
        if _variant_problems(root, site, rev)
    )
    return Failure("DESIGN_REVISION_CHANGED", value=changed)


# ------------------------------------------------------------------ operations


def brief_save(root: Path, site: str, document: dict) -> dict:
    errors = validate_brief(document)
    if errors:
        raise Failure(
            "BRIEF_INVALID",
            points=website_messages.Points(errors),
            detail="the brief is invalid; nothing was saved:\n  " + "\n  ".join(errors),
        )
    record = _require_writable(root, site)
    current, _sha_unused, raw = _brief_current(root, site)
    if current is None and record["brief"]["revision"]:
        raise Failure(
            "BRIEF_FILE_MISSING",
            path=str(project_dir(root, site) / BRIEF),
            detail="flow.json records a brief but brief.json is missing; nothing is overwritten. Restore it from brief-history/ first.",
        )
    if current is not None and current["revision"] != record["brief"]["revision"]:
        raise Failure(
            "BRIEF_REVISION_MISMATCH",
            path=str(project_dir(root, site) / BRIEF),
            detail=f"brief.json is revision {current['revision']} but flow.json records {record['brief']['revision']} "
            "(an earlier write was interrupted?). Nothing is overwritten or repaired; check brief-history/ first.",
        )
    candidate = dict(document)
    candidate["revision"] = record["brief"]["revision"]
    if current is not None and dumps(candidate) == raw:
        return {"state": "unchanged", "revision": record["brief"]["revision"]}
    revision = record["brief"]["revision"] + 1
    candidate["revision"] = revision
    data = dumps(candidate)
    folder = project_dir(root, site)
    history = folder / "brief-history" / f"r{revision:03d}.json"
    kept = read_bytes(root, history)
    if kept is not None and kept != data:
        raise Failure(
            "BRIEF_HISTORY_DIFFERS",
            path=str(history),
            detail=f"brief-history/r{revision:03d}.json already exists with different content (an earlier write was interrupted?). "
            "History is never overwritten; nothing was saved. Compare the files and resolve it by hand.",
        )
    with _tracked() as done:
        if kept is None:
            write_atomic(root, history, data)
            done.append(history)
        write_atomic(root, folder / BRIEF, data)
        done.append(folder / BRIEF)
        record["brief"]["revision"] = revision
        save_record(root, site, record)
    return {
        "state": "saved",
        "revision": revision,
        "open_items": brief_open_items(candidate),
        "invalidates": ["confirmation"] if record["brief"]["confirmed"] else [],
    }


def brief_confirm(root: Path, site: str, statement: str) -> dict:
    if not statement or not statement.strip():
        raise Failure(
            "STATEMENT_NEEDED",
            detail="a confirmation needs the person's explicit statement (--statement); a preselected option or silence is not one.",
        )
    record = _require_writable(root, site)
    document, sha, _ = _brief_current(root, site)
    if document is None:
        raise Failure("BRIEF_NONE", detail="there is no brief to confirm")
    if document["revision"] != record["brief"]["revision"]:
        raise Failure(
            "BRIEF_REVISION_MISMATCH",
            path=str(project_dir(root, site) / BRIEF),
            detail=f"brief.json is revision {document['revision']} but flow.json records {record['brief']['revision']}; nothing is confirmed.",
        )
    errors = validate_brief(document)
    if errors:
        raise Failure(
            "BRIEF_INVALID",
            points=website_messages.Points(errors),
            detail="the brief is invalid: " + "; ".join(errors),
        )
    open_items = brief_open_items(document)
    if open_items:
        raise Failure(
            "BRIEF_OPEN_FIELDS",
            value=website_messages.terms(item.split(":", 1)[0] for item in open_items),
            detail="the brief cannot be confirmed while required fields are not confirmed: "
            + ", ".join(open_items),
        )
    confirmed = record["brief"]["confirmed"]
    if confirmed and confirmed["sha256"] == sha:
        return {"state": "unchanged", "revision": document["revision"]}
    record["brief"]["confirmed"] = {
        "revision": document["revision"],
        "sha256": sha,
        "statement": statement.strip(),
    }
    save_record(root, site, record)
    return {"state": "confirmed", "revision": document["revision"]}


def _require_confirmed_brief(root, site, record):
    document, sha, _ = _brief_current(root, site)
    confirmed = record["brief"]["confirmed"]
    if document is None or not confirmed or confirmed["sha256"] != sha:
        raise Failure(
            "BRIEF_NOT_CONFIRMED",
            detail="the brief is not confirmed (or changed after its confirmation); design variants are only made from a confirmed brief.",
        )
    return document, sha


def knowledge_load(root: Path, site: str) -> dict:
    """What the person confirmed for good about this website. A damaged file stops; it is never replaced."""
    path = project_dir(root, site) / KNOWLEDGE
    raw = read_bytes(root, path)
    if raw is None:
        return {"schema_version": SCHEMA_VERSION, "facts": [], "direction": None}
    data = _load_json(raw, str(path))

    def said(entry, key):
        return (
            isinstance(entry, dict)
            and set(entry) == {key, "statement"}
            and all(isinstance(v, str) and v.strip() for v in entry.values())
        )

    if not (
        isinstance(data, dict)
        and set(data) - {"colours", "plan"} == {"schema_version", "facts", "direction"}
        and _int(data["schema_version"])
        and data["schema_version"] == SCHEMA_VERSION
        and isinstance(data["facts"], list)
        and all(said(f, "text") for f in data["facts"])
        and (data["direction"] is None or said(data["direction"], "choice"))
        and (
            "colours" not in data
            or (said(data["colours"], "mode") and data["colours"]["mode"] in COLOUR_MODES)
        )
        and (
            "plan" not in data
            or (
                isinstance(data["plan"], dict)
                and not plan_problems({k: v for k, v in data["plan"].items() if k != "statement"})
                and bool(data["plan"].get("statement"))
            )
        )
    ):
        raise Failure(
            "KNOWLEDGE_UNREADABLE",
            path=str(path),
            detail=f"{path} does not have the current format; nothing is repaired or overwritten.",
        )
    return data


def _said(text: str, statement: str):
    if not statement or not statement.strip():
        raise Failure(
            "STATEMENT_NEEDED",
            detail="this is saved only with the person's own words (--statement).",
        )
    if not text or not text.strip():
        raise Failure("KNOWLEDGE_EMPTY", detail="the text to save must not be empty")
    return text.strip(), statement.strip()


def _knowledge_save(root, site, data):
    write_atomic(root, project_dir(root, site) / KNOWLEDGE, dumps(data))


def knowledge_add(root: Path, site: str, text: str, statement: str) -> dict:
    text, statement = _said(text, statement)
    data = knowledge_load(root, site)
    if any(f["text"] == text for f in data["facts"]):
        return {"state": "unchanged", "facts": [f["text"] for f in data["facts"]]}
    data["facts"].append({"text": text, "statement": statement})
    _knowledge_save(root, site, data)
    return {"state": "recorded", "facts": [f["text"] for f in data["facts"]]}


def knowledge_remove(root: Path, site: str, text: str, statement: str) -> dict:
    text, statement = _said(text, statement)
    data = knowledge_load(root, site)
    kept = [f for f in data["facts"] if f["text"] != text]
    if len(kept) == len(data["facts"]):
        raise Failure("KNOWLEDGE_UNKNOWN", value=text, detail=f"no saved fact reads '{text}'")
    data["facts"] = kept
    _knowledge_save(root, site, data)
    return {"state": "removed", "facts": [f["text"] for f in kept]}


def directions_check(context, root: Path, site: str, language: str = "en") -> dict:
    """Check the three draft directions and write their comparison page. Without files: create the folder for them."""
    record = _require_writable(root, site)
    document, _ = _require_confirmed_brief(root, site, record)
    require_complete(
        context, root, site, "setup is not complete for this site; no directions are drafted."
    )
    folder = designs_dir(root, site) / "directions"
    _no_links(root, folder)
    names = (
        sorted(p.stem for p in folder.glob("*.html") if VARIANT_RE.match(p.stem))
        if folder.is_dir()
        else []
    )
    if not names:
        with _tracked() as done:
            _ignore_drafts(root)
            folder.mkdir(parents=True, exist_ok=True)
            done.append(folder)
        return {
            "state": "created",
            "path": str(folder.relative_to(root)),
            "expected": list(DIRECTIONS),
            "site_language": document["fields"]["site_language"]["value"],
            "palette": document["fields"]["palette"]["value"],
            "knowledge": [f["text"] for f in knowledge_load(root, site)["facts"]],
        }
    free = _free_colours(knowledge_load(root, site))
    if tuple(names) != DIRECTIONS:
        raise Failure(
            "DIRECTIONS_COUNT",
            value=len(names),
            detail=f"exactly the three directions A.html, B.html, C.html are expected; found {', '.join(names)}",
        )
    problems, seen = [], {}
    for name in names:
        raw = read_bytes(root, folder / f"{name}.html")
        if len(raw) > MAX_BYTES:
            problems.append(
                _point(
                    f"{name}.html is larger than {MAX_BYTES} bytes", "VARIANT_SIZE", variant=name
                )
            )
            continue
        page = raw.decode("utf-8", "replace")
        found = validate_variant(page, document, free)["problems"] + _asset_problems(
            root, folder, page
        )
        problems += [_point(f"{name}.html: {p}", p.point, variant=name, **p.facts) for p in found]
        if raw in seen:
            problems.append(
                _point(
                    f"directions {seen[raw]} and {name} are the same file",
                    "VARIANT_SAME",
                    first=seen[raw],
                    second=name,
                )
            )
        seen[raw] = name
    if problems:
        raise Failure(
            "DESIGN_REJECTED",
            points=website_messages.Points(problems),
            detail="the directions are not accepted:\n  " + "\n  ".join(problems),
        )
    write_atomic(
        root,
        folder / "index.html",
        comparison_page(context.texts, None, names, language).encode("utf-8"),
    )
    return {
        "state": "checked",
        "directions": names,
        "comparison": str((folder / "index.html").relative_to(root)),
    }


def _free_colours(known: dict) -> bool:
    return known.get("colours", {}).get("mode") == "free"


def plan_problems(plan) -> list:
    """Problems of a page plan {structure, pages: [{path, title, template}]}."""
    if (
        not isinstance(plan, dict)
        or set(plan) != {"structure", "pages"}
        or not isinstance(plan["pages"], list)
    ):
        return ["a plan holds exactly 'structure' and the list 'pages'"]
    structure, pages = plan["structure"], plan["pages"]
    if structure not in STRUCTURES:
        return [f"structure must be one of {', '.join(STRUCTURES)}"]
    if not 1 <= len(pages) <= MAX_PAGES:
        return [f"a plan has between 1 and {MAX_PAGES} pages"]
    for page in pages:
        if not (
            isinstance(page, dict)
            and set(page) == {"path", "title", "template"}
            and all(isinstance(v, str) for v in page.values())
            and PAGE_PATH_RE.match(page["path"])
            and page["title"].strip()
            and KIND_RE.match(page["template"])
        ):
            return [
                "every page needs a path like /leistungen/, a title and a template name of lowercase letters"
            ]
        if (page["path"] == "/") != (page["template"] == START_KIND):
            return ["the start page '/' and only it uses the template 'start'"]
    paths = [page["path"] for page in pages]
    if "/" not in paths or len(set(paths)) != len(paths):
        return ["the paths must be unique and include the start page '/'"]
    if (structure == "onepage") != (len(pages) == 1):
        return [
            "a one-page website has only the start page; hybrid and multipage have further pages"
        ]
    return []


def plan_set(root: Path, site: str, plan: dict, statement: str) -> dict:
    """The page plan the person agreed to."""
    if not statement or not statement.strip():
        raise Failure(
            "STATEMENT_NEEDED",
            detail="the page plan is saved only with the person's own words (--statement).",
        )
    problems = plan_problems(plan)
    if problems:
        raise Failure("PLAN_INVALID", detail="; ".join(problems))
    record = _require_writable(root, site)
    _require_confirmed_brief(root, site, record)
    data = knowledge_load(root, site)
    data["plan"] = dict(plan, statement=statement.strip())
    _knowledge_save(root, site, data)
    return {"state": "recorded", "structure": plan["structure"], "templates": _kinds(data)}


def _kinds(known: dict) -> list:
    """The kinds of pages besides the start page that a design needs a template for."""
    return sorted(
        {
            page["template"]
            for page in known.get("plan", {}).get("pages", [])
            if page["template"] != START_KIND
        }
    )


def colours_set(root: Path, site: str, mode: str, statement: str) -> dict:
    """The person's answer whether the directions keep the colours of the brief."""
    mode, statement = _said(mode, statement)
    if mode not in COLOUR_MODES:
        raise Failure("KNOWLEDGE_UNKNOWN", value=mode, detail="--mode takes 'brief' or 'free'")
    record = _require_writable(root, site)
    _require_confirmed_brief(root, site, record)
    data = knowledge_load(root, site)
    data["colours"] = {"mode": mode, "statement": statement}
    _knowledge_save(root, site, data)
    return {"state": "recorded", "colours": mode}


def direction_choose(
    root: Path, site: str, choice: str, statement: str, palette: dict = None
) -> dict:
    """The look the person picked (one direction, a mix, or their own model), described so that it survives the drafts."""
    choice, statement = _said(choice, statement)
    record = _require_writable(root, site)
    document, _ = _require_confirmed_brief(root, site, record)
    data = knowledge_load(root, site)
    if _free_colours(data) and palette is None:
        raise Failure(
            "PALETTE_NEEDED",
            detail="the directions had their own colours: name the colours of the chosen look (--palette)",
        )
    data["direction"] = {"choice": choice, "statement": statement}
    changed = palette is not None and palette != document["fields"]["palette"]["value"]
    if (
        changed
    ):  # the chosen colours become the confirmed colours of the website, so there is one source
        document = dict(
            document,
            fields=dict(document["fields"], palette={"value": palette, "status": "confirmed"}),
        )
        brief_save(root, site, document)
        brief_confirm(root, site, statement)
    if (
        palette is not None
    ):  # decided: later work keeps these colours until the person says otherwise
        data["colours"] = {"mode": "brief", "statement": statement}
    _knowledge_save(root, site, data)
    return {"state": "chosen", "direction": choice, "brief_changed": changed}


def design_new(context, root: Path, site: str, feedback: str = None) -> dict:
    """Create (or resume) the directory of the next design revision. Earlier revisions stay untouched."""
    record = _require_writable(root, site)
    document, brief_sha = _require_confirmed_brief(root, site, record)
    require_complete(
        context, root, site, "setup is not complete for this site; no design revision is started."
    )
    revisions = record["design"]["revisions"]
    known = knowledge_load(root, site)
    if not known["direction"]:
        raise Failure(
            "DIRECTION_NEEDED",
            detail="no design direction is chosen yet: draft three directions (directions-check) and save the person's choice (direction-choose).",
        )
    if "plan" not in known:
        raise Failure(
            "PLAN_NEEDED",
            detail="no page plan is saved yet: agree on structure and pages and save them (plan-set).",
        )
    number = (revisions[-1]["revision"] if revisions else 0) + 1
    target = revision_dir(root, site, number)
    _no_links(root, target)
    if target.exists():
        return {
            "state": "resumed",
            "revision": number,
            "path": str(target.relative_to(root)),
            "direction": known["direction"]["choice"],
            "knowledge": [f["text"] for f in known["facts"]],
            "plan": known["plan"],
            "templates": _kinds(known),
        }
    if (
        revisions
        and not _removed(root, site, revisions[-1]["revision"])
        and not (
            record["design"]["approval"]
            or _feedback_count(root, site, revisions[-1]["revision"])
            or revisions[-1]["brief_sha256"] != brief_sha
        )
    ):
        raise Failure(
            "DESIGN_NEEDS_FEEDBACK",
            value=revisions[-1]["revision"],
            detail=f"revision {revisions[-1]['revision']} has no feedback yet; record the person's feedback (design-feedback) before a new revision.",
        )
    with _tracked() as done:
        _ignore_drafts(root)
        target.mkdir(parents=True)
        done.append(target)
        if feedback and revisions:
            write_atomic(
                root, target / "from-feedback.txt", feedback.strip().encode("utf-8") + b"\n"
            )
    return {
        "state": "created",
        "revision": number,
        "path": str(target.relative_to(root)),
        "brief_revision": document["revision"],
        "site_language": document["fields"]["site_language"]["value"],
        "palette": document["fields"]["palette"]["value"],
        "direction": known["direction"]["choice"],
        "knowledge": [f["text"] for f in known["facts"]],
        "plan": known["plan"],
        "templates": _kinds(known),
    }


_ELSEWHERE = ("http:", "https:", "//", "ftp:")  # an address on another server


class _Scan(HTMLParser):
    STRUCT = {
        "header",
        "nav",
        "main",
        "section",
        "article",
        "aside",
        "footer",
        "h1",
        "h2",
        "h3",
        "ul",
        "ol",
        "figure",
        "form",
        "blockquote",
        "table",
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skeleton, self.stack, self.unmarked, self.open_texts = [], [], [], []
        self.lang, self.scripts, self.external, self.css, self._in_style = None, 0, [], [], False
        self.void = {"br", "img", "meta", "link", "hr", "input", "source"}
        self.files, self.demo_texts, self.sample_texts = [], [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang")
        if tag == "script":
            self.scripts += 1
        if tag == "style":
            self._in_style = True
        for key in (
            "src",
            "href",
            "xlink:href",
            "action",
            "formaction",
            "poster",
            "data",
            "background",
        ):
            value = (attrs.get(key) or "").strip().lower()
            if value.startswith(_ELSEWHERE) or value.startswith(("javascript:", "data:text/html")):
                self.external.append(f"<{tag} {key}=...>")
        if any(
            part.strip().lower().startswith(_ELSEWHERE)
            for part in (attrs.get("srcset") or "").split(",")
        ):
            self.external.append(f"<{tag} srcset=...>")
        self.external += [f"<{tag} {key}=...>" for key in attrs if key.startswith("on")]
        if tag == "meta" and (attrs.get("http-equiv") or "").strip().lower() == "refresh":
            self.external.append("<meta http-equiv=refresh>")
        if tag == "link" and attrs.get("href"):
            self.files.append(attrs["href"].strip())
        if "style" in attrs:
            self.css.append(attrs["style"])
        for key in ("src", "poster"):
            if attrs.get(key):
                self.files.append(attrs[key].strip())
        if attrs.get("srcset"):
            self.files += [part.split()[0] for part in attrs["srcset"].split(",") if part.split()]
        if tag in self.STRUCT:
            self.skeleton.append(tag)
        if tag not in self.void:
            marks = {
                "data-open-fact": "open",
                "data-demo-image": "demo",
                "data-sample-text": "sample",
            }
            self.stack.append(next((mark for name, mark in marks.items() if name in attrs), tag))

    def handle_endtag(self, tag):
        if tag == "style":
            self._in_style = False
        if tag in self.void:
            return
        while self.stack:
            if self.stack.pop() in ("open", "demo", "sample", tag):
                break

    def handle_data(self, data):
        if self._in_style:
            self.css.append(data)
            return
        text = " ".join(data.split())
        if not text:
            return
        if "sample" in self.stack:
            self.sample_texts.append(text)
        if "demo" in self.stack:
            self.demo_texts.append(text)
        if "open" in self.stack:
            self.open_texts.append(text)
        elif "title" not in self.stack:
            self.unmarked.append(text)


_RISKY = [
    (
        re.compile(
            r"(€|\bEUR\b|\bCHF\b|\bUSD\b|\$|£)\s?\d|\d\s?(€|\bEUR\b|\bCHF\b|\bUSD\b|\$|£)", re.I
        ),
        "a price",
    ),
    (re.compile(r"\d\s?%"), "a percentage"),
    (re.compile(r"\b(seit|since|gegründet|founded)\s+(19|20)\d{2}\b", re.I), "a founding year"),
    (
        re.compile(
            r"\b\d{1,3}\s+(jahre|years|patienten|patients|kunden|customers|clients)\b", re.I
        ),
        "a count or duration",
    ),
    (
        re.compile(
            r"\b(zertifiziert\w*|certified|accredited|akkreditiert\w*|ausgezeichnet\w*|award[- ]winning|testsieger|garantiert\w*|guaranteed|heilt|heilung|cures?)\b",
            re.I,
        ),
        "a qualification, award or guarantee",
    ),
    (re.compile(r"\b(\+?\d[\d /-]{7,}\d)\b"), "a phone number"),
]


_RISK_TERMS = {
    "a price": "price",
    "a percentage": "percentage",
    "a founding year": "year",
    "a count or duration": "count",
    "a qualification, award or guarantee": "claim",
    "a phone number": "phone",
}


CSS_URL_RE = re.compile(r"""url\(\s*['"]?([^'")]+)""", re.I)
CSS_IMPORT_RE = re.compile(r"""@import\s+['"]([^'"]+)""", re.I)


def _css_addresses(scan) -> list:
    css = re.sub(r"/\*.*?\*/", " ", " ".join(scan.css), flags=re.S)
    return [
        value.strip() for pattern in (CSS_URL_RE, CSS_IMPORT_RE) for value in pattern.findall(css)
    ]


def _references(scan) -> list:
    """Every file a page loads: sources of its elements and of its styles. Inline data and fragments are no files."""
    found = scan.files + _css_addresses(scan)
    return sorted(
        {
            value
            for value in found
            if not value.lower().startswith(("data:", "#", "http:", "https:", "//"))
        }
    )


def page_references(text: str) -> list:
    scan = _Scan()
    scan.feed(text)
    scan.close()
    return _references(scan)


def _asset(root, folder: Path, reference: str):
    """The bytes of `assets/<image>` beside a draft page when they still are what the name says, else None."""
    from . import media  # media builds on this module

    name = reference[len("assets/") :]
    if not reference.startswith("assets/") or not media.FILE_RE.match(name):
        return None
    raw = media.read_image(root, folder / "assets" / name)
    return raw if media.matches_name(name, raw) else None


def _asset_problems(root, folder: Path, text: str) -> list:
    scan = _Scan()
    scan.feed(text)
    scan.close()
    problems, generated = [], False
    for reference in _references(scan):
        if _asset(root, folder, reference) is None:
            line = f"loads '{reference[:60]}', which is no image of the library beside this page (image_assets.py use)"
            problems.append(_point(line, "VARIANT_IMAGE", quote=reference[:60]))
        generated = generated or reference.startswith("assets/ki-")
    if generated and not scan.demo_texts:
        problems.append(
            _point(
                "shows a generated picture without a visible label inside an element with data-demo-image",
                "VARIANT_DEMO",
            )
        )
    return problems


def validate_variant(text: str, brief: dict, free_colours: bool = False) -> dict:
    """Structural checks of one prototype (not a design review, not proof that no claim is invented). Returns {"problems", "skeleton"}."""
    problems = []
    if not text.lstrip().lower().startswith("<!doctype html"):
        problems.append(_point("must start with <!doctype html>", "VARIANT_START"))
    if re.search(r"lorem ipsum|dolor sit amet|consectetur adipiscing", text, re.I):
        problems.append(
            _point(
                "contains placeholder filler text (lorem ipsum); write a real text draft",
                "VARIANT_FILLER",
            )
        )
    scan = _Scan()
    scan.feed(text)
    scan.close()
    if scan.scripts:
        problems.append(_point("contains <script>; prototypes are static", "VARIANT_PROGRAM"))
    scan.external += [
        "a style" for value in _css_addresses(scan) if value.lower().startswith(_ELSEWHERE)
    ]
    if scan.external:
        problems.append(
            _point(
                "references external or script resources ("
                + ", ".join(sorted(set(scan.external)))
                + "); prototypes are self-contained",
                "VARIANT_EXTERNAL",
            )
        )
    language = brief["fields"]["site_language"]["value"].split("-")[0].lower()
    if not scan.lang or scan.lang.split("-")[0].lower() != language:
        problems.append(
            _point(
                f"<html lang> must be the website language '{language}' (found {scan.lang!r})",
                "VARIANT_LANGUAGE",
                language=language,
            )
        )
    primary = brief["fields"]["palette"]["value"]["colors"]["primary"].lower()
    if not free_colours and primary not in " ".join(scan.css).lower():
        problems.append(
            _point(
                f"the confirmed primary colour {primary} is not used in the styles",
                "VARIANT_COLOUR",
                colour=primary,
            )
        )
    for chunk in scan.unmarked:
        for pattern, label in _RISKY:
            if pattern.search(chunk):
                line = f"unmarked {label}: '{chunk[:60]}'. Facts the brief does not state must sit in an element with data-open-fact"
                problems.append(
                    _point(
                        line,
                        "VARIANT_UNMARKED",
                        what=website_messages.term(_RISK_TERMS[label]),
                        quote=chunk[:60],
                    )
                )
    if any(not t.strip() for t in scan.open_texts) or (
        "data-open-fact" in text and not scan.open_texts
    ):
        problems.append(
            _point("a data-open-fact element has no visible text", "VARIANT_EMPTY_FACT")
        )
    if not scan.sample_texts:
        problems.append(
            _point(
                "needs a visible note inside an element with data-sample-text saying that texts are samples",
                "VARIANT_SAMPLE",
            )
        )
    for required in ("h1",):
        if required not in scan.skeleton:
            problems.append(_point("needs exactly one visible h1", "VARIANT_HEADING"))
    if scan.skeleton.count("h1") > 1:
        problems.append(_point("has more than one h1", "VARIANT_HEADING"))
    return {"problems": problems, "skeleton": scan.skeleton, "open_facts": len(scan.open_texts)}


def _distinct(a, b) -> bool:
    return difflib.SequenceMatcher(None, a, b).ratio() <= 0.75


def comparison_page(texts, revision, names, language: str = "en", kinds=()) -> str:
    """The page beside which the drafts are compared; `revision` None means the three directions."""
    code = website_messages.pick_language(language)
    words = website_messages.comparison(texts, language)
    title = words["directions"] if revision is None else words["revision"].format(n=revision)
    cells = "\n".join(
        f'<section><h2>{words["variant"]} {n}</h2><iframe src="{n}.html" title="{words["variant"]} {n}" loading="lazy"></iframe>'
        f'<p><a href="{n}.html">{words["alone"].format(n=n)}</a>'
        + "".join(f' · <a href="{n}.{k}.html">{words["template"]} {k}</a>' for k in kinds)
        + "</p></section>"
        for n in names
    )
    return (
        f'<!doctype html>\n<html lang="{code}"><head><meta charset="utf-8"><title>{words["title"]} {title}</title>'
        "<style>body{font-family:system-ui,sans-serif;margin:1rem}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(24rem,1fr));gap:1rem}"
        f"iframe{{width:100%;height:42rem;border:1px solid #888}}</style></head><body><h1>{words['title']}, {title}</h1>\n<main>\n{cells}\n</main></body></html>\n"
    )


def design_register(texts, root: Path, site: str, revision: int, language: str = "en") -> dict:
    record = _require_writable(root, site)
    document, brief_sha = _require_confirmed_brief(root, site, record)
    folder = revision_dir(root, site, revision)
    _no_links(root, folder)
    if not folder.is_dir():
        raise Failure(
            "DESIGN_REVISION_MISSING",
            path=str(folder),
            detail=f"design/r{revision:03d} does not exist; start it with design-new",
        )
    names = sorted(p.stem for p in folder.glob("*.html") if VARIANT_RE.match(p.stem))
    existing = next((r for r in record["design"]["revisions"] if r["revision"] == revision), None)
    if existing:
        problems = _variant_problems(root, site, existing)
        if problems:
            raise Failure(
                "DESIGN_REVISION_CHANGED",
                value=revision,
                detail="this revision is registered and was changed afterwards; revisions are immutable, make a new one:\n  "
                + "\n  ".join(problems),
            )
        return {
            "state": "unchanged",
            "revision": revision,
            "variants": sorted(existing["variants"]),
        }
    if revision != (
        record["design"]["revisions"][-1]["revision"] + 1 if record["design"]["revisions"] else 1
    ):
        raise Failure("DESIGN_ORDER", value=revision, detail="revisions are registered in order")
    if not names:
        raise Failure(
            "DESIGN_TOO_FEW",
            value=len(names),
            detail="a design revision needs at least one variant (A.html)",
        )
    kinds = _kinds(knowledge_load(root, site))
    scans, problems = {}, []
    for name in names:
        for kind in kinds:
            template = read_bytes(root, folder / f"{name}.{kind}.html")
            if template is None:
                problems.append(
                    _point(
                        f"{name}.{kind}.html is missing: the page plan has pages of this kind",
                        "VARIANT_TEMPLATE",
                        variant=name,
                        kind=kind,
                    )
                )
                continue
            page = template.decode("utf-8", "replace")
            found = validate_variant(page, document)["problems"] + _asset_problems(
                root, folder, page
            )
            problems += [
                _point(f"{name}.{kind}.html: {p}", p.point, variant=name, **p.facts) for p in found
            ]
        raw = read_bytes(root, folder / f"{name}.html")
        if len(raw) > MAX_BYTES:
            problems.append(
                _point(
                    f"{name}.html is larger than {MAX_BYTES} bytes", "VARIANT_SIZE", variant=name
                )
            )
            continue
        page = raw.decode("utf-8", "replace")
        result = validate_variant(page, document)
        scans[name] = result["skeleton"]
        found = result["problems"] + _asset_problems(root, folder, page)
        problems += [_point(f"{name}.html: {p}", p.point, variant=name, **p.facts) for p in found]
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            if a in scans and b in scans and not _distinct(scans[a], scans[b]):
                problems.append(
                    _point(
                        f"variants {a} and {b} have (nearly) the same page structure; a colour change is not a second design direction",
                        "VARIANT_SAME",
                        first=a,
                        second=b,
                    )
                )
    if problems:
        raise Failure(
            "DESIGN_REJECTED",
            points=website_messages.Points(problems),
            detail="the variants are not registered:\n  " + "\n  ".join(problems),
        )
    kept = read_bytes(root, folder / "manifest.json")
    if kept is not None:
        raise Failure(
            "DESIGN_LEFTOVER",
            path=str(folder / "manifest.json"),
            detail=f"design/r{revision:03d}/manifest.json exists but the revision is not registered (an earlier write was interrupted?). It is not overwritten; resolve it by hand.",
        )
    with _tracked() as done:
        write_atomic(
            root,
            folder / "index.html",
            comparison_page(texts, revision, names, language, kinds).encode("utf-8"),
        )
        done.append(folder / "index.html")
        variants = {
            n: {"file": f"{n}.html", "sha256": sha256(read_bytes(root, folder / f"{n}.html"))}
            for n in names
        }
        for n in names if kinds else ():
            variants[n]["templates"] = {
                k: sha256(read_bytes(root, folder / f"{n}.{k}.html")) for k in kinds
            }
        entry = {
            "revision": revision,
            "brief_revision": document["revision"],
            "brief_sha256": brief_sha,
            "variants": variants,
            "comparison_sha256": sha256(read_bytes(root, folder / "index.html")),
        }
        write_atomic(root, folder / "manifest.json", dumps(entry))
        done.append(folder / "manifest.json")
        record["design"]["revisions"].append(entry)
        save_record(root, site, record)
    return {
        "state": "registered",
        "revision": revision,
        "variants": names,
        "comparison": str((folder / "index.html").relative_to(root)),
    }


def design_feedback(root: Path, site: str, text: str) -> dict:
    if not text or not text.strip():
        raise Failure("FEEDBACK_EMPTY", detail="feedback must not be empty")
    record = _require_writable(root, site)
    revisions = record["design"]["revisions"]
    if not revisions:
        raise Failure("DESIGN_NONE", detail="there is no design revision to give feedback on")
    number = revisions[-1]["revision"]
    if _removed(root, site, number):
        raise Failure(
            "DESIGN_REVISION_MISSING",
            path=str(revision_dir(root, site, number)),
            detail="the drafts of this revision were removed",
        )
    path = revision_dir(root, site, number) / "feedback.jsonl"
    old = read_bytes(root, path) or b""
    line = json.dumps({"text": text.strip()}, ensure_ascii=False).encode("utf-8") + b"\n"
    if old.endswith(line):
        return {"state": "unchanged", "revision": number}
    write_atomic(root, path, old + line)
    return {"state": "recorded", "revision": number}


def _page_baseline(record: dict, current):
    """The start page a new approval stands on. Without an earlier page of the flow it is the page as it is now. Otherwise it stays the
    page the flow itself last knew (the result of a finished build, the start page as written by a started one, else its start, else the
    earlier approval): a change the person made in between is then still a change when the build starts, and is not taken over
    silently by the new approval (R32, R33). The other pages of a build are guarded when the build starts (`implement_start`)."""
    impl = record.get("implementation")
    if impl:
        known = (
            impl["result_sha256"]
            if impl["status"] == "done"
            else (impl.get("files") or {}).get("src/pages/index.astro", impl["base_sha256"])
        )
    else:
        previous = record["design"]["approval"]
        known = previous["index_sha256_at_approval"] if previous else None
    return known if known is not None else current


def design_approve(
    context, root: Path, site: str, revision: int, variant: str, statement: str
) -> dict:
    if not statement or not statement.strip():
        raise Failure(
            "STATEMENT_NEEDED",
            detail="an approval needs the person's explicit statement (--statement). 'Variant B pleases me more' is a preference, not an approval of a revision.",
        )
    record = _require_writable(root, site)
    _require_confirmed_brief(root, site, record)
    setup = require_complete(
        context, root, site, "setup is not complete for this site; nothing is approved."
    )
    revisions = record["design"]["revisions"]
    if not revisions or revisions[-1]["revision"] != revision:
        raise Failure(
            "APPROVAL_NOT_LATEST",
            value=revision,
            latest=revisions[-1]["revision"] if revisions else website_messages.term("none"),
            detail=f"revision {revision} is not the latest shown revision ({revisions[-1]['revision'] if revisions else 'none'}); an approval is bound to the revision the person saw.",
        )
    latest = revisions[-1]
    if variant not in latest["variants"]:
        raise Failure(
            "VARIANT_MISSING",
            value=variant,
            revision=revision,
            detail=f"variant {variant} does not exist in revision {revision}",
        )
    if _removed(root, site, revision):
        raise Failure(
            "DESIGN_REVISION_MISSING",
            path=str(revision_dir(root, site, revision)),
            detail="the drafts of this revision were removed",
        )
    problems = _variant_problems(root, site, latest)
    if problems:
        raise Failure(
            "DESIGN_VARIANTS_DIFFER",
            detail="the variants differ from what was registered; nothing is approved:\n  "
            + "\n  ".join(problems),
        )
    confirmed = record["brief"]["confirmed"]
    if latest["brief_sha256"] != confirmed["sha256"]:
        raise Failure(
            "BRIEF_NEWER_THAN_DESIGN",
            detail="the brief changed since these variants were made; make a new revision first.",
        )
    approval = {
        "revision": revision,
        "variant": variant,
        "variant_sha256": latest["variants"][variant]["sha256"],
        "brief_sha256": confirmed["sha256"],
        "statement": statement.strip(),
        "index_sha256_at_approval": _page_baseline(record, _index_sha(root, setup["component"])),
    }
    current = record["design"]["approval"]
    if current and all(
        current.get(k) == approval[k]
        for k in ("revision", "variant", "variant_sha256", "brief_sha256")
    ):
        return {"state": "unchanged", "revision": revision, "variant": variant}
    record["design"]["approval"] = approval
    save_record(root, site, record)
    return {"state": "approved", "revision": revision, "variant": variant}


def _valid_approval(context, root, site, record):
    derived_result = {"setup": setup_state(context, root, site), "problems": [], "stale": []}
    brief_state = _derive_brief(root, site, record, derived_result)
    design_state = _derive_design(root, site, record, brief_state, derived_result)
    if design_state.get("state") != "approved":
        raise Failure(
            "APPROVAL_INVALID",
            detail="there is no valid design approval (none given, or it is stale: "
            + design_state.get("approval", {}).get(
                "reason", design_state.get("reason", "not approved")
            )
            + ")",
        )
    return record["design"]["approval"], derived_result["setup"]["component"]


def _publish_images(root: Path, component: dict, approval: dict, site: str) -> list:
    """Copy the pictures of the approved page into the website. Only new files: a different file of that name stops."""
    from . import media

    folder = revision_dir(root, site, approval["revision"])
    references = set()
    for path in [
        folder / f"{approval['variant']}.html",
        *sorted(folder.glob(f"{approval['variant']}.*.html")),
    ]:
        references.update(page_references(read_bytes(root, path).decode("utf-8", "replace")))
    plan = []
    for reference in sorted(references):
        raw = _asset(root, folder, reference)
        if raw is None:
            raise Failure(
                "DESIGN_VARIANTS_DIFFER",
                detail=f"the image {reference} of the approved page is missing or changed",
            )
        name = reference[len("assets/") :]
        target_path = Path(root) / component["path"] / "public" / "design" / name
        kept = media.read_image(root, target_path)
        if kept is not None and kept != raw:
            raise Failure(
                "IMAGE_TAKEN",
                path=str(target_path),
                detail=f"{target_path} holds something else and is not overwritten",
            )
        plan.append((name, target_path, raw, kept))
        if name.startswith("font-"):  # a font travels with its licence
            licence = media.read_image(root, folder / "assets" / media.licence_name(name))
            if licence is None:
                raise Failure(
                    "DESIGN_VARIANTS_DIFFER", detail=f"the licence of the font {name} is missing"
                )
            beside = target_path.with_name(media.licence_name(name))
            present = media.read_image(root, beside)
            if present is not None and present != licence:
                raise Failure(
                    "IMAGE_TAKEN",
                    path=str(beside),
                    detail=f"{beside} holds something else and is not overwritten",
                )
            plan.append((beside.name, beside, licence, present))
    with _tracked() as done:
        for _, target_path, raw, kept in plan:
            if kept is None:
                write_atomic(root, target_path, raw)
                done.append(target_path)
    return [f"/design/{name}" for name, *_ in plan if not name.endswith(".txt")]


def implement_start(context, root: Path, site: str, accept_current_page: bool = False) -> dict:
    """Start (or resume) writing the approved design: records what every writable file of the site is now."""
    from . import building

    record = _require_writable(root, site)
    approval, component = _valid_approval(context, root, site, record)
    current = _index_sha(root, component)
    impl = record["implementation"]
    folder = revision_dir(root, site, approval["revision"])
    variant = record["design"]["revisions"][approval["revision"] - 1]["variants"][
        approval["variant"]
    ]
    plan = knowledge_load(root, site).get("plan")

    def told(state, **more):
        images = _publish_images(root, component, approval, site)
        templates = {
            kind: str((folder / f"{approval['variant']}.{kind}.html").relative_to(root))
            for kind in sorted(variant.get("templates", {}))
        }
        return dict(
            {
                "state": state,
                "images": images,
                "variant_file": str((folder / f"{approval['variant']}.html").relative_to(root)),
                "templates": templates,
                "plan": plan,
                "existing": sorted(building.snapshot(root, component)),
            },
            **more,
        )

    same = (
        impl
        and impl["approval_revision"] == approval["revision"]
        and impl["variant_sha256"] == approval["variant_sha256"]
    )
    if same and impl["status"] == "done":
        if (
            _derive_implementation(
                root,
                site,
                record,
                {"state": "approved"},
                {"setup": {"component": component}, "stale": []},
            )["state"]
            == "done"
        ):
            return {
                "state": "already-implemented",
                "revision": approval["revision"],
                "variant": approval["variant"],
            }
        if not accept_current_page:
            raise Failure(
                "PAGE_CHANGED",
                stopped=True,
                path=str(root / component["path"] / EDIT_FILE),
                detail="the approved design was implemented, but a written file was changed afterwards. "
                "Nothing is overwritten; the person decides whether the current files or the approved design win.",
            )
    elif same and impl["status"] == "started" and "base_files" in impl and not accept_current_page:
        return told("resumed")
    elif not same and current != approval["index_sha256_at_approval"] and not accept_current_page:
        raise Failure(
            "PAGE_CHANGED",
            stopped=True,
            path=str(root / component["path"] / EDIT_FILE),
            detail="src/pages/index.astro was changed after the approval (by the person or another tool). It is not overwritten. "
            "Show the person the difference; continue with --accept-current-page only after they agree.",
        )
    elif not same and impl and impl.get("files") and not accept_current_page:
        written = impl[
            "files"
        ]  # a page the flow wrote earlier and the person changed since is not taken over as the new starting point
        differs = sorted(
            name
            for name, sha in building.current(root, component, written).items()
            if sha != written[name]
        )
        if differs:
            raise Failure(
                "PAGE_CHANGED",
                stopped=True,
                path=str(root / component["path"] / differs[0]),
                detail=f"{differs[0]} was changed after the flow wrote it (by the person or another tool). It is not overwritten. "
                "Show the person the difference; continue with --accept-current-page only after they agree.",
            )
    result = told("started")  # the pictures are copied before anything is recorded
    record["implementation"] = {
        "status": "started",
        "approval_revision": approval["revision"],
        "variant": approval["variant"],
        "variant_sha256": approval["variant_sha256"],
        "base_sha256": current,
        "result_sha256": None,
        "base_files": building.snapshot(root, component),
    }
    record["checks"] = None
    save_record(root, site, record)
    return result


EDIT_FILE = "src/pages/index.astro"


def record_checks(
    context, root: Path, site: str, visual: str = "open", visual_note: str = ""
) -> dict:
    """technical: from `implement-check`, bound to the written files. visual: reported by the person/agent."""
    record = _require_writable(root, site)
    derived = derive(context, root, site)
    if derived["implementation"].get("state") != "done":
        raise Failure(
            "IMPLEMENTATION_NOT_DONE",
            detail="the implementation is not recorded as done; checks are not recorded",
        )
    impl = record["implementation"]
    current = _built_sha(root, derived["setup"]["component"], impl)
    checked = impl.get("checked")
    technical = checked["state"] if checked and checked["files"] == current else "open"
    if visual not in ("open", "passed", "failed"):
        raise Failure("VISUAL_VALUE", value=visual, detail="visual must be open, passed or failed")
    if visual == "passed" and not visual_note.strip():
        raise Failure(
            "VISUAL_NEEDS_NOTE",
            detail="a passed visual check needs a note of what was looked at (--visual-note)",
        )
    record["checks"] = {
        "for_sha256": current,
        "technical": technical,
        "visual": visual,
        "visual_note": visual_note.strip(),
    }
    save_record(root, site, record)
    return {"state": "recorded", "technical": technical, "visual": visual}
