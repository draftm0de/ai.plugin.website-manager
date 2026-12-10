"""R47: pictures for drafts. The real script runs unchanged; `codex` is a fake shell script on the PATH (no network, no
model, no quota). Fictional bytes with real file signatures."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from messages_base import Failure
from site_common import flowstate, media
from site_common.context import Context

from tests.support import flow_helpers as f
from tests.support import setup_paths as sp
from tests.support.context import CONTEXT

SITE = f.SITE
SCRIPT = sp.ROOT / "skills/_shared/scripts/image_assets.py"
PNG = b"\x89PNG\r\n\x1a\n" + b"fictional picture"
YES = "Ja, erzeuge ein Bild."


def fake_codex(body):
    """A folder with an executable `codex`; `body` is its shell text, run in the folder given with -C."""
    folder = Path(tempfile.mkdtemp()).resolve()
    script = folder / "codex"
    script.write_text(
        '#!/bin/sh\nwhile [ "$1" != "-C" ]; do shift; done\ncd "$2"\necho "$*" >> "$CODEX_LOG"\n'
        + body
        + "\n"
    )
    script.chmod(0o755)
    return folder


MAKES = "printf '\\211PNG\\r\\n\\032\\nfictional picture' > image.png"


def run(root, *args, codex=None):
    log = root.parent / (root.name + ".codex.log")
    env = {
        "PATH": (f"{codex}:" if codex else "") + "/usr/bin:/bin",
        "CODEX_LOG": str(log),
        "HOME": str(root),
        "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
    }
    done = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(SCRIPT),
            *args,
            "--site",
            SITE,
            "--root",
            str(root),
            "--language",
            "de",
        ],
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )
    return done.returncode, done.stdout, done.stderr, log


def generate(root, codex, statement=YES):
    return run(
        root,
        "generate",
        "--name",
        "hero",
        "--alt",
        "Behandlung mit Band",
        "--description",
        "eine Behandlung",
        "--statement",
        statement,
        codex=codex,
    )


def page_with(image, label=True):
    shown = f'<img src="assets/{image}" alt="Behandlung">' + (
        "<p data-demo-image>KI-Demobild</p>" if label else ""
    )
    return f.page_a(extra=f"<figure>{shown}</figure>")


def drafted(root, label=True):
    """A registered revision whose variant A shows a generated picture."""
    out = json.loads(generate(root, fake_codex(MAKES))[1])
    flowstate.design_new(CONTEXT, root, SITE)
    code, copied, err, _ = run(root, "use", "--image", out["image"], "--into", "1")
    assert code == 0, err
    f.write_variants(root, 1, a=page_with(out["image"], label), names=("A",))
    return out["image"]


class GenerateTests(unittest.TestCase):
    def test_a_generated_picture_lands_in_the_library_outside_git(self):
        root = f.confirmed_project()
        code, out, err, log = generate(root, fake_codex(MAKES))
        self.assertEqual(code, 0, err)
        result = json.loads(out)
        self.assertRegex(result["image"], r"^ki-hero-[0-9a-f]{12}\.png$")
        self.assertEqual((root / result["path"]).read_bytes(), PNG)
        self.assertTrue(result["path"].startswith(f".drafts/{SITE}/images/"))
        self.assertEqual((root / ".drafts/.gitignore").read_text(), "*\n")
        self.assertIn("eine Behandlung", log.read_text())

    def test_nothing_is_generated_without_the_persons_yes(self):
        root = f.confirmed_project()
        code, _, err, log = generate(root, fake_codex(MAKES), statement=" ")
        self.assertEqual(code, 1)
        self.assertIn("ausdrückliche Aussage", err)
        self.assertFalse(log.exists())
        self.assertFalse((root / ".drafts").exists())

    def test_without_codex_or_without_a_picture_nothing_is_stored(self):
        root = f.confirmed_project()
        for codex, said in (
            (None, "nicht installiert"),
            (fake_codex("exit 0"), "kein Bild"),
            (fake_codex("echo text > image.png"), "kein Bild"),
            (fake_codex(MAKES + "; exit 3"), "kein Bild"),
        ):
            with self.subTest(said=said):
                code, _, err, _ = generate(root, codex)
                self.assertEqual(code, 1)
                self.assertIn(said, err)
        self.assertFalse((root / ".drafts").exists())

    def test_an_own_photo_is_taken_over_and_its_source_stays(self):
        root = f.confirmed_project()
        photo = Path(tempfile.mkdtemp()) / "praxis.jpg"
        photo.write_bytes(b"\xff\xd8\xff fictional")
        code, out, err, _ = run(
            root, "add", "--file", str(photo), "--name", "praxis", "--alt", "Behandlungsraum"
        )
        self.assertEqual(code, 0, err)
        self.assertRegex(json.loads(out)["image"], r"^foto-praxis-[0-9a-f]{12}\.jpg$")
        self.assertEqual(photo.read_bytes(), b"\xff\xd8\xff fictional")
        listed = json.loads(run(root, "list")[1])["images"]
        self.assertEqual([(i["origin"], i["alt"]) for i in listed], [("own", "Behandlungsraum")])


class DraftTests(unittest.TestCase):
    def test_a_generated_picture_needs_a_visible_demo_label(self):
        root = f.confirmed_project()
        drafted(root, label=False)
        with self.assertRaises(Failure) as stop:
            flowstate.design_register(CONTEXT.texts, root, SITE, 1)
        self.assertIn("data-demo-image", stop.exception.facts["detail"])

    def test_a_page_loads_only_pictures_stored_beside_it(self):
        root = f.confirmed_project()
        flowstate.design_new(CONTEXT, root, SITE)
        for extra in (
            '<img src="assets/ki-hero-000000000000.png" alt="x">',
            '<img src="../x.png" alt="x">',
            '<div style="background:url(hero.jpg)">x</div>',
        ):
            f.write_variants(root, 1, a=f.page_a(extra=extra), names=("A",))
            with self.assertRaises(Failure) as stop:
                flowstate.design_register(CONTEXT.texts, root, SITE, 1)
            self.assertIn("no image of the library", stop.exception.facts["detail"], extra)

    def test_a_registered_revision_keeps_its_pictures(self):
        root = f.confirmed_project()
        image = drafted(root)
        flowstate.design_register(CONTEXT.texts, root, SITE, 1)
        code, _, err, _ = run(root, "use", "--image", image, "--into", "1")
        self.assertEqual(code, 1)
        self.assertIn("Entwurfsrunde 1", err)
        (root / ".drafts" / SITE / "designs/r001/assets" / image).write_bytes(PNG + b"other")
        self.assertEqual(flowstate.derive(CONTEXT, root, SITE)["design"]["state"], "damaged")

    def test_building_copies_the_pictures_into_the_website_and_overwrites_nothing(self):
        root = f.confirmed_project()
        image = drafted(root)
        flowstate.design_register(CONTEXT.texts, root, SITE, 1)
        flowstate.design_approve(CONTEXT, root, SITE, 1, "A", "Revision 1 A bauen")
        target = root / "sites" / SITE / "public/design" / image
        target.parent.mkdir(parents=True)
        target.write_bytes(b"own file")
        with self.assertRaises(Failure) as stop:
            flowstate.implement_start(CONTEXT, root, SITE)
        self.assertEqual((stop.exception.code, target.read_bytes()), ("IMAGE_TAKEN", b"own file"))
        target.unlink()
        started = flowstate.implement_start(CONTEXT, root, SITE)
        self.assertEqual((started["images"], target.read_bytes()), ([f"/design/{image}"], PNG))
        self.assertEqual(
            flowstate.implement_start(CONTEXT, root, SITE)["images"], [f"/design/{image}"]
        )


class FontTests(unittest.TestCase):
    def prepared(self):
        root = f.confirmed_project()
        flowstate.design_new(CONTEXT, root, SITE)
        code, out, err, _ = run(root, "font", "--family", "archivo", "--into", "1")
        self.assertEqual(code, 0, err)
        return root, json.loads(out)

    def test_a_shipped_font_comes_with_its_licence_and_a_style_rule(self):
        root, result = self.prepared()
        assets = root / ".drafts" / SITE / "designs/r001/assets"
        self.assertRegex(result["reference"], r"^assets/font-archivo-[0-9a-f]{12}\.ttf$")
        self.assertEqual(
            (assets.parent / result["reference"]).read_bytes()[:4], b"\x00\x01\x00\x00"
        )
        self.assertIn("SIL Open Font License", (assets / "font-archivo-OFL.txt").read_text())
        self.assertIn(result["reference"], result["style_rule"])

    def test_every_offered_font_is_shipped_and_an_unknown_one_is_refused(self):
        for family in ("archivo", "fraunces", "manrope"):
            self.assertTrue((CONTEXT.fonts / f"{family}.ttf").is_file(), family)
            self.assertIn(
                "SIL Open Font License", (CONTEXT.fonts / f"{family}-OFL.txt").read_text(), family
            )
        root, _ = self.prepared()
        code, _, err, _ = run(root, "font", "--family", "../x", "--into", "1")
        self.assertEqual(code, 1)
        self.assertIn("kein Schriftname", err)

    def test_a_used_font_is_built_into_the_website_with_its_licence(self):
        root, result = self.prepared()
        page = f.page_a().replace("<style>", "<style>" + result["style_rule"])
        f.write_variants(root, 1, a=page, names=("A",))
        flowstate.design_register(CONTEXT.texts, root, SITE, 1)
        flowstate.design_approve(CONTEXT, root, SITE, 1, "A", "Revision 1 A bauen")
        name = result["reference"].split("/")[1]
        self.assertEqual(
            flowstate.implement_start(CONTEXT, root, SITE)["images"], [f"/design/{name}"]
        )
        public = root / "sites" / SITE / "public/design"
        self.assertEqual(
            sorted(p.name for p in public.iterdir()), sorted([name, "font-archivo-OFL.txt"])
        )


METADATA = """name: "Demo Serif"
fonts {
  name: "Demo Serif"
  style: "italic"
  weight: 400
  filename: "DemoSerif-Italic.ttf"
}
fonts {
  name: "Demo Serif"
  style: "normal"
  weight: 400
  filename: "DemoSerif[wght].ttf"
}
axes {
  tag: "wght"
  min_value: 300.0
  max_value: 800.0
}
"""
FONT = b"\x00\x01\x00\x00 fictional font"


class DownloadTests(unittest.TestCase):
    """The real function with a local folder as the font collection (context), so nothing goes over the network."""

    def source(self, **files):
        folder = Path(tempfile.mkdtemp()).resolve()
        (folder / "demoserif").mkdir()
        content = {
            "METADATA.pb": METADATA.encode(),
            "DemoSerif[wght].ttf": FONT,
            "OFL.txt": b"SIL Open Font License",
        }
        content.update(files)
        for name, raw in content.items():
            if raw is not None:
                (folder / "demoserif" / name).write_bytes(raw)
        return Context(CONTEXT.root, CONTEXT.plugin, folder.as_uri())

    def prepared(self):
        root = f.confirmed_project()
        flowstate.design_new(CONTEXT, root, SITE)
        return root, root / ".drafts" / SITE / "designs/r001/assets"

    def test_another_free_font_is_saved_with_its_licence_and_named(self):
        root, assets = self.prepared()
        result = media.font(self.source(), root, SITE, "Demo Serif", "1")
        self.assertEqual(
            (result["family"], result["downloaded"], result["size"]),
            ("Demo Serif", True, len(FONT)),
        )
        self.assertEqual((assets.parent / result["reference"]).read_bytes(), FONT)
        self.assertEqual((assets / "font-demoserif-OFL.txt").read_bytes(), b"SIL Open Font License")
        self.assertIn("font-weight:300 800", result["style_rule"])
        self.assertNotIn("://", result["style_rule"])

    def test_a_failed_or_incomplete_download_saves_nothing(self):
        for broken in (
            {"METADATA.pb": None},
            {"OFL.txt": None},
            {"DemoSerif[wght].ttf": b"<html>"},
            {"METADATA.pb": METADATA.replace("DemoSerif[wght].ttf", "../../x.ttf").encode()},
        ):
            root, assets = self.prepared()
            with self.subTest(broken=list(broken)), self.assertRaises(Failure) as stop:
                media.font(self.source(**broken), root, SITE, "Demo Serif", "1")
            self.assertEqual(stop.exception.code, "FONT_NOT_LOADED")
            self.assertFalse(assets.exists())

    def test_the_default_collection_is_the_free_part_of_google_fonts(self):
        self.assertEqual(
            Context(CONTEXT.root).font_source,
            "https://raw.githubusercontent.com/google/fonts/main/ofl",
        )


if __name__ == "__main__":
    unittest.main()
