"""The message catalogue against docs/standards/messages.md: every entry has the layout in every language without technical
words, every code the scripts raise has an entry with all its facts, and no entry is unused (R7)."""

import ast
import re
import string
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
sys.path.insert(0, str(SKILLS / "_shared" / "scripts"))

import messages_base  # noqa: E402
import website_messages  # noqa: E402

OWN = {
    code: entry
    for code, entry in website_messages.CATALOGUE.items()
    if code not in messages_base.BASE_CATALOGUE
}
GIVEN = {"plugin", "skill"}  # filled by render_failure, not by the raise site
TECHNICAL = re.compile(
    r"(?i)\b(exit|traceback|json|schema|evidence|hash(es|wert)?|lock(file)?|manifest(s)?|migration(en)?|script(s)?|"
    r"skript(e|en)?|helper|generator|stdout|stderr|sha\d*)\b"
)
SOURCES = [
    p
    for p in sorted(SKILLS.rglob("*.py"))
    if "templates" not in p.parts and p.name not in ("messages_base.py", "operator_language.py")
]


def placeholders(text):
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def needed(entry, languages=messages_base.LANGUAGES):
    """Every fact an entry uses: in its cause, its fix and its commands."""
    texts = [
        entry[key][language] for key in ("cause", "fix") for language in languages
    ] + entry.get("commands", [])
    return set().union(*(placeholders(t) for t in texts)) - GIVEN


def raise_sites(function):
    """(file, line, code, keyword names or None) of every call `function('CODE', ...)` in the runtime."""
    found = []
    for path in SOURCES:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (
                isinstance(node, ast.Call)
                and getattr(node.func, "id", getattr(node.func, "attr", None)) == function
                and node.args
            ):
                continue
            codes = [
                c.value
                for c in ast.walk(node.args[0])
                if isinstance(c, ast.Constant) and isinstance(c.value, str) and c.value.isupper()
            ]
            spread = any(k.arg is None for k in node.keywords)
            for code in codes:
                found.append(
                    (
                        path.name,
                        node.lineno,
                        code,
                        None if spread else {k.arg for k in node.keywords},
                    )
                )
    return found


