#!/usr/bin/env python3
"""Generate or validate the committed host metadata of this plugin. Never publishes or installs."""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/_shared/scripts"))
import messages_base

ROOT = Path(__file__).resolve().parents[1]


class Failure(messages_base.Failure, ValueError):
    """A failure with a message code; still a ValueError for callers that catch one."""


CONFIG_KEY = "io.draftmode.distribution"


def strict_json(text, path):
    """Reject ambiguous or non-round-trippable JSON before planning writes."""

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise Failure("FILE_AMBIGUOUS", path=str(path))
            result[key] = value
        return result

    def invalid_constant(value):
        raise Failure("FILE_AMBIGUOUS", path=str(path))

    def finite_number(value):
        import math
        from decimal import Decimal

        number = float(value)
        if not math.isfinite(number):
            raise Failure("FILE_AMBIGUOUS", path=str(path))
        if Decimal(value) != Decimal(str(number)):
            raise Failure("FILE_AMBIGUOUS", path=str(path))
        return number

    return json.loads(
        text, object_pairs_hook=unique, parse_constant=invalid_constant, parse_float=finite_number
    )


def read_file(path):
    if path.is_symlink() or not path.is_file():
        raise Failure("SOURCE_NOT_REGULAR", path=str(path))
    return path.read_bytes()


def source_path(root, relative):
    if (
        not isinstance(relative, str)
        or not relative
        or Path(relative).is_absolute()
        or ".." in Path(relative).parts
    ):
        raise Failure("SOURCE_PATH_UNSAFE", path=str(relative))
    path = root
    for part in Path(relative).parts:
        path /= part
        if path.is_symlink():
            raise Failure("SOURCE_PATH_UNSAFE", path=str(relative))
    return path


def distribution(manifest, root):
    """The distribution configuration. Another `*.distribution` key is an unsupported format, never ignored."""
    extensions = manifest.get("extensions", {})
    other = sorted(key for key in extensions if key.endswith(".distribution") and key != CONFIG_KEY)
    if other:
        raise Failure(
            "DISTRIBUTION_KEY_UNSUPPORTED", path=str(root / "plugin.json"), key=", ".join(other)
        )
    return extensions.get(CONFIG_KEY, {})


