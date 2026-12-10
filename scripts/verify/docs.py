#!/usr/bin/env python3
"""Documentation check (R34, R37): pages, headings and local links; findings are warnings. Read-only.
Usage: python3 -B scripts/verify/docs.py --source <repository>. Managed by the plugin manager: do not edit."""

import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from common import run_command

_CODED = []


def failure(code, **facts):
    """A failure with a message code (messages.md); still a ValueError for the callers that catch one. messages_base is on sys.path
    when this runs: the importing script or run_command put it there."""
    import messages_base

    if not _CODED:
        _CODED.append(type("Failure", (messages_base.Failure, ValueError), {}))
    return _CODED[0](code, **facts)


def finding_of(texts, error, language="en"):
    """A finding of the check for a coded failure: its finished message in the message language (English unless the call names
    another). The check only reads. `texts.action` is the action of the caller (--skill, or set by the calling code), else verify."""
    import messages_base

    return messages_base.render_failure(
        texts, error.code, language, None, getattr(texts, "action", "verify"), **error.facts
    )


def say(texts, language, code, /, **facts):
    """The wording of a finding of this check (section `findings` of the message texts) in the language of the call."""
    import messages_base

    return messages_base.finding_text(texts, code, language, **facts)


def strict_json(text, path):
    """Reject ambiguous or non-round-trippable JSON before planning writes."""

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise failure("FILE_AMBIGUOUS", path=str(path))
            result[key] = value
        return result

    def invalid_constant(value):
        raise failure("FILE_AMBIGUOUS", path=str(path))

    def finite_number(value):
        import math
        from decimal import Decimal

        number = float(value)
        if not math.isfinite(number):
            raise failure("FILE_AMBIGUOUS", path=str(path))
        if Decimal(value) != Decimal(str(number)):
            raise failure("FILE_AMBIGUOUS", path=str(path))
        return number

    try:
        return json.loads(
            text,
            object_pairs_hook=unique,
            parse_constant=invalid_constant,
            parse_float=finite_number,
        )
    except json.JSONDecodeError as exc:
        raise failure("FILE_FORMAT_UNSUPPORTED", path=str(path)) from exc


def file_text(path):
    """The text of a file of the repository; one that is no UTF-8 text is a coded failure, so the check reports it as a warning."""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeError as exc:
        raise failure("FILE_FORMAT_UNSUPPORTED", path=str(path)) from exc


