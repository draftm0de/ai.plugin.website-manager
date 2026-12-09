"""Read and check .project/specs/website.json (setup variant of the shared manifest module: adds the file locations,
validates the type against types.json and derives effective ports). Constants come from `site_common`, the schema location from the context."""

import json
from pathlib import Path

from messages_base import Failure
from site_common import manifest as shared
from site_common import schema as schemalib
from site_common.sites import BASE_PORT

SPECS, FILE, SCHEMA = shared.SPECS, shared.FILE, shared.SCHEMA


def files(root: Path) -> tuple:
    return root / SPECS / FILE, root / SPECS / SCHEMA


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


def project_schema_copy(file: Path):
    """The project's schema copy must exist and be a JSON object; it is never used to relax the plugin contract."""
    if not file.is_file():
        raise Failure("SCHEMA_COPY_MISSING", path=str(file))
    if not isinstance(load(file), dict):
        raise Failure("FILE_WRONG_CONTENT", path=str(file))


def problems(context, data, schema_file, type_names=None) -> list:
    """Errors against the plugin schema (binding) plus the rules a schema cannot express. schema_file is the project's schema path
    (only checked to exist and be valid JSON) or the already loaded plugin schema dict."""
    if isinstance(schema_file, dict):  # planning: the plugin schema itself
        schema = schema_file
    else:  # a project schema path: the plugin schema stays the binding contract
        project_schema_copy(schema_file)
        schema = plugin_schema(context)
    errors = schemalib.validate(data, schema)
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
    seen_domains = {}
    seen_names, seen_ports, keys = set(), {}, {}
    for index, c in enumerate(data["components"]):
        where = f"$.components[{index}]"
        if c["name"] in seen_names:
            errors.append(
                schemalib.Problem(
                    f"{where}: duplicate name '{c['name']}'", "taken", "name", c["name"]
                )
            )
        seen_names.add(c["name"])
        if "port" in c:
            if c["port"] in seen_ports:
                errors.append(
                    schemalib.Problem(
                        f"{where}: port {c['port']} already used by '{seen_ports[c['port']]}'",
                        "taken",
                        "port",
                        c["port"],
                    )
                )
            seen_ports[c["port"]] = c["name"]
        if type_names is not None and c["type"] not in type_names:
            errors.append(
                schemalib.Problem(
                    f"{where}: unsupported type '{c['type']}' (supported: {', '.join(sorted(type_names))})",
                    "type",
                    "type",
                    c["type"],
                )
            )
        if "domain" in c:
            owner = seen_domains.setdefault(c["domain"], c["name"])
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


def effective_ports(components) -> list:
    """Ports the resolver really uses: the explicit one, else BASE_PORT + index (same rule as site_common.sites.load)."""
    return [c.get("port", BASE_PORT + index) for index, c in enumerate(components)]


def next_port(components) -> int:
    """Automatic port for a new component: BASE_PORT in an empty project, else the highest effective port + 1.
    Never collides with an effective port; stops instead of leaving the valid range."""
    ports = effective_ports(components)
    port = max(ports) + 1 if ports else BASE_PORT
    if port > 65535:
        raise Failure("PORT_EXHAUSTED", value=max(ports))
    return port
