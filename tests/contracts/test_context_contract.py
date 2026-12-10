"""R10, R15, standards/coding.md: no location and no plugin name from module globals in the shipped runtime."""

import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANAGED = {"messages_base.py", "operator_language.py"}  # synced by the plugin manager
ALLOWED = (
    re.compile(
        r"sys\.path\.insert\(0, str\(Path\(__file__\)"
    ),  # the entry file locates its own scripts folder
    re.compile(r"for _folder in \(Path\(__file__\)\.resolve\(\)\.parent, "),
    re.compile(
        r"^SHARED = Path\(__file__\)\.resolve\(\)\.parents\[2\] / \"_shared\" / \"scripts\""
    ),
    re.compile(r"context or context_from\(__file__\)$"),
    re.compile(r"^here = Path\(__file__\)\.resolve\(\)$"),
    re.compile(r"^Path\(__file__\)\.resolve\(\)\.parent,$"),  # the same, one element per line
    re.compile(r"^Path\(__file__\)\.resolve\(\)\.parents\[2\] / \"_shared\" / \"scripts\",?$"),
)  # ... and the plugin root of the default context


def runtime():
    """The own runtime. What lies below skills/_plugins comes from another plugin and is tested there."""
    return [
        p
        for p in (ROOT / "skills").rglob("*.py")
        if p.name not in MANAGED and not {"templates", "_plugins"} & set(p.parts)
    ]


class ContextContract(unittest.TestCase):
    def test_the_file_location_is_used_only_by_entry_files_for_imports_and_the_default_context(
        self,
    ):
        for path in runtime():
            text = path.read_text(encoding="utf-8")
            lines = text.splitlines()
            for node in ast.walk(ast.parse(text)):
                if isinstance(node, ast.Name) and node.id == "__file__":
                    line = lines[node.lineno - 1]
                    self.assertTrue(
                        any(p.search(line.split("  #")[0].strip()) for p in ALLOWED),
                        (path.name, line),
                    )
                    self.assertNotEqual(path.parent.name, "site_common", (path.name, line))

    def test_the_plugin_name_is_no_constant_of_the_code(self):
        for path in runtime():
            found = re.findall(
                r"""["']website-manager(?![-\w]*-optimize)[^"'\n]*["']""",
                path.read_text(encoding="utf-8"),
            )
            self.assertEqual(found, [], path.name)


if __name__ == "__main__":
    unittest.main()