KINDS = ("plugin", "marketplace")
# the documentation structure of both kinds: pages and their level-two headings in order
OUTLINE = {
    "plugin": {
        "README.md": ["Schnellstart", "Features"],
        "README.en.md": ["Quick start", "Features"],
        "docs/de/installation.md": ["Claude", "Codex", "Aktualisieren", "Entfernen"],
        "docs/de/skills.md": ["📖 Skills"],
        "docs/de/concepts.md": ["Marketplace", "Plugin", "Skill"],
        "docs/de/development.md": [
            "Voraussetzungen",
            "Einrichten",
            "Lokal testen",
            "Befehle",
            "CI",
            "Gemeinsame Dateien",
            "Veröffentlichen",
        ],
        "docs/de/files.md": [
            "Sync-Dateien",
            "Seed-Dateien",
            "Wer ist wofür zuständig",
            "Eine Sync-Datei ändern",
            "Zurück in den Sync",
            "Wenn eine Vorlage entfällt",
            "Dateien und Ordner eines Plugins",
            "Dateien und Ordner eines Marketplace",
        ],
        "docs/en/installation.md": ["Claude", "Codex", "Update", "Remove"],
        "docs/en/skills.md": ["📖 Skills"],
        "docs/en/concepts.md": ["Marketplace", "Plugin", "Skill"],
        "docs/en/development.md": [
            "Requirements",
            "Set up",
            "Test locally",
            "Commands",
            "CI",
            "Shared files",
            "Publish",
        ],
        "docs/en/files.md": [
            "Synced files",
            "Seed files",
            "Who is responsible for what",
            "Changing a synced file",
            "Back into the sync",
            "When a template is removed",
            "Files and folders of a plugin",
            "Files and folders of a marketplace",
        ],
    },
    "marketplace": {
        "README.md": ["Plugins"],
        "README.en.md": ["Plugins"],
        "docs/de/installation.md": ["Claude", "Codex", "Aktualisieren", "Entfernen"],
        "docs/de/concepts.md": ["Marketplace", "Plugin", "Skill"],
        "docs/de/development.md": [
            "Voraussetzungen",
            "Einrichten",
            "Lokal testen",
            "Befehle",
            "CI",
            "Veröffentlichen",
        ],
        "docs/en/installation.md": ["Claude", "Codex", "Update", "Remove"],
        "docs/en/concepts.md": ["Marketplace", "Plugin", "Skill"],
        "docs/en/development.md": [
            "Requirements",
            "Set up",
            "Test locally",
            "Commands",
            "CI",
            "Publish",
        ],
    },
}
SECTION_LABELS = {
    "de": ("Beschreibung", "Ablauf", "Beispiel", "Liest und schreibt"),
    "en": ("Description", "Workflow", "Example", "Reads and writes"),
}
# pages of the former structure: reported, never converted or deleted
# generated pages: every heading of level 1 to 3, one to one and in this order (R46)
EXACT_HEADINGS = {
    "plugin": {
        "docs/de/installation.md": [
            "# ⚡ Installation",
            "## Claude",
            "### Claude Desktop App",
            "### Claude CLI",
            "## Codex",
            "### ChatGPT Desktop App",
            "### Codex CLI",
            "### ChatGPT Workspace",
            "## Aktualisieren",
            "## Entfernen",
        ],
        "docs/de/concepts.md": [
            "# 💡 Begriffe",
            "## Marketplace",
            "## Plugin",
            "## Skill",
            "### Ein Beispiel",
        ],
        "docs/de/development.md": [
            "# Entwicklung",
            "## Voraussetzungen",
            "## Einrichten",
            "### Marketplace",
            "### Plugin",
            "### Anforderungen und Skills",
            "## Lokal testen",
            "## Befehle",
            "## CI",
            "## Gemeinsame Dateien",
            "## Veröffentlichen",
        ],
        "docs/de/files.md": [
            "# Gemeinsame Dateien",
            "## Sync-Dateien",
            "## Seed-Dateien",
            "## Wer ist wofür zuständig",
            "## Eine Sync-Datei ändern",
            "## Zurück in den Sync",
            "## Wenn eine Vorlage entfällt",
            "## Dateien und Ordner eines Plugins",
            "### Sync",
            "### Seed",
            "## Dateien und Ordner eines Marketplace",
            "### Sync",
            "### Seed",
        ],
        "docs/en/installation.md": [
            "# ⚡ Installation",
            "## Claude",
            "### Claude Desktop App",
            "### Claude CLI",
            "## Codex",
            "### ChatGPT Desktop App",
            "### Codex CLI",
            "### ChatGPT Workspace",
            "## Update",
            "## Remove",
        ],
        "docs/en/concepts.md": [
            "# 💡 Concepts",
            "## Marketplace",
            "## Plugin",
            "## Skill",
            "### An example",
        ],
        "docs/en/development.md": [
            "# Development",
            "## Requirements",
            "## Set up",
            "### Marketplace",
            "### Plugin",
            "### Requirements and skills",
            "## Test locally",
            "## Commands",
            "## CI",
            "## Shared files",
            "## Publish",
        ],
        "docs/en/files.md": [
            "# Shared files",
            "## Synced files",
            "## Seed files",
            "## Who is responsible for what",
            "## Changing a synced file",
            "## Back into the sync",
            "## When a template is removed",
            "## Files and folders of a plugin",
            "### Synced",
            "### Seed",
            "## Files and folders of a marketplace",
            "### Synced",
            "### Seed",
        ],
    },
    "marketplace": {
        "docs/de/installation.md": [
            "# ⚡ Installation",
            "## Claude",
            "### Claude Desktop App",
            "### Claude CLI",
            "## Codex",
            "### ChatGPT Desktop App",
            "### Codex CLI",
            "### ChatGPT Workspace",
            "## Aktualisieren",
            "## Entfernen",
        ],
        "docs/de/concepts.md": [
            "# 💡 Begriffe",
            "## Marketplace",
            "## Plugin",
            "## Skill",
            "### Ein Beispiel",
        ],
        "docs/de/development.md": [
            "# Entwicklung",
            "## Voraussetzungen",
            "## Einrichten",
            "### Marketplace",
            "### Plugins aufnehmen",
            "## Lokal testen",
            "## Befehle",
            "## CI",
            "## Veröffentlichen",
        ],
        "docs/en/installation.md": [
            "# ⚡ Installation",
            "## Claude",
            "### Claude Desktop App",
            "### Claude CLI",
            "## Codex",
            "### ChatGPT Desktop App",
            "### Codex CLI",
            "### ChatGPT Workspace",
            "## Update",
            "## Remove",
        ],
        "docs/en/concepts.md": [
            "# 💡 Concepts",
            "## Marketplace",
            "## Plugin",
            "## Skill",
            "### An example",
        ],
        "docs/en/development.md": [
            "# Development",
            "## Requirements",
            "## Set up",
            "### Marketplace",
            "### Adding plugins",
            "## Test locally",
            "## Commands",
            "## CI",
            "## Publish",
        ],
    },
}
# where a repository keeps its documentation; the page ids below stay relative to "docs/"
DOCS = ".plugins/plugin-manager/docs"
FEATURE_LIMIT = (
    200  # characters of the short explanation of one skill in the start page of a plugin
)
FORMER_PAGES = ("README.md", "usage.md", "screens.md", "faq.md", "storage.md", "plugins.md")