def configuration(root=None):
    root = Path(root) if root is not None else ROOT
    manifest = strict_json(read_file(root / "plugin.json"), root / "plugin.json")
    if not isinstance(manifest, dict):
        raise Failure("FILE_FORMAT_UNSUPPORTED", path=str(root / "plugin.json"))
    name = manifest.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise Failure("PLUGIN_NAME_INVALID", path=str(root / "plugin.json"))
    if "version" in manifest:
        raise Failure("PLUGIN_VERSION_PINNED", path=str(root / "plugin.json"))
    if not isinstance(manifest.get("description"), str) or not manifest["description"].strip():
        raise Failure("PLUGIN_DESCRIPTION_MISSING", path=str(root / "plugin.json"))
    if not isinstance(manifest.get("extensions", {}), dict):
        raise Failure("FILE_FORMAT_UNSUPPORTED", path=str(root / "plugin.json"))
    config = distribution(manifest, root)
    if not isinstance(config, dict) or set(config) - {"skillRoot", "files", "catalogs"}:
        raise Failure("FILE_FORMAT_UNSUPPORTED", path=str(root / "plugin.json"))
    if not isinstance(config.get("catalogs", True), bool):
        raise Failure("FILE_FORMAT_UNSUPPORTED", path=str(root / "plugin.json"))
    skill_root = config.get("skillRoot", "skills")
    if skill_root != "skills":
        raise Failure("FILE_FORMAT_UNSUPPORTED", path=str(root / "plugin.json"))
    if config.get("catalogs", False):
        raise Failure("PLUGIN_OWNS_CATALOG", path=str(root / "plugin.json"))
    for obsolete in (
        ".claude/skills",
        ".agents/skills",
        "marketplace.json",
        ".claude-plugin/marketplace.json",
        ".agents/plugins/marketplace.json",
        ".codex-plugin/marketplace.json",
    ):
        if (root / obsolete).exists() or (root / obsolete).is_symlink():
            raise Failure("PLUGIN_LAYOUT_OBSOLETE", path=str(root / obsolete))
    source = source_path(root, skill_root)
    if not source.is_dir() or not list(source.glob("*/SKILL.md")):
        raise Failure("PLUGIN_SKILLS_MISSING", path=str(source))
    market = name
    if "marketplace" in config:
        raise Failure("FILE_FORMAT_UNSUPPORTED", path=str(root / "plugin.json"))
    if not isinstance(market, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", market):
        raise Failure("PLUGIN_NAME_INVALID", path=str(root / "plugin.json"))
    extra = config.get("files", {})
    if not isinstance(extra, dict):
        raise Failure("FILE_FORMAT_UNSUPPORTED", path=str(root / "plugin.json"))
    for destination, origin in extra.items():
        if (
            not isinstance(destination, str)
            or not destination
            or Path(destination).is_absolute()
            or any(part in (".", "..") or part.startswith(".") for part in destination.split("/"))
            or destination == "plugin.json"
        ):
            raise Failure("DISTRIBUTION_ENTRY_FORBIDDEN", path=str(destination))
        if isinstance(origin, str) and (
            any(part.startswith(".env") for part in Path(origin).parts)
            or Path(origin).suffix in (".pem", ".key")
        ):
            raise Failure("DISTRIBUTION_ENTRY_FORBIDDEN", path=str(origin))
        for mapped in (destination, origin):
            if isinstance(mapped, str) and (
                set(Path(mapped).parts)
                & {
                    ".git",
                    ".local",
                    ".tmp",
                    "dist",
                    ".idea",
                    ".venv",
                    "node_modules",
                    "__pycache__",
                    ".DS_Store",
                }
                or Path(mapped).suffix in (".pyc", ".pyo", ".pyd")
            ):
                raise Failure("DISTRIBUTION_ENTRY_FORBIDDEN", path=mapped)
        if not source_path(root, origin).is_file():
            raise Failure("DISTRIBUTION_SOURCE_MISSING", path=str(origin))
    return manifest, source, market, extra


def repository_files(manifest=None):
    """Derive committed host metadata from the portable identity; no version pins."""
    manifest = manifest or configuration()[0]
    if "version" in manifest:
        raise Failure("PLUGIN_VERSION_PINNED", path=str(ROOT / "plugin.json"))
    manifest["name"]
    config = distribution(manifest, ROOT)
    if "marketplace" in config:
        raise Failure("FILE_FORMAT_UNSUPPORTED", path=str(ROOT / "plugin.json"))
    manifest.get("extensions", {}).get("com.openai", {}).get("interface", {})
    claude = {
        key: manifest[key]
        for key in (
            "name",
            "description",
            "author",
            "homepage",
            "repository",
            "license",
            "keywords",
        )
        if key in manifest
    }
    display_name = (
        manifest.get("extensions", {}).get("com.openai", {}).get("interface", {}).get("displayName")
    )
    if display_name:
        claude["displayName"] = display_name
    if config.get("catalogs", False):
        raise Failure("PLUGIN_OWNS_CATALOG", path=str(ROOT / "plugin.json"))
    return {".claude-plugin/plugin.json": claude}


def repository_metadata(check=False):
    expected = repository_files()
    for relative in (".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json"):
        if (ROOT / relative).exists():
            raise Failure("PLUGIN_OWNS_CATALOG", path=str(ROOT / relative))
    targets = {relative: source_path(ROOT, relative) for relative in expected}
    drift = []
    for relative, data in expected.items():
        path = targets[relative]
        if not path.is_file() or strict_json(read_file(path), path) != data:
            drift.append(relative)
    if check and drift:
        raise Failure("METADATA_STALE", files=", ".join(drift))
    if not check:
        for relative in drift:
            path = targets[relative]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(expected[relative], ensure_ascii=False, indent=2) + "\n")
    return {"valid": True, "files": list(expected), "updated": [] if check else drift}


def main(argv, out, err):
    """The command frame prints a failure as its finished message; this tool is no skill, so the message names no call."""

    def configure(parser):
        parser.add_argument("command", choices=("check", "sync"))

    def body(args, language, out):
        out.write(json.dumps(repository_metadata(check=args.command == "check"), indent=2) + "\n")

    skill = next((word for word in argv if word in ("check", "sync")), "sync")
    return messages_base.run(
        skill,
        argv,
        None,
        out,
        err,
        configure,
        body,
        messages_base.Texts(ROOT / "skills/_shared/messages"),
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], sys.stdout, sys.stderr))
