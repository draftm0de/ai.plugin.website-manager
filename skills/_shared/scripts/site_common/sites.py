"""Load the manifest and resolve which site is meant. Deterministic, no guessing."""

import json
from pathlib import Path

from messages_base import Failure

from . import manifest
from .errors import Ask
from .project_layout import require_current_layout

MANIFEST = manifest.SPECS / manifest.FILE
BASE_PORT = 4321


def load(context, root: Path) -> list:
    require_current_layout(root)
    file = root / MANIFEST
    if not file.is_file():
        raise Failure("SITE_LIST_MISSING", path=str(file))
    data = manifest.load(file)
    errors = manifest.problems(context, data, root / manifest.SPECS / manifest.SCHEMA)
    if errors:
        raise manifest.invalid(file, errors)
    components = data["components"]
    if not components:
        raise Failure("SITE_LIST_EMPTY", path=str(file))
    for index, component in enumerate(components):
        component.setdefault("title", component["name"])
        component.setdefault("aliases", [])
        component.setdefault("port", BASE_PORT + index)
    return components


def _keys(component: dict) -> list:
    path_name = Path(component["path"]).name
    return [
        str(k).lower()
        for k in [
            component["name"],
            path_name,
            component.get("domain"),
            component["title"],
            *component["aliases"],
        ]
        if k
    ]


def _match(components: list, query: str) -> list:
    q = query.strip().lower()
    return [
        c for c in components if q in _keys(c)
    ]  # a whole name only: a website is never guessed (R6)


def _label(component: dict) -> dict:
    return {"name": component["name"], "title": component["title"], "path": component["path"]}


def resolve(components: list, root: Path, query=None, cwd=None, last=None) -> dict:
    """Order: explicit query, working directory, single site, last used (needs confirmation), else ask."""
    if query:
        found = _match(components, query)
        if len(found) == 1:
            return {"component": found[0], "reason": "named", "confirm": False}
        if not found:
            raise Failure(
                "SITE_UNKNOWN", query=query, sites=", ".join(c["name"] for c in components)
            )
        raise Ask("SITE_AMBIGUOUS", [_label(c) for c in found], query=query)  # caught here
    if cwd:
        here = Path(cwd).resolve()
        for c in components:
            site = (root / c["path"]).resolve()
            if here == site or site in here.parents:
                return {"component": c, "reason": "working directory", "confirm": False}
    if len(components) == 1:
        return {"component": components[0], "reason": "only site", "confirm": False}
    if last:
        found = [c for c in components if c["name"] == last]
        if found:
            return {
                "component": found[0],
                "reason": "last used in this conversation",
                "confirm": True,
            }
    raise Ask("SITE_WHICH", [_label(c) for c in components])  # caught here


def as_json(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False)