def outline(kind="plugin"):
    return OUTLINE[kind]


def kind_of(root):
    root = Path(root)
    return (
        "marketplace"
        if (root / "marketplace.json").is_file() and not (root / "plugin.json").is_file()
        else "plugin"
    )


def safe_target(root, relative):
    path = root
    for part in Path(relative).parts:
        if part in ("..", "/"):
            raise failure("DOCS_OUTPUT_PATH_UNSAFE", path=str(Path(root) / relative))
        path /= part
        if path.is_symlink():
            raise failure("DOCS_OUTPUT_PATH_UNSAFE", path=str(path))
    return path


def check_policy(policy):
    if not isinstance(policy, dict) or set(policy) != {"languages", "default_language"}:
        raise failure("DOCS_POLICY_INVALID")
    languages = policy["languages"]
    if (
        not isinstance(languages, list)
        or not languages
        or any(x not in ("de", "en") for x in languages)
        or len(set(languages)) != len(languages)
        or policy["default_language"] not in languages
    ):
        raise failure("DOCS_POLICY_INVALID")
    return policy


def repository_address(url):
    """https://github.com/<owner>/<name> for a GitHub address in any common form, else None."""
    match = re.fullmatch(
        r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?",
        str(url or "").strip(),
    )
    return "https://github.com/" + match.group(1) + "/" + match.group(2) if match else None


def readme_link(entry, path):
    """The address of the README of a plugin that a marketplace lists: its `repository` without `.git`, and nothing else
    (no fallback to another field). An entry without a repository is a coded failure; `path` names the file that lists it."""
    repository = entry.get("repository") if isinstance(entry, dict) else None
    if not isinstance(repository, str) or not repository.strip():
        raise failure(
            "PLUGIN_README_LINK_MISSING",
            name=str(entry.get("displayName") or entry.get("name") or "")
            if isinstance(entry, dict)
            else "",
            path=str(path),
        )
    return re.sub(r"\.git$", "", repository.strip())


def read_manifest(root):
    path = root / DOCS / "documentation.json"
    if not path.exists() and not path.is_symlink():
        return None
    if path.is_symlink():
        raise failure("DOCS_OUTPUT_PATH_UNSAFE", path=str(path))
    data = strict_json(file_text(path), str(path))
    allowed = {"schema_version", "documentation", "marketplace_url"}
    if isinstance(data, dict) and "source_skill" in data:
        raise failure("DOCS_SETTINGS_SOURCE_SKILL", path=str(path))
    if (
        not isinstance(data, dict)
        or set(data) - allowed
        or type(data.get("schema_version")) is not int
        or data.get("schema_version") != 1
    ):
        raise failure("DOCS_SETTINGS_UNSUPPORTED", path=str(path))
    if (
        "marketplace_url" in data
        and repository_address(data["marketplace_url"]) != data["marketplace_url"]
    ):
        raise failure("DOCS_SETTINGS_UNSUPPORTED", path=str(path))
    if "documentation" not in data:
        raise failure("DOCS_SETTINGS_UNSUPPORTED", path=str(path))
    check_policy(data["documentation"])
    return data


