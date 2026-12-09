"""R34: the dot-named files of the shipped payload. Source-side check only; the package itself is built by the marketplace."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
DOT_TEMPLATE_NAMES = {".gitignore.tpl"}
IGNORED = {"__pycache__", ".DS_Store"}


def shipped():
    return [
        p.relative_to(SKILLS)
        for p in SKILLS.rglob("*")
        if not IGNORED & set(p.relative_to(SKILLS).parts)
    ]


class DotFiles(unittest.TestCase):
    def test_dot_names_are_only_the_template_file_below_a_templates_folder(self):
        dotted = [p for p in shipped() if any(part.startswith(".") for part in p.parts)]
        for path in dotted:
            self.assertIn("templates", path.parts[1:-1], path.as_posix())
            self.assertIn(path.name, DOT_TEMPLATE_NAMES, path.as_posix())
            self.assertFalse(
                [part for part in path.parts[:-1] if part.startswith(".")], path.as_posix()
            )
            self.assertTrue((SKILLS / path).is_file(), path.as_posix())

    def test_the_template_file_exists(self):
        template = SKILLS / "setup" / "templates" / "astro-static"
        self.assertTrue((template / ".gitignore.tpl").is_file())

    def test_a_new_website_gets_no_form_script(self):
        scripts = SKILLS / "setup" / "templates" / "astro-static" / "src" / "scripts"
        self.assertEqual(sorted(p.name for p in scripts.iterdir()), ["site.ts"])
        self.assertNotIn("import './form'", (scripts / "site.ts").read_text(encoding="utf-8"))

    def test_no_key_or_environment_files_in_the_sources(self):
        for path in shipped():
            self.assertNotIn(path.suffix, (".pem", ".key"), path.as_posix())
            self.assertFalse(path.name.startswith(".env"), path.as_posix())
