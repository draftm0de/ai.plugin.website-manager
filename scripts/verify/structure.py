#!/usr/bin/env python3
"""Structure check: manifests, catalogs, skill entry points and the local development mapping. Read-only.
Usage: python3 -B scripts/verify/structure.py --source <repository>. Managed by the plugin manager: do not edit."""

import json
import re
import sys
from pathlib import Path

from common import (
    NAME,
    Problems,
    failure,
    findings,
    kind_of,
    read,
    run_command,
    safe,
    skeleton_marker,
)

MARKETPLACE_FILES = ".claude-plugin/marketplace.json, .agents/plugins/marketplace.json"  # the host catalogs written from marketplace.json


def plugin(root):
    manifest = read(root, "plugin.json")
    file = str(root / "plugin.json")
    name = manifest.get("name")
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise failure("PLUGIN_NAME_INVALID", path=file)
    if "version" in manifest:
        raise failure("PLUGIN_VERSION_PINNED", path=file)
    if not isinstance(manifest.get("description"), str) or not manifest["description"].strip():
        raise failure("PLUGIN_DESCRIPTION_MISSING", path=file)
    extensions = manifest.get("extensions", {})
    other = sorted(
        key
        for key in extensions
        if key.endswith(".distribution") and key != "io.draftmode.distribution"
    )
    if other:
        raise failure("DISTRIBUTION_KEY_UNSUPPORTED", path=file, key=", ".join(other))
    distribution = extensions.get("io.draftmode.distribution", {})
    if (
        not isinstance(distribution, dict)
        or set(distribution) - {"skillRoot", "files", "catalogs"}
        or not isinstance(distribution.get("catalogs", False), bool)
    ):
        raise failure("FILE_FORMAT_UNSUPPORTED", path=file)
    if distribution.get("skillRoot", "skills") != "skills":
        raise failure("FILE_FORMAT_UNSUPPORTED", path=file)
    if distribution.get("catalogs", False):
        raise failure("PLUGIN_OWNS_CATALOG", path=file)
    for relative in (".claude/skills", ".agents/skills"):
        if (root / relative).exists() or (root / relative).is_symlink():
            raise failure("PLUGIN_LAYOUT_OBSOLETE", path=str(root / relative))
    extra = distribution.get("files", {})
    if not isinstance(extra, dict):
        raise failure("FILE_FORMAT_UNSUPPORTED", path=file)
    for destination, origin in extra.items():
        if (
            not isinstance(destination, str)
            or not destination
            or Path(destination).is_absolute()
            or any(part in (".", "..") or part.startswith(".") for part in destination.split("/"))
            or destination == "plugin.json"
        ):
            raise failure("DISTRIBUTION_ENTRY_FORBIDDEN", path=str(destination))
        if isinstance(origin, str) and (
            any(part.startswith(".env") for part in Path(origin).parts)
            or Path(origin).suffix in (".pem", ".key")
        ):
            raise failure("DISTRIBUTION_ENTRY_FORBIDDEN", path=str(origin))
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
                raise failure("DISTRIBUTION_ENTRY_FORBIDDEN", path=mapped)
        if not safe(root, origin).is_file():
            raise failure("DISTRIBUTION_SOURCE_MISSING", path=str(origin))
    repository = manifest.get("repository", "")
    if not isinstance(repository, str) or not re.fullmatch(
        r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:\.git)?", repository
    ):
        raise failure("PLUGIN_REPOSITORY_INVALID", path=file)
    skills = safe(root, "skills")
    entries = list(skills.glob("*/SKILL.md"))
    if not entries:
        raise failure("PLUGIN_SKILLS_MISSING", path=str(root / "skills"))
    skeleton = False
    for entry in entries:
        entry = safe(root, str(entry.relative_to(root)))
        text = entry.read_text()
        skeleton = skeleton or skeleton_marker(text) is not None
        front = text.split("---", 2)
        if (
            not text.startswith("---\n")
            or len(front) < 3
            or not all(
                re.search("^" + field + r":\s*\S", front[1], re.M)
                for field in ("name", "description")
            )
        ):
            raise failure("SKILL_FRONTMATTER_MISSING", path=str(entry))
    host = manifest.get("extensions", {}).get("com.openai", {})
    interface = host.get("interface", {})
    for relative in [
        host.get("onboardingSkill"),
        interface.get("logo"),
        interface.get("composerIcon"),
    ]:
        if relative and not safe(root, relative).is_file():
            raise failure("PAYLOAD_ASSET_MISSING", name=relative, path=file)
    if not (root / ".claude-plugin/plugin.json").is_file():
        raise failure("METADATA_STALE", files=".claude-plugin/plugin.json")
    claude = read(root, ".claude-plugin/plugin.json")
    expected = {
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
    expected_claude = dict(expected)
    if interface.get("displayName"):
        expected_claude["displayName"] = interface["displayName"]
    if claude != expected_claude:
        raise failure("METADATA_STALE", files=".claude-plugin/plugin.json")
    codex_path = safe(root, ".codex-plugin/plugin.json")
    if codex_path.exists():
        if read(root, ".codex-plugin/plugin.json") != dict(
            expected, interface=interface, skills="./skills/"
        ):
            raise failure("METADATA_STALE", files=".codex-plugin/plugin.json")
    for relative in (
        "marketplace.json",
        ".claude-plugin/marketplace.json",
        ".agents/plugins/marketplace.json",
        ".codex-plugin/marketplace.json",
    ):
        if (root / relative).exists() or (root / relative).is_symlink():
            raise failure("PLUGIN_OWNS_CATALOG", path=str(root / relative))
    return {
        "name": name,
        "skills": len(entries),
        "valid": True,
        "implementation_status": "skeleton" if skeleton else "not_assessed",
    }


def marketplace(root):
    config = read(root, "marketplace.json")
    file = str(root / "marketplace.json")
    if "version" in config:
        raise failure("MARKETPLACE_VERSION_PINNED", path=file)
    name = config.get("name")
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise failure("MARKETPLACE_NAME_INVALID", path=file)
    for relative in (".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json"):
        if not (root / relative).is_file():
            raise failure("CATALOG_STALE", files=MARKETPLACE_FILES)
    claude = read(root, ".claude-plugin/marketplace.json")
    codex = read(root, ".agents/plugins/marketplace.json")
    for host in (claude, codex):
        if host.get("name") != name:
            raise failure("CATALOG_STALE", files=MARKETPLACE_FILES)
    if claude.get("owner") != config.get("owner") or codex.get("interface", {}).get(
        "displayName"
    ) != config.get("displayName"):
        raise failure("CATALOG_STALE", files=MARKETPLACE_FILES)
    if (
        not isinstance(config.get("displayName"), str)
        or not config["displayName"].strip()
        or not isinstance(config.get("owner"), dict)
        or not config["owner"].get("name")
    ):
        raise failure("MARKETPLACE_DISPLAY_MISSING", path=file)
    if claude.get("metadata", {}).get("description") != config["displayName"]:
        raise failure("CATALOG_STALE", files=MARKETPLACE_FILES)
    if not all(isinstance(value.get("plugins"), list) for value in (config, claude, codex)):
        raise failure("FILE_FORMAT_UNSUPPORTED", path=file)
    plugins = []
    expected_claude = {
        "name": name,
        "owner": config["owner"],
        "metadata": {"description": config["displayName"]},
        "plugins": [],
    }
    expected_codex = {
        "name": name,
        "interface": {"displayName": config["displayName"]},
        "plugins": [],
    }
    for entry in config["plugins"]:
        if not isinstance(entry, dict):
            raise failure("FILE_FORMAT_UNSUPPORTED", path=file)
        if "version" in entry:
            raise failure("MARKETPLACE_VERSION_PINNED", path=file)
        if "path" in entry:
            raise failure("MARKETPLACE_ENTRY_EMBEDDED", path=file)
        allowed = {"name", "displayName", "description", "repository"}
        if set(entry) - allowed:
            raise failure("MARKETPLACE_ENTRY_FIELDS", path=file)
        if "repository" not in entry:
            raise failure("MARKETPLACE_ENTRY_REPOSITORY", path=file)
        repository = entry["repository"]
        if not isinstance(repository, str) or not re.fullmatch(
            r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\.git", repository
        ):
            raise failure("MARKETPLACE_ENTRY_REPOSITORY", path=file)
        result = {"name": entry.get("name"), "valid": True, "remote_content_verified": False}
        display, description = entry.get("displayName"), entry.get("description")
        sources = ({"source": "url", "url": repository},) * 2
        if (
            not isinstance(display, str)
            or not display.strip()
            or not isinstance(description, str)
            or not description.strip()
        ):
            raise failure("MARKETPLACE_ENTRY_TEXT", path=file)
        plugin_name = result["name"]
        if (
            not isinstance(plugin_name, str)
            or not NAME.fullmatch(plugin_name)
            or any(p["name"] == plugin_name for p in plugins)
        ):
            raise failure("MARKETPLACE_ENTRY_NAME", path=file)
        for host, source in zip((claude, codex), sources):
            matches = [item for item in host["plugins"] if item.get("name") == plugin_name]
            if len(matches) != 1 or matches[0].get("source") != source or "version" in matches[0]:
                raise failure("CATALOG_STALE", files=MARKETPLACE_FILES)
        codex_entry = next(item for item in codex["plugins"] if item["name"] == plugin_name)
        if (
            codex_entry.get("policy")
            != {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}
            or codex_entry.get("category") != "Productivity"
        ):
            raise failure("CATALOG_STALE", files=MARKETPLACE_FILES)
        matching = next(item for item in claude["plugins"] if item["name"] == plugin_name)
        if matching.get("displayName") != display or matching.get("description") != description:
            raise failure("CATALOG_STALE", files=MARKETPLACE_FILES)
        expected_claude["plugins"].append(
            {
                "name": plugin_name,
                "source": sources[0],
                "description": description,
                "displayName": display,
            }
        )
        expected_codex["plugins"].append(
            {
                "name": plugin_name,
                "source": sources[1],
                "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                "category": "Productivity",
            }
        )
        plugins.append(result)
    if any(len(host["plugins"]) != len(plugins) for host in (claude, codex)):
        raise failure("CATALOG_STALE", files=MARKETPLACE_FILES)
    if claude != expected_claude or codex != expected_codex:
        raise failure("CATALOG_STALE", files=MARKETPLACE_FILES)
    return {"name": name, "plugins": plugins, "valid": True}


def local_configuration(root, kind, texts, language="en"):
    """Optional checkout availability is independent of published structure validity; its findings are finished messages."""
    import messages_base

    found = []
    try:
        # A plugin keeps the path of its one marketplace in the ignored local file of the Manager that the texts name,
        # a marketplace the checkouts of its plugins in .local/marketplace.json.
        local_file = texts.neutral("local_configuration")[kind]
        local_path = safe(root, local_file)
        if not local_path.is_file():
            raise failure("LOCAL_CONFIGURATION_MISSING", path=str(local_path))
        local = read(root, local_file)
        if kind == "plugin":
            if set(local) != {"schema_version", "marketplace_path"} or local["schema_version"] != 1:
                raise failure("FILE_FORMAT_UNSUPPORTED", path=str(local_path))
            selected = local["marketplace_path"]
            if not isinstance(selected, str) or not selected:
                raise failure("FILE_FORMAT_UNSUPPORTED", path=str(local_path))
            market = Path(selected).expanduser()
            market = market if market.is_absolute() else root / market
            market = market.resolve()
            if not (market / "marketplace.json").is_file():
                raise failure("LOCAL_MARKETPLACE_MISSING", path=str(market))
            marketplace(market)
            config = read(market, "marketplace.json")
            manifest = read(root, "plugin.json")
            repository = manifest["repository"].removesuffix(".git")
            display = (
                manifest.get("extensions", {})
                .get("com.openai", {})
                .get("interface", {})
                .get("displayName")
            )
            for entry in config["plugins"]:
                if entry.get("repository", "").removesuffix(".git") != repository:
                    continue
                if entry.get("name") != manifest["name"] or (
                    display and entry.get("displayName") != display
                ):
                    raise failure(
                        "LOCAL_CATALOG_MISMATCH",
                        entry=str(entry.get("name")),
                        entry_display=str(entry.get("displayName")),
                        name=str(manifest["name"]),
                        display=str(display),
                        path=str(market / "marketplace.json"),
                    )
            mapping = market / ".local/marketplace.json"
            sources = read(market, ".local/marketplace.json").get("sources", {})
            if not isinstance(sources, dict):
                raise failure("LOCAL_SOURCES_INVALID", path=str(mapping))
            selected_path = sources.get(manifest["name"])
            if not isinstance(selected_path, str) or not selected_path:
                raise failure(
                    "LOCAL_CHECKOUT_MISSING", name=str(manifest["name"]), path=str(mapping)
                )
            checkout = Path(selected_path).expanduser()
            checkout = checkout if checkout.is_absolute() else market / checkout
            if checkout.resolve() != root:
                raise failure(
                    "LOCAL_IDENTITY_MISMATCH",
                    name=str(manifest["name"]),
                    path=str(checkout.resolve()),
                )
            if not any(
                e.get("name") == manifest["name"]
                and e.get("repository", "").removesuffix(".git")
                == manifest["repository"].removesuffix(".git")
                for e in config["plugins"]
            ):
                raise failure(
                    "LOCAL_PLUGIN_UNLISTED",
                    name=str(manifest["name"]),
                    path=str(market / "marketplace.json"),
                )
        else:
            config = read(root, "marketplace.json")
            sources = local.get("sources", {})
            if not isinstance(sources, dict):
                raise failure("LOCAL_SOURCES_INVALID", path=str(local_path))
            for entry in config["plugins"]:
                selected = sources.get(entry["name"])
                if not isinstance(selected, str) or not selected:
                    found += findings(
                        failure(
                            "LOCAL_CHECKOUT_MISSING", name=str(entry["name"]), path=str(local_path)
                        ),
                        texts,
                        language,
                    )
                    continue
                checkout = Path(selected).expanduser()
                checkout = checkout if checkout.is_absolute() else root / checkout
                checkout = checkout.resolve()
                try:
                    result = plugin(checkout)
                    manifest = read(checkout, "plugin.json")
                    if result["name"] != entry["name"] or manifest["repository"].removesuffix(
                        ".git"
                    ) != entry["repository"].removesuffix(".git"):
                        raise failure(
                            "LOCAL_IDENTITY_MISMATCH", name=str(entry["name"]), path=str(checkout)
                        )
                except (messages_base.Failure, Problems, OSError, UnicodeError) as exc:
                    found += findings(exc, texts, language)
        return {
            "status": "unavailable" if found else "complete",
            "complete": not found,
            "findings": found,
        }
    except (
        messages_base.Failure,
        Problems,
        OSError,
        UnicodeError,
    ) as exc:  # anything else was not foreseen (command frame)
        return {
            "status": "unavailable",
            "complete": False,
            "findings": findings(exc, texts, language),
        }


def verify(source, kind="auto", also=(), *, texts, language="en"):
    """The structure of the repository; `also` are further checks `(root, kind)` whose findings fail the same result."""
    import messages_base

    root = Path(source).expanduser().resolve()
    selected = kind
    try:
        selected = kind_of(root, kind)
        result = plugin(root) if selected == "plugin" else marketplace(root)
        for check in also:
            check(root, selected)
        return dict(
            result,
            kind=selected,
            source=str(root),
            structure_valid=True,
            local_development=local_configuration(root, selected, texts, language),
            target_code_executed=False,
            limitations=[messages_base.finding_text(texts, "structure_limitation", language)],
        )
    except (
        messages_base.Failure,
        Problems,
        OSError,
        UnicodeError,
    ) as exc:  # anything else was not foreseen (command frame)
        return {
            "valid": False,
            "structure_valid": False,
            "kind": selected,
            "source": str(root),
            "errors": findings(exc, texts, language),
            "target_code_executed": False,
        }


def add_arguments(parser):
    parser.add_argument("--source", type=Path, default=Path.cwd(), help="Project repository root")
    parser.add_argument("--kind", choices=["auto", "plugin", "marketplace"], default="auto")


def operate(args, language, out):
    result = verify(args.source, args.kind, texts=args.texts, language=language)
    out.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return not result["valid"]


def main(argv=None):
    return run_command(__file__, argv, add_arguments, operate)


if __name__ == "__main__":
    sys.exit(main())