def language_policy(root, languages=None, default_language=None):
    manifest = read_manifest(root)
    saved = manifest.get("documentation") if manifest else None
    if languages is None:
        if default_language is not None:
            raise failure("DOCS_POLICY_INVALID")
        if saved:
            return check_policy(saved)
        raise failure("DOCS_LANGUAGES_UNSET", path=str(root / DOCS / "documentation.json"))
    requested = check_policy(
        {
            "languages": list(languages),
            "default_language": default_language or (languages[0] if languages else None),
        }
    )
    if saved and saved != requested:
        raise failure("DOCS_LANGUAGES_CONFLICT", path=str(root / DOCS / "documentation.json"))
    return requested


def page_layout(policy, kind="plugin"):
    pages = {}
    default = policy["default_language"]
    for template, headings in outline(kind).items():
        language = "en" if template == "README.en.md" or template.startswith("docs/en/") else "de"
        if language not in policy["languages"]:
            continue
        name = (
            ("README.md" if language == default else f"README.{language}.md")
            if template.startswith("README")
            else DOCS + template.removeprefix("docs")
        )
        pages[name] = (template, headings, language)
    return pages


def slug(text):
    text = re.sub(r"<[^>]*>", "", text).lower()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"\s", "-", text)


def anchors(path):
    result = set()
    seen = {}
    inside = False
    for line in file_text(path).splitlines():
        if line.startswith("```"):
            inside = not inside
        if not inside and re.match(r"^#{1,6} ", line):
            base = slug(line.split(" ", 1)[1])
            count = seen.get(base, 0)
            seen[base] = count + 1
            result.add(base if count == 0 else f"{base}-{count}")
    return result


def skill_name(path):
    """The name of a skill from its frontmatter, else its folder."""
    text = file_text(path)
    front = text.split("---", 2)[1] if text.startswith("---") and text.count("---") >= 2 else ""
    found = re.search(r"^name:\s*(.+)$", front, re.MULTILINE)
    return found.group(1).strip().strip("\"'") if found else path.parent.name


def feature_errors(name, prose, skills, language, texts, message_language):
    """The start page of a plugin: one `### :<skill>` entry per skill under Features, short and linked to its description."""
    section = re.split(r"^## (?:[^\w\n]+ )?Features$", prose, flags=re.MULTILINE)
    if len(section) != 2:
        return []  # a missing section is already reported by the heading order
    body = re.split(r"^## ", section[1], flags=re.MULTILINE)[0]
    parts = re.split(r"^### (.+)$", body, flags=re.MULTILINE)
    entries = dict(zip((title.strip() for title in parts[1::2]), parts[2::2]))
    errors = [
        say(texts, message_language, "docs_feature_missing", name=name, skill=skill)
        for skill in skills
        if ":" + skill not in entries
    ]
    errors += [
        say(texts, message_language, "docs_feature_unknown", name=name, title=title)
        for title in entries
        if title[1:] not in skills or title[:1] != ":"
    ]
    for skill in skills:
        text = entries.get(":" + skill)
        if text is None:
            continue
        if f"]({DOCS}/{language}/skills/{skill}.md)" not in text:
            errors.append(
                say(
                    texts,
                    message_language,
                    "docs_feature_link",
                    name=name,
                    skill=skill,
                    language=language,
                )
            )
        lines = [
            line
            for line in text.split("\n")
            if line.strip() and not re.fullmatch(r"\W*\[[^\]]*\]\([^)]*\)\s*", line)
        ]
        length = len(" ".join(line.strip() for line in lines))
        if not length:
            errors.append(
                say(texts, message_language, "docs_feature_empty", name=name, skill=skill)
            )
        elif length > FEATURE_LIMIT:
            errors.append(
                say(
                    texts,
                    message_language,
                    "docs_feature_long",
                    name=name,
                    skill=skill,
                    length=length,
                    limit=FEATURE_LIMIT,
                )
            )
    return errors


# what belongs into the sections a person writes: the keys of the hints among the texts of the findings
HINTS = {
    "intro": "docs_hint_intro",
    "quick": "docs_hint_quick",
    "market_intro": "docs_hint_market_intro",
    "plugin": "docs_hint_plugin",
    "feature": "docs_hint_feature",
    0: "docs_hint_skill_0",
    1: "docs_hint_skill_1",
    2: "docs_hint_skill_2",
    3: "docs_hint_skill_3",
}


