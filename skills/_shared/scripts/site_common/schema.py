"""Validator for the JSON Schema subset used by website.schema.json.

Supported keywords: type, const, enum, pattern, minLength, minimum, maximum,
uniqueItems, required, properties, additionalProperties (false), items, $ref (#/$defs/...).
An unknown keyword in the schema is an error, so the schema cannot silently stop being checked.
"""

import re

from messages_base import Failure


class Problem(str):
    """One violation: the technical line plus what kind it is (type, unknown, version, missing, taken, value), the name of
    the setting and the offending value, so that a message can say it in plain words."""

    def __new__(cls, text, kind="value", name=None, value=None):
        self = super().__new__(cls, text)
        self.kind, self.name, self.value = kind, name, value
        return self


def _name(path: str) -> str:
    return re.sub(r"\[\d+\]$", "", path).rsplit(".", 1)[-1]


KNOWN = {
    "$schema",
    "$defs",
    "$ref",
    "title",
    "type",
    "const",
    "enum",
    "pattern",
    "minLength",
    "minimum",
    "maximum",
    "uniqueItems",
    "required",
    "properties",
    "additionalProperties",
    "items",
}


def _type_ok(value, name):
    if name == "object":
        return isinstance(value, dict)
    if name == "array":
        return isinstance(value, list)
    if name == "string":
        return isinstance(value, str)
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    raise Failure("PLUGIN_RULES_UNSUPPORTED", detail=f"unsupported type '{name}' in schema")


def validate(instance, schema, root=None, path="$") -> list:
    root = root or schema
    unknown = set(schema) - KNOWN
    if unknown:
        raise Failure(
            "PLUGIN_RULES_UNSUPPORTED",
            detail=f"unsupported schema keywords at {path}: {sorted(unknown)}",
        )
    if "$ref" in schema:
        node = root
        for part in schema["$ref"].removeprefix("#/").split("/"):
            node = node[part]
        return validate(instance, node, root, path)
    errors = []
    if "type" in schema and not _type_ok(instance, schema["type"]):
        return [Problem(f"{path}: expected {schema['type']}", "value", _name(path), instance)]
    if "const" in schema and instance != schema["const"]:
        kind = "version" if _name(path) == "version" else "value"
        errors.append(Problem(f"{path}: must be {schema['const']!r}", kind, _name(path), instance))
    if "enum" in schema and instance not in schema["enum"]:
        kind = "type" if _name(path) == "type" else "value"
        errors.append(
            Problem(f"{path}: must be one of {schema['enum']}", kind, _name(path), instance)
        )
    if isinstance(instance, str):
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errors.append(
                Problem(
                    f"{path}: '{instance}' does not match {schema['pattern']}",
                    "value",
                    _name(path),
                    instance,
                )
            )
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(Problem(f"{path}: must not be empty", "value", _name(path), instance))
    if isinstance(instance, int) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(
                Problem(
                    f"{path}: {instance} is below {schema['minimum']}",
                    "value",
                    _name(path),
                    instance,
                )
            )
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(
                Problem(
                    f"{path}: {instance} is above {schema['maximum']}",
                    "value",
                    _name(path),
                    instance,
                )
            )
    if isinstance(instance, list):
        if schema.get("uniqueItems") and len({repr(i) for i in instance}) != len(instance):
            errors.append(Problem(f"{path}: items must be unique", "value", _name(path)))
        if "items" in schema:
            for index, item in enumerate(instance):
                errors += validate(item, schema["items"], root, f"{path}[{index}]")
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(Problem(f"{path}: missing '{key}'", "missing", key))
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in props:
                    errors.append(Problem(f"{path}: unknown property '{key}'", "unknown", key))
        for key, sub in props.items():
            if key in instance:
                errors += validate(instance[key], sub, root, f"{path}.{key}")
    return errors
