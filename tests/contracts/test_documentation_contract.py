"""R18, R20, R25: documentation and metadata.

Deterministic text/structure checks on repository files only. They find broken internal links, missing DE/EN counterparts
and stale metadata. They do not review the prose, do not prove any behaviour of a host or a model and
do not replace the documentation review.
"""

import hashlib
import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

from tests.support.context import CONTEXT

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / ".plugins/plugin-manager/docs"
SKILLS = ["brief", "design", "edit", "implement", "preview", "publish", "review", "setup", "start"]
# the pages of the Plugin Manager structure, relative to .plugins/plugin-manager/docs/<language>/
PAGE_NAMES = ["concepts.md", "development.md", "files.md", "installation.md", "skills.md"] + [
    f"skills/{s}.md" for s in SKILLS
]
USER_PAGES = ["README.md", "README.en.md"] + [
    f".plugins/plugin-manager/docs/{lang}/{n}" for lang in ("de", "en") for n in PAGE_NAMES
]
SECTIONS = {
    "de": ["Beschreibung", "Ablauf", "Beispiel", "Liest und schreibt"],
    "en": ["Description", "Workflow", "Example", "Reads and writes"],
}
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
IMG = re.compile(r"<img[^>]*src=\"([^\"]+)\"")


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def headings(text):
    return [line for line in text.splitlines() if line.startswith("## ")]


def section(rel, title):
    return re.split(r"(?m)^## ", read(rel).split(f"## {title}\n", 1)[1])[0]


