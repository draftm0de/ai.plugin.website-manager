"""Read and check .project/specs/website.json against the plugin's own schema (shared by preview, review and edit)."""

import json
from pathlib import Path

from messages_base import Failure

from . import schema as schemalib

SPECS = Path(".project") / "specs"
FILE = "website.json"
SCHEMA = "website.schema.json"


def load(file: Path):
    try:
        return json.loads(file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise Failure("FILE_NOT_JSON", path=str(file), more=str(error)) from None


def plugin_schema(context) -> dict:
    """The binding manifest contract: the plugin's own schema, never the copy a project happens to carry."""
    if not context.schema.is_file():
        raise Failure("PLUGIN_INCOMPLETE", path=str(context.schema))
    return load(context.schema)


def consistency_problems(root: Path, component: dict) -> dict:
    """Version 2: manifest `domain` vs. the domain-dependent configuration (see site_common/consistency.py).
    Returns {"conflicts": [...], "unverifiable": [...]}; only reports, never repairs."""
    from . import consistency

    return consistency.check(root, component)


def require_consistent(root: Path, component: dict) -> list:
    """Stop with concrete conflicts before any change, build or process; returns the unverifiable notes for the caller to report."""
    found = consistency_problems(root, component)
    if found["conflicts"]:
        raise contradictions(root, component, found["conflicts"])
    return found["unverifiable"]


def contradiction(root: Path, component: dict, conflict) -> Failure:
    """The failure of one contradiction between the manifest `domain` and a configuration file of the site."""
    path = str(Path(root) / component["path"] / conflict.file)
    facts = {"site": component["name"], "path": path, "have": conflict.have, "want": conflict.want}
    if conflict.have is None:
        return Failure("SITE_ADDRESS_MISSING", **facts)
    if conflict.want is None:
        return Failure("SITE_ADDRESS_UNEXPECTED", **facts)
    return Failure("SITE_ADDRESS_DIFFERS", **facts)


def contradictions(root: Path, component: dict, conflicts: list) -> Failure:
    """The failure of the first contradiction; all of them stay in `detail` when there are several."""
    failure = contradiction(root, component, conflicts[0])
    if len(conflicts) > 1:
        failure.facts["more"] = "\n".join(conflicts)
    return failure


def invalid(file: Path, errors: list) -> Failure:
    """The failure of a manifest with violations: it names the most telling one (a removed type first)."""
    order = ("type", "unknown", "version", "missing", "taken", "value")
    first = min(errors, key=lambda e: order.index(getattr(e, "kind", "value")))
    kind, facts = (
        getattr(first, "kind", "value"),
        {
            "path": str(file),
            "name": getattr(first, "name", None),
            "value": getattr(first, "value", None),
            "detail": "\n".join(errors),
        },
    )
    if len(errors) > 1:  # the message names one of them
        facts["more"] = facts["detail"]
    if kind == "type":
        return Failure("SITE_LIST_KIND", **facts)
    if kind == "unknown":
        return Failure("SITE_LIST_UNKNOWN_SETTING", **facts)
    if kind == "version":
        return Failure("SITE_LIST_VERSION", **facts)
    if kind == "missing":
        return Failure("SITE_LIST_MISSING_SETTING", **facts)
    if kind == "taken":
        return Failure("SITE_LIST_TAKEN", **facts)
    return Failure("SITE_LIST_BAD_VALUE", **facts)


def project_schema_copy(file: Path):
    """The project's schema copy must exist and be a JSON object; it is never used to relax the plugin contract."""
    if not file.is_file():
        raise Failure("SCHEMA_COPY_MISSING", path=str(file))
    if not isinstance(load(file), dict):
        raise Failure("FILE_WRONG_CONTENT", path=str(file))


def problems(context, data, project_schema_file: Path) -> list:
    """Errors against the plugin schema (binding). The project's schema copy only has to exist and be valid JSON."""
    project_schema_copy(project_schema_file)
    errors = schemalib.validate(data, plugin_schema(context))
    if (
        not errors and type(data["version"]) is not int
    ):  # 2.0 equals 2 in Python; the manifest version is the integer 2
        errors.append(
            schemalib.Problem(
                "$.version: must be the integer 2 (not a float or boolean)", "version", "version"
            )
        )
    if errors:
        return errors
    names, ports, keys, domains = set(), {}, {}, {}
    for index, c in enumerate(data["components"]):
        where = f"$.components[{index}]"
        if c["name"] in names:
            errors.append(
                schemalib.Problem(
                    f"{where}: duplicate name '{c['name']}'", "taken", "name", c["name"]
                )
            )
        names.add(c["name"])
        if "port" in c:
            if c["port"] in ports:
                errors.append(
                    schemalib.Problem(
                        f"{where}: port {c['port']} already used by '{ports[c['port']]}'",
                        "taken",
                        "port",
                        c["port"],
                    )
                )
            ports[c["port"]] = c["name"]
        if "domain" in c:
            owner = domains.setdefault(c["domain"], c["name"])
            if owner != c["name"]:
                errors.append(
                    schemalib.Problem(
                        f"{where}: domain '{c['domain']}' already belongs to '{owner}'",
                        "taken",
                        "domain",
                        c["domain"],
                    )
                )
        for key in [c["name"], *c.get("aliases", [])]:
            owner = keys.setdefault(key.lower(), c["name"])
            if owner != c["name"]:
                errors.append(
                    schemalib.Problem(
                        f"{where}: '{key}' is already a name or alias of '{owner}'",
                        "taken",
                        "name",
                        key,
                    )
                )
    return errors
