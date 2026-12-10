"""R34: `setup` runs from a copy of the shipped skills/ folder alone and delivers the dot-named skeleton templates
(fictional project, fake node and npm, no network, no git). Which files a package contains is decided by the marketplace of the
plugin; tests/contracts/test_template_files.py checks the source side."""

import json
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FAKE_NPM = """#!/bin/sh
case "$1" in
  install) echo '{"fake": true}' > package-lock.json; mkdir -p node_modules ;;
  run) if [ "$2" = build ]; then mkdir -p dist; echo '<html></html>' > dist/index.html; fi ;;
esac
exit 0
"""


class SetupFromCopyTests(unittest.TestCase):
    def test_setup_runs_from_a_copy_of_the_skills_and_creates_the_skeleton(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp).resolve()
            package, project, fakebin = tmp / "package with space", tmp / "project", tmp / "bin"
            shutil.copytree(
                ROOT / "skills", package / "skills", ignore=shutil.ignore_patterns("__pycache__")
            )
            project.mkdir()
            fakebin.mkdir()
            npm = fakebin / "npm"
            npm.write_text(FAKE_NPM)
            npm.chmod(npm.stat().st_mode | stat.S_IXUSR)
            node = fakebin / "node"  # setup checks that Node is there before it installs
            node.write_text("#!/bin/sh\nexit 0\n")
            node.chmod(node.stat().st_mode | stat.S_IXUSR)
            env = {"PATH": f"{fakebin}:/usr/bin:/bin", "HOME": str(tmp)}
            script = package / "skills/setup/scripts/site_setup.py"
            done = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(script),
                    "create",
                    "physio-wien",
                    "--type",
                    "astro-static",
                    "--domain",
                    "demo-a.com",
                    "--root",
                    str(project),
                    "--build",
                    "--json",
                ],
                capture_output=True,
                text=True,
                env=env,
                cwd=tmp,
                timeout=120,
            )
            result = json.loads(done.stdout)
            self.assertEqual(
                (done.returncode, result["state"]), (0, "created"), done.stdout + done.stderr
            )
            self.assertEqual(
                {k: v["exit"] for k, v in result["verification"].items()},
                {"install": 0, "build": 0, "check": 0},
            )
            site = project / "sites/physio-wien"
            self.assertTrue((site / ".gitignore").is_file())
            ignore = (site / ".gitignore").read_text()
            for entry in ("dist", "node_modules", ".astro"):
                self.assertIn(entry, ignore)
            manifest = json.loads((project / ".project/specs/website.json").read_text())
            self.assertEqual(manifest["version"], 2)
            self.assertEqual(manifest["components"][0]["domain"], "demo-a.com")
            record = json.loads((project / ".project/specs/website.managed.json").read_text())
            self.assertIn(".gitignore", record["sites"]["physio-wien"]["files"])
            self.assertFalse((project / ".git").exists())  # local work needs no git
            self.assertEqual(list(package.rglob("__pycache__")), [])  # the package stayed untouched


if __name__ == "__main__":
    unittest.main()