def holds_text(section, decorated):
    """Whether a section says something. Headings, rules and comments are no text; in a `decorated` section (the introduction
    of a start page, the entry of a plugin) a line of only links, images, HTML tags and the language switch is none either."""
    for line in re.sub(r"<!--.*?-->", "", section, flags=re.DOTALL).split("\n"):
        if re.match(r"#{1,6} ", line) or re.fullmatch(
            r"\s*(?:-{3,}|\*{3,}|_{3,}|<hr\s*/?>)\s*", line
        ):
            continue
        if decorated:
            line, found = re.sub(r"<[^>]*>|\*\*(?:Deutsch|English)\*\*", "", line), 1
            while found:  # a linked image is a link around a link
                line, found = re.subn(r"!?\[[^\[\]]*\]\([^)]*\)", "", line)
            if re.search(r"\w", line):
                return True
        elif line.strip():
            return True
    return False


def open_sections(name, prose, language, kind, texts, message_language):
    """The sections of a hand-written page that still hold a placeholder or that were emptied, each with what belongs there."""
    result = []
    # a line of a code block that starts with # is no heading
    prose = re.sub(r"(?ms)^```.*?^```", lambda block: re.sub(r"(?m)^#", " #", block[0]), prose)
    parts = re.split(r"(?m)^(##+ .+)$", prose)
    levels = [0] + [
        len(parts[index]) - len(parts[index].lstrip("#")) for index in range(1, len(parts), 2)
    ]
    for index in range(0, len(parts), 2):
        heading = parts[index - 1].lstrip("# ").strip() if index else ""
        bare = re.sub(r"^[^\w:]+", "", heading)
        level = levels[index // 2]
        # which sections a person has to fill: the lists of features and plugins and their feature entries are checked on their own
        if "/skills/" in name:
            required, decorated = level == 2 and bare in SECTION_LABELS[language], False
        elif kind == "marketplace":
            required, decorated = level in (0, 3), True
        else:
            required, decorated = level == 0 or (level == 2 and bare != "Features"), level == 0
        section = parts[index]
        for later in (
            range(index + 2, len(parts), 2) if level else ()
        ):  # its sub-sections belong to a section
            if levels[later // 2] <= level:
                break
            section += parts[later]
        if not re.search(r"\{\{[^}]+\}\}", parts[index]) and not (
            required and not holds_text(section, decorated)
        ):
            continue
        if "/skills/" in name:
            hint = (
                HINTS.get(list(SECTION_LABELS[language]).index(bare))
                if bare in SECTION_LABELS[language]
                else None
            )
        elif (
            kind == "marketplace"
        ):  # the start page has an introduction and one entry per plugin, no quick start (R54)
            hint = (
                HINTS["market_intro"]
                if not heading
                else HINTS["plugin"]
                if parts[index - 1].startswith("###")
                else None
            )
        else:
            hint = (
                HINTS["feature"]
                if bare.startswith(":")
                else HINTS["intro"]
                if not heading
                else HINTS["quick"]
            )
        shown = heading or say(texts, message_language, "docs_section_introduction")
        result.append(
            say(
                texts,
                message_language,
                "docs_section_open_hint",
                name=name,
                heading=shown,
                hint=say(texts, message_language, hint, limit=FEATURE_LIMIT),
            )
            if hint
            else say(texts, message_language, "docs_section_open", name=name, heading=shown)
        )
    return result


def plugin_entry_errors(name, prose, plugins, root, texts, language):
    """The start page of a marketplace: one `### <plugin>` entry per listed plugin under Plugins, linking its README."""
    section = re.split(r"^## (?:[^\w\n]+ )?Plugins$", prose, flags=re.MULTILINE)
    if len(section) != 2:
        return []  # a missing section is already reported by the heading order
    parts = re.split(
        r"^### (.+)$", re.split(r"^## ", section[1], flags=re.MULTILINE)[0], flags=re.MULTILINE
    )
    entries = dict(zip((title.strip() for title in parts[1::2]), parts[2::2]))
    import messages_base

    titles, errors = {}, []
    for plugin in plugins:
        title = plugin.get("displayName") or plugin.get("name")
        try:
            titles[title] = readme_link(plugin, Path(root) / "marketplace.json")
        except messages_base.Failure as exc:  # the entry has no repository
            titles[title] = None
            errors.append(finding_of(texts, exc, language))
    errors += [
        say(texts, language, "docs_entry_missing", name=name, title=title)
        for title in titles
        if title not in entries
    ]
    errors += [
        say(texts, language, "docs_entry_unlisted", name=name, title=title)
        for title in entries
        if title not in titles
    ]
    for title, address in titles.items():
        if title in entries and address and f"]({address}" not in entries[title]:
            errors.append(
                say(texts, language, "docs_entry_link", name=name, title=title, address=address)
            )
    return errors


def validate(output, language="en", *, texts):
    import messages_base

    root = Path(output).expanduser().resolve()
    errors = []
    try:
        policy = language_policy(root)
    except messages_base.Failure as exc:  # anything else was not foreseen and is no warning
        return [finding_of(texts, exc, language)]
    kind = kind_of(root)
    pages = page_layout(policy, kind)
    skills = (
        [skill_name(p) for p in sorted((root / "skills").glob("*/SKILL.md"))]
        if kind == "plugin"
        else []
    )
    for doc_language in policy["languages"] if kind == "plugin" else ():  # one subpage per skill
        for skill in skills:
            pages[f"{DOCS}/{doc_language}/skills/{skill}.md"] = (
                None,
                list(SECTION_LABELS[doc_language]),
                doc_language,
            )
        for extra in sorted((root / DOCS / doc_language / "skills").glob("*.md")):
            if skills and extra.stem not in skills:
                errors.append(
                    say(
                        texts,
                        language,
                        "docs_skill_page_unknown",
                        name=f"{DOCS}/{doc_language}/skills/{extra.name}",
                    )
                )
    listed = bool(
        skills
    )  # documentation written outside the repository has no skills/ to compare with
    for doc_language in policy["languages"]:
        for former in FORMER_PAGES + (("files.md", "skills.md") if kind == "marketplace" else ()):
            if (root / DOCS / doc_language / former).is_file():
                errors.append(
                    say(texts, language, "docs_former_page", language=doc_language, page=former)
                )
    for name, (template, required, page_language) in pages.items():
        path = safe_target(root, name)
        if not path.is_file():
            errors.append(say(texts, language, "docs_page_missing", name=name))
            continue
        try:
            text = file_text(path)
        except messages_base.Failure as exc:  # this page is reported, the others are still checked
            errors.append(finding_of(texts, exc, language))
            continue
        by_hand = name.startswith("README") or "/skills/" in name
        if by_hand:
            errors += open_sections(name, text, page_language, kind, texts, language)
        # a placeholder in no section of a hand-written page (in a heading) or on a generated page is reported for the page
        if re.search(r"\{\{[^}]+\}\}", text) and not (
            by_hand and re.search(r"\{\{[^}]+\}\}", re.sub(r"(?m)^##+ .+$", "", text))
        ):
            errors.append(say(texts, language, "docs_placeholders", name=name))
        if text.count("```") % 2:
            errors.append(say(texts, language, "docs_fence_unclosed", name=name))
        prose = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
        headings = re.findall(r"^## (.+)$", prose, re.MULTILINE)
        if name.startswith("README"):  # the start page may carry an icon before a heading
            headings = [re.sub(r"^[^\w]+", "", heading) for heading in headings]
        if template in EXACT_HEADINGS[kind]:
            if re.findall(r"^#{1,3} .+$", prose, re.MULTILINE) != EXACT_HEADINGS[kind][template]:
                errors.append(say(texts, language, "docs_headings_generated", name=name))
        elif (
            name.endswith("/skills.md") and listed
        ):  # generated: title, section and one entry per skill, one to one
            expected = ["# 🛠 Skills", "## 📖 Skills"] + ["### " + skill for skill in skills]
            if re.findall(r"^#{1,3} .+$", prose, re.MULTILINE) != expected:
                errors.append(say(texts, language, "docs_headings_generated", name=name))
            for skill in skills:
                if f"](skills/{skill}.md)" not in prose:
                    errors.append(
                        say(texts, language, "docs_skill_not_linked", name=name, skill=skill)
                    )
        elif headings != required:
            errors.append(say(texts, language, "docs_headings_outline", name=name))
        if name.startswith("README") and kind == "plugin" and listed:
            errors += feature_errors(name, prose, skills, page_language, texts, language)
        if name.startswith("README") and kind == "marketplace":
            errors += plugin_entry_errors(
                name,
                prose,
                strict_json(
                    file_text(root / "marketplace.json"), str(root / "marketplace.json")
                ).get("plugins", []),
                root,
                texts,
                language,
            )
        if len(re.findall(r"^# ", prose, re.MULTILINE)) != 1:
            errors.append(say(texts, language, "docs_title_count", name=name))
        if re.search(r"(?:/Users/|/home/[^/\s]+/|[A-Za-z]:\\Users\\)", text):
            errors.append(say(texts, language, "docs_machine_path", name=name))
        if len(policy["languages"]) > 1:
            other = "en" if page_language == "de" else "de"
            if name.startswith("README"):
                counterpart = (
                    "README.md" if other == policy["default_language"] else f"README.{other}.md"
                )
            else:
                tail = name.removeprefix(DOCS + "/").split("/", 1)[1]  # below <language>/
                counterpart = "../" * (tail.count("/") + 1) + other + "/" + tail
            if f"]({counterpart})" not in prose:
                errors.append(say(texts, language, "docs_counterpart_missing", name=name))
        links = re.findall(r'\]\(([^\s)]+)(?:\s+"[^"]*")?\)', prose)
        links += re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', prose)
        for link in links:
            parsed = urlsplit(link)
            if parsed.scheme or parsed.netloc:
                continue
            destination = (path.parent / unquote(parsed.path)).resolve() if parsed.path else path
            if not destination.is_relative_to(root):
                errors.append(say(texts, language, "docs_link_escapes", name=name, link=link))
                continue
            if not destination.exists():
                errors.append(say(texts, language, "docs_link_missing", name=name, link=link))
            elif parsed.fragment and destination.suffix == ".md":
                try:
                    if unquote(parsed.fragment) not in anchors(destination):
                        errors.append(
                            say(texts, language, "docs_anchor_missing", name=name, link=link)
                        )
                except messages_base.Failure as exc:
                    errors.append(finding_of(texts, exc, language))
            if ".tmp" in destination.relative_to(root).parts:
                errors.append(say(texts, language, "docs_ignored_artifacts", name=name))
    icon = safe_target(
        root, "assets/icon.png"
    )  # the plugin's one icon (single source); the documentation only references it
    if not icon.is_file():
        errors.append(say(texts, language, "docs_icon_missing"))
    for name in (name for name in pages if name.startswith("README")):
        path = safe_target(root, name)
        if (
            path.is_file() and b"assets/icon.png" not in path.read_bytes()
        ):  # a page that is no text is reported above
            errors.append(say(texts, language, "docs_icon_unreferenced", name=name))
    return errors


def check(source, language="en", *, texts):
    """R37: findings are warnings, never a failure: whether the documentation is written is the developer's decision.
    Without docs/documentation.json no language is selected yet: nothing is checked, and the result says so."""
    root = Path(source).expanduser().resolve()
    manifest = root / DOCS / "documentation.json"
    if not manifest.exists() and not manifest.is_symlink():
        return {"valid": True, "check": "docs", "documentation": "not_created", "warnings": []}
    import messages_base

    try:
        warnings = validate(root, language, texts=texts)
    except messages_base.Failure as exc:
        warnings = [finding_of(texts, exc, language)]
    result = {"valid": True, "check": "docs", "documentation": "checked", "warnings": warnings}
    if warnings:
        result["next"] = say(texts, language, "docs_next")
    return result


def add_arguments(parser):
    parser.add_argument("--source", type=Path, default=Path.cwd(), help="Project repository root")


def operate(args, language, out):
    result = check(args.source, language, texts=args.texts)
    out.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    if os.environ.get("GITHUB_ACTIONS") == "true":  # shown on the run in GitHub without failing it
        for warning in result["warnings"]:
            out.write("::warning::" + warning.replace("%", "%25").replace("\n", " ") + "\n")
    return False  # findings are warnings, never a failure


def main(argv=None):
    return run_command(__file__, argv, add_arguments, operate)


if __name__ == "__main__":
    sys.exit(main())
