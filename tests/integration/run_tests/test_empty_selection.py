"""A selection without a single test fails; one empty layer beside layers with tests is only reported as NOT RUN.

The real runner is copied into a fictional repository, so that its layers hold exactly what a case puts there."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ONE_TEST = """import unittest


class Fictional(unittest.TestCase):
    def test_nothing(self):
        pass
"""


class EmptySelection(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        (self.root / "scripts").mkdir()
        shutil.copy(ROOT / "scripts/run_tests.py", self.root / "scripts")
        for part in ("scripts", "messages"):
            shutil.copytree(
                ROOT / "skills/_shared" / part,
                self.root / "skills/_shared" / part,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        (self.root / "tests").mkdir()
        (self.root / "tests/__init__.py").touch()

    def add_test(self, layer):
        folder = self.root / "tests" / layer
        folder.mkdir()
        (folder / "__init__.py").touch()
        (folder / "test_fictional.py").write_text(ONE_TEST)

    def run_tests(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(self.root / "scripts/run_tests.py"), *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def test_every_selection_without_a_test_fails(self):
        for args in (
            (),
            ("--list",),
            ("--kind", "unit"),
            ("--kind", "native"),
            ("--kind", "native", "--list"),
            ("--group", "absent"),
            ("--group", "absent", "--list"),
            ("--kind", "native", "--group", "absent"),
            ("--kind", "native", "--group", "absent", "--list"),
        ):
            with self.subTest(args=args):
                done = self.run_tests(*args)
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertIn("NOT RUN", done.stdout)

    def test_one_empty_layer_is_only_reported_while_another_layer_has_tests(self):
        self.add_test("unit")
        for args in ((), ("--list",)):
            with self.subTest(args=args):
                done = self.run_tests(*args)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertIn("NOT RUN: no tests configured for integration", done.stdout)
                self.assertIn("NOT RUN: no tests configured for contracts", done.stdout)


if __name__ == "__main__":
    unittest.main()