class CatalogueTests(unittest.TestCase):
    def test_every_entry_has_the_layout_in_both_languages_without_technical_words(self):
        for code, entry in OWN.items():
            for language in messages_base.LANGUAGES:
                facts = {name: "x" for name in needed(entry)}
                text = website_messages.message(
                    website_messages.Failure(code, **facts), language, "p", "s"
                )
                paragraphs = text.split("\n\n")
                if entry.get(
                    "commands"
                ):  # the request ends with a colon, the commands stand in one bash block
                    self.assertEqual(len(paragraphs), 4, (code, language, text))
                    self.assertTrue(paragraphs[1].endswith(":"), (code, language, text))
                    block = paragraphs.pop(2)
                    self.assertEqual(
                        block,
                        "```bash\n"
                        + "\n".join(line.format(**facts) for line in entry["commands"])
                        + "\n```",
                        code,
                    )
                    self.assertFalse(any("\n" in p for p in paragraphs), (code, language, text))
                else:
                    self.assertEqual(len(paragraphs), 2, (code, language, text))
                    self.assertFalse(any("\n" in p for p in paragraphs), (code, language, text))
                self.assertNotRegex(text, r"[{}]", (code, language))
                self.assertTrue(
                    paragraphs[1].startswith("Please " if language == "en" else "Bitte "),
                    (code, language, text),
                )
                for key in ("cause", "fix"):
                    wording = entry[key][language]
                    plain = re.sub(r"\{\w+\}|\S*\.(json|gitignore)\S*|/\S+", " ", wording)
                    self.assertIsNone(TECHNICAL.search(plain), (code, language, wording))
                    self.assertFalse(wording.endswith("."), (code, language, wording))
                if language == "de":
                    self.assertNotRegex(
                        entry["cause"]["de"] + " " + entry["fix"]["de"],
                        r"\b(Sie|Ihr|Ihre|Ihren|Ihnen)\b",
                        code,
                    )

    def test_every_raised_code_has_an_entry_and_receives_its_facts(self):
        for file, line, code, keywords in raise_sites("Failure") + raise_sites("Conflict"):
            self.assertIn(code, website_messages.CATALOGUE, f"{file}:{line}")
            if keywords is None:
                continue
            entry = website_messages.CATALOGUE[code]
            self.assertLessEqual(needed(entry), keywords, f"{file}:{line} {code}")

    def test_every_question_has_a_wording_in_both_languages(self):
        for file, line, code, keywords in raise_sites("Ask"):
            self.assertIn(code, website_messages.QUESTIONS, f"{file}:{line}")
        for code, entry in website_messages.QUESTIONS.items():
            self.assertEqual(set(entry), set(messages_base.LANGUAGES), code)

    def test_no_entry_is_unused(self):
        used = {
            code
            for _, _, code, _ in raise_sites("Failure")
            + raise_sites("Conflict")
            + raise_sites("Ask")
        }
        self.assertEqual(sorted((set(OWN) | set(website_messages.QUESTIONS)) - used), [])

    def test_causes_name_no_setting_option_or_decision_word(self):
        """Field names and words a person must type belong in the request, not in the cause."""
        both = re.compile(
            r"--[a-z]|\b(wont-do|site_language|visitor_action|design_direction|seo|a11y)\b"
        )
        german = re.compile(
            r"\b(approved|deferred|proposed|created|adopted|create|adopt|open|passed|failed|none|unknown|and)\b"
        )
        for code, entry in OWN.items():
            if code == "NOT_AVAILABLE":  # names the very call the person made
                continue
            for language in messages_base.LANGUAGES:
                cause = re.sub(r"\S*[./]\S*(?<![.,:;])", " ", entry["cause"][language])
                self.assertIsNone(both.search(cause), (code, language, cause))
            self.assertIsNone(german.search(entry["cause"]["de"]), (code, entry["cause"]["de"]))
        for code in (
            "SITE_LIST_UNKNOWN_SETTING",
            "SITE_LIST_MISSING_SETTING",
            "SITE_LIST_BAD_VALUE",
        ):
            self.assertNotIn(
                "name", set().union(*(placeholders(t) for t in OWN[code]["cause"].values())), code
            )

    def test_a_named_setup_call_has_both_call_forms(self):
        for code, entry in OWN.items():
            for language in messages_base.LANGUAGES:
                text = entry["fix"][language]
                self.assertNotRegex(
                    text, r"(?<![:$/\w])setup (verify|adopt|create|plan)\b", (code, language)
                )

    def test_values_of_the_plugin_are_worded_in_the_language_of_the_message(self):
        failure = website_messages.Failure(
            "APPLY_NOT_APPROVED", value="SEO-001", status=website_messages.term("deferred")
        )
        self.assertIn("zurückgestellt ist", website_messages.message(failure, "de", "p", "review"))
        self.assertIn("is deferred", website_messages.message(failure, "en", "p", "review"))
        failure = website_messages.Failure(
            "BRIEF_OPEN_FIELDS", value=website_messages.terms(["site_language", "visitor_action"])
        )
        self.assertIn(
            "Sprache der Website, gewünschte Aktion der Besucher",
            website_messages.message(failure, "de", "p", "brief"),
        )
        self.assertNotIn("_", website_messages.cause(failure, "en"))

    def test_every_named_point_is_worded_in_both_languages_and_used(self):
        source = "".join(
            path.read_text(encoding="utf-8")
            for path in SOURCES
            if path.name != "website_messages.py"
        )
        used = set(re.findall(r"""_point\([\s\S]*?,\s*["']([A-Z_]{4,})["']""", source))
        self.assertEqual(sorted(used), sorted(website_messages.POINTS))
        for code, entry in website_messages.POINTS.items():
            self.assertEqual(set(entry), set(messages_base.LANGUAGES), code)
            for language, wording in entry.items():
                self.assertIsNone(
                    TECHNICAL.search(re.sub(r"\{\w+\}", " ", wording)), (code, language, wording)
                )
                self.assertFalse(wording.endswith("."), (code, language))

    def test_no_request_points_to_something_the_message_does_not_name(self):
        for code, entry in OWN.items():
            text = entry["fix"]["en"]
            self.assertNotRegex(
                text,
                r"named points|reported (problem|error|findings)|the reason in the report|folder that (begin|edit) named",
                code,
            )


if __name__ == "__main__":
    unittest.main()