def verify_docs():
    """The unchanged documentation check of the Plugin Manager, imported without running anything else."""
    spec = importlib.util.spec_from_file_location(
        "verify_docs", ROOT / "scripts" / "verify" / "docs.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "scripts" / "verify"))  # the check imports its sibling `common`
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def normalised_links(rel):
    """Link targets of a page with the language folder and the README spelling normalised."""
    targets = []
    for target in LINK.findall(read(rel)) + IMG.findall(read(rel)):
        if re.match(r"(https?:|mailto:|#)", target):
            continue
        target = (
            target.replace("README.en.md", "README.md")
            .replace(".plugins/plugin-manager/docs/en/", ".plugins/plugin-manager/docs/de/")
            .replace("/en/", "/de/")
        )
        targets.append(target)
    return sorted(targets)


class Metadata(unittest.TestCase):
    def test_plugin_description_states_the_actual_scope_without_outdated_or_inflated_claims(self):
        portable = json.loads(read("plugin.json"))
        self.assertEqual(portable["name"], "website-manager")
        self.assertNotIn("version", portable)
        text = portable["description"].lower()
        for word in (
            "work in progress",
            "no skill is functional",
            "skeleton",
            "production ready",
            "fully supported",
            "production-ready",
        ):
            self.assertNotIn(word, text)
        for word in (
            "setup",
            "preview",
            "seo",
            "accessibility",
            "edit",
            "publish",
            "brief",
            "design",
            "websites",
        ):
            self.assertIn(word, text)
        self.assertIn("not available", text)

    def test_host_manifest_is_derived_without_drift_and_there_are_no_aliases_or_catalogs(self):
        portable = json.loads(read("plugin.json"))
        host = json.loads(read(".claude-plugin/plugin.json"))
        self.assertEqual(host["description"], portable["description"])
        self.assertEqual(host["name"], "website-manager")
        self.assertEqual(host["displayName"], "Website Manager")
        self.assertEqual(
            sorted(p.name for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").is_file()),
            [
                "brief",
                "design",
                "edit",
                "implement",
                "preview",
                "publish",
                "review",
                "setup",
                "start",
            ],
        )
        for catalog in (
            "marketplace.json",
            ".claude-plugin/marketplace.json",
            ".agents/plugins/marketplace.json",
        ):
            self.assertFalse((ROOT / catalog).exists(), catalog)

    def test_documentation_manifest_uses_only_the_current_format(
        self,
    ):
        data = json.loads(read(".plugins/plugin-manager/docs/documentation.json"))
        self.assertEqual(
            set(data),
            {
                "schema_version",
                "documentation",
                "marketplace_url",
            },
        )
        self.assertEqual(data["schema_version"], 1)
        self.assertEqual(
            data["documentation"], {"languages": ["de", "en"], "default_language": "de"}
        )
        self.assertEqual(data["marketplace_url"], "https://github.com/draftm0de/ai.plugins")


class UserDocumentation(unittest.TestCase):
    def test_every_german_page_has_an_english_counterpart_and_the_other_way_round(self):
        german = sorted(p.relative_to(DOCS / "de").as_posix() for p in (DOCS / "de").rglob("*.md"))
        self.assertEqual(
            german,
            sorted(p.relative_to(DOCS / "en").as_posix() for p in (DOCS / "en").rglob("*.md")),
        )
        self.assertTrue((ROOT / "README.md").is_file() and (ROOT / "README.en.md").is_file())

    def test_the_documentation_consists_of_exactly_these_pages(self):
        for lang in ("de", "en"):
            self.assertEqual(
                sorted(p.relative_to(DOCS / lang).as_posix() for p in (DOCS / lang).rglob("*.md")),
                sorted(PAGE_NAMES),
                lang,
            )

    def test_the_documentation_check_of_the_manager_reports_nothing(self):
        self.assertEqual(verify_docs().check(ROOT, texts=CONTEXT.texts)["warnings"], [])

    def test_paired_pages_carry_the_same_structure_commands_and_links(self):
        pairs = [("README.md", "README.en.md")] + [
            (f".plugins/plugin-manager/docs/de/{n}", f".plugins/plugin-manager/docs/en/{n}")
            for n in PAGE_NAMES
        ]
        for de, en in pairs:
            with self.subTest(page=de):

                def levels(t):
                    return [
                        line.split(" ")[0] for line in t.splitlines() if re.match(r"#{1,4} ", line)
                    ]

                self.assertEqual(levels(read(de)), levels(read(en)), "headings")
                self.assertEqual(normalised_links(de), normalised_links(en), "link targets")

                def shell(t):
                    return [
                        re.sub(r"[ \t]+#.*", "", block)
                        for block in re.findall(r"```(?:sh|bash)\n(.*?)```", t, re.S)
                    ]

                self.assertEqual(shell(read(de)), shell(read(en)), "shell commands")

                def block(t):
                    return re.findall(r"```text\n(.*?)```", t, re.S)

                if not de.endswith(
                    "concepts.md"
                ):  # its text block is a translated example tree, not a command
                    self.assertEqual(block(read(de)), block(read(en)), "text command blocks")
                self.assertEqual(
                    read(de).count("NOT RUN"), read(en).count("NOT RUN"), "NOT RUN statements"
                )

    def test_start_pages_and_skill_pages_keep_the_structure_of_the_manager(self):
        for rel, expected in (
            ("README.md", ["Schnellstart", "Features"]),
            ("README.en.md", ["Quick start", "Features"]),
        ):
            self.assertEqual(
                [re.sub(r"^[^\w]+", "", h[3:]) for h in headings(read(rel))], expected, rel
            )
            features = read(rel).split("Features\n", 1)[1]
            self.assertEqual(sorted(re.findall(r"(?m)^### :(\w+)$", features)), SKILLS, rel)
        for lang, expected in SECTIONS.items():
            for skill in SKILLS:
                rel = f".plugins/plugin-manager/docs/{lang}/skills/{skill}.md"
                self.assertEqual([h[3:] for h in headings(read(rel))], expected, rel)
                for call in (f"/website-manager:{skill}", f"$website-manager:{skill}"):
                    self.assertIn(call, section(rel, SECTIONS[lang][1]), (rel, call))

    def broken_links(self, pages):
        broken = []
        for rel in pages:
            page = ROOT / rel
            for target in LINK.findall(read(rel)) + IMG.findall(read(rel)):
                if re.match(r"(https?:|mailto:)", target) or target.startswith("#"):
                    continue
                path = target.split("#", 1)[0]
                if path and not (page.parent / path).resolve().exists():
                    broken.append(f"{rel}: {target}")
        return broken

    def test_internal_links_and_images_resolve(self):
        self.assertEqual(self.broken_links(USER_PAGES + ["CHANGELOG.md"]), [])

    def test_links_of_the_generated_skill_overview_resolve(self):
        self.assertEqual(
            self.broken_links(
                [
                    ".plugins/plugin-manager/docs/de/skills.md",
                    ".plugins/plugin-manager/docs/en/skills.md",
                ]
            ),
            [],
        )
        for lang in ("de", "en"):
            for skill in SKILLS:
                self.assertIn(
                    f"(skills/{skill}.md)", read(f".plugins/plugin-manager/docs/{lang}/skills.md")
                )

    def test_user_pages_have_no_developer_paths_template_comments_skeleton_wording_or_inflated_claims(
        self,
    ):
        for rel in USER_PAGES + ["CHANGELOG.md"]:
            text = read(rel)
            low = text.lower()
            with self.subTest(page=rel):
                for bad in ("/Users/", "/home/", "www.draftmode", "peterfux", "C:\\"):
                    self.assertNotIn(bad, text)
                self.assertNotIn("<!--", text, "leftover template instruction comment")
                for bad in (
                    "plugin-skeleton",
                    "nicht funktionsfähig",
                    "not functional yet",
                    "work in progress",
                ):
                    self.assertNotIn(bad, low)
                for bad in (
                    "production ready",
                    "production-ready",
                    "produktionsreif",
                    "fully supported",
                    "vollständig unterstützt",
                    "host acceptance passed",
                    "hostabnahme bestanden",
                ):
                    self.assertNotIn(bad, low)

    def test_open_evidence_and_the_main_limits_are_stated_in_both_languages(self):
        required = {
            "de": [
                "NOT RUN",
                "publish",
                "src/pages/index.astro",
                "modified (kept)",
                "conflict",
                "Dateisperre",
                "musterbasiert",
            ],
            "en": [
                "NOT RUN",
                "publish",
                "src/pages/index.astro",
                "modified (kept)",
                "conflict",
                "file lock",
                "pattern-based",
            ],
        }
        for lang, words in required.items():
            text = "\n".join(
                read(f".plugins/plugin-manager/docs/{lang}/{n}") for n in PAGE_NAMES
            ) + read("README.md" if lang == "de" else "README.en.md")
            for word in words:
                self.assertIn(word, text, f"{lang}: {word}")
        limits = {
            "de": {
                "README.md": [
                    "Veröffentlichen ist nicht verfügbar",
                    "Ein Nachweis für Claude gilt nie für Codex",
                    "src/pages/index.astro",
                    "modified (kept)",
                ],
                ".plugins/plugin-manager/docs/de/skills/publish.md": [
                    "nicht verfügbar",
                    "Platzhalter",
                ],
                ".plugins/plugin-manager/docs/de/skills/edit.md": [
                    "src/pages/index.astro",
                    "technically checked, visual check open",
                ],
                ".plugins/plugin-manager/docs/de/skills/setup.md": [
                    "Bekannte Einschränkung",
                    "modified (kept)",
                    "website.schema.json",
                    "website.json",
                    "website.managed.json",
                ],
            },
            "en": {
                "README.en.md": [
                    "Publishing is not available",
                    "Evidence for Claude never counts for Codex",
                    "src/pages/index.astro",
                    "modified (kept)",
                ],
                ".plugins/plugin-manager/docs/en/skills/publish.md": [
                    "not available",
                    "placeholder",
                ],
                ".plugins/plugin-manager/docs/en/skills/edit.md": [
                    "src/pages/index.astro",
                    "technically checked, visual check open",
                ],
                ".plugins/plugin-manager/docs/en/skills/setup.md": [
                    "Known limitation",
                    "modified (kept)",
                    "website.schema.json",
                    "website.json",
                    "website.managed.json",
                ],
            },
        }
        for pages in limits.values():
            for rel, words in pages.items():
                for word in words:
                    self.assertIn(word, read(rel), (rel, word))

    def test_examples_are_marked_as_invented_and_no_real_screenshots_are_claimed(self):
        self.assertFalse(list(DOCS.glob("**/*screenshot*")))
        for lang, mark in (("de", "Erfundenes Beispiel"), ("en", "Invented example")):
            for skill in SKILLS:
                example = section(
                    f".plugins/plugin-manager/docs/{lang}/skills/{skill}.md", SECTIONS[lang][2]
                )
                self.assertIn(mark, example, (lang, skill))
        self.assertIn("keine echten Screenshots", read("README.md"))
        self.assertIn("no real screenshots", read("README.en.md"))

    def test_installation_pages_name_the_manager_contract_marketplace_and_the_plugin_and_do_not_claim_an_import(
        self,
    ):
        for lang in ("de", "en"):
            text = read(f".plugins/plugin-manager/docs/{lang}/installation.md")
            for needle in (
                "https://github.com/draftm0de/ai.plugins",
                "website-manager@draftmode-ai-plugins",
                "draftmode-ai-plugins",
            ):
                self.assertIn(needle, text)
            for heading in ("### Claude", "### Codex"):
                self.assertIn(heading, text)
            self.assertNotIn(" website@", text)


class LaunchJsonIgnoreStatement(unittest.TestCase):
    """The plugin adds no ignore rule for .claude/launch.json, so the texts must not claim the file is git-ignored."""

    FILES = ("skills/_shared/references/interfaces.md", "skills/preview/references/preview.md")

    def test_no_blanket_claim_that_launch_json_is_git_ignored(self):
        for rel in self.FILES:
            for line in read(rel).splitlines():
                if "launch.json" in line:
                    self.assertNotRegex(line, r"(?i)\bno \(ignored|git-ignored,", rel)
                    self.assertNotRegex(line, r"(?i)launch\.json`? is git-ignored", rel)

    def test_texts_say_it_depends_on_the_project_and_the_plugin_adds_no_rule(self):
        for rel in self.FILES:
            text = read(rel)
            self.assertRegex(text, r"(?i)depends on the website project", rel)
            self.assertRegex(text, r"(?i)plugin adds no|adds none", rel)

    def test_setup_and_templates_really_add_no_launch_json_ignore_rule(self):
        for path in list((ROOT / "skills" / "setup").rglob("*")):
            if (
                path.is_file()
                and path.suffix in (".py", ".tpl", ".json", ".md", ".mjs")
                and "references" not in path.parts
            ):
                text = path.read_text(encoding="utf-8", errors="replace")
                if ".gitignore" in path.name or "gitignore" in text.lower():
                    self.assertNotIn(".claude/launch.json", text, path.as_posix())


if __name__ == "__main__":
    unittest.main()
