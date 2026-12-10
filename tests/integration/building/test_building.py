"""R69: writing an approved design into the website. Real functions on fictional projects; `npm` is a fake shell script."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from messages_base import Failure
from site_common import building, flowstate

from tests.support import flow_helpers as f
from tests.support.context import CONTEXT

SITE = f.SITE
HYBRID = {
    "structure": "hybrid",
    "pages": [
        {"path": "/", "title": "Start", "template": "start"},
        {"path": "/ruecken/", "title": "Rücken", "template": "detail"},
    ],
}
PAGE = "---\n---\n<h1>Rücken</h1>\n"


def status(root):
    return flowstate.derive(CONTEXT, root, SITE)


def site(root):
    return root / "sites" / SITE


def hybrid_approved():
    root = f.confirmed_project()
    flowstate.plan_set(root, SITE, HYBRID, "Hybrid.")
    flowstate.design_new(CONTEXT, root, SITE)
    folder = f.write_variants(root, 1, names=("A",))
    (folder / "A.detail.html").write_text(f.page_b())
    flowstate.design_register(CONTEXT.texts, root, SITE, 1)
    flowstate.design_approve(CONTEXT, root, SITE, 1, "A", "Revision 1 A bauen")
    return root


def snapshot(root):
    return {
        p.relative_to(site(root)).as_posix(): p.read_bytes()
        for p in (site(root) / "src").rglob("*")
        if p.is_file()
    }


class FinishTests(unittest.TestCase):
    def test_a_build_that_changes_only_the_shared_layout_is_done_when_the_start_page_was_part_of_it(
        self,
    ):
        root = hybrid_approved()
        flowstate.implement_start(CONTEXT, root, SITE)
        same = {
            "src/pages/index.astro": f.index_path(root).read_text(),
            "src/pages/ruecken/index.astro": PAGE,
            "src/layouts/BaseLayout.astro": (
                site(root) / "src/layouts/BaseLayout.astro"
            ).read_text()
            + "<!-- menu -->\n",
        }
        building.apply(CONTEXT, root, SITE, f.stage(same))
        self.assertEqual(building.finish(CONTEXT, root, SITE)["state"], "implemented")

    def test_nothing_changed_or_no_start_page_is_not_done(self):
        for files in ({"src/pages/index.astro": None}, {"src/pages/ruecken/index.astro": PAGE}):
            root = hybrid_approved()
            flowstate.implement_start(CONTEXT, root, SITE)
            staged = {
                name: (f.index_path(root).read_text() if text is None else text)
                for name, text in files.items()
            }
            building.apply(CONTEXT, root, SITE, f.stage(staged))
            if "src/pages/index.astro" in staged:
                (site(root) / "src/pages/ruecken").mkdir(parents=True)
                (site(root) / "src/pages/ruecken/index.astro").write_text(PAGE)
            with self.assertRaises(Failure) as stop:
                building.finish(CONTEXT, root, SITE)
            self.assertEqual(stop.exception.code, "PAGE_UNCHANGED", files)


class KeptInStepTests(unittest.TestCase):
    """The language of the pages and the sitemap follow the brief and the page plan; the model never writes them."""

    def apply(self, root, **more):
        flowstate.implement_start(CONTEXT, root, SITE)
        return building.apply(CONTEXT, root, SITE, f.stage(dict(f.changed_index(root), **more)))

    def test_language_and_sitemap_follow_brief_and_plan(self):
        root = hybrid_approved()
        self.assertIn("LANG = 'en'", (site(root) / "src/lib/site.ts").read_text())
        result = self.apply(root, **{"src/pages/ruecken/index.astro": PAGE})
        self.assertEqual(result["kept_in_step"], ["src/lib/site.ts", "src/pages/sitemap.xml.ts"])
        text = (site(root) / "src/lib/site.ts").read_text()
        self.assertIn("export const LANG = 'de';", text)
        self.assertIn("export const LOCALE = 'de_DE';", text)
        sitemap = (site(root) / "src/pages/sitemap.xml.ts").read_text()
        self.assertIn("{ path: '/' }", sitemap)
        self.assertIn("{ path: '/ruecken' }", sitemap)
        self.assertEqual(sitemap.count("path: '/ruecken'"), 1)

    def test_a_page_marked_noindex_stays_out_of_the_sitemap(self):
        root = hybrid_approved()
        self.apply(
            root,
            **{
                "src/pages/ruecken/index.astro": PAGE + '<meta name="robots" content="noindex" />\n'
            },
        )
        self.assertNotIn("/ruecken", (site(root) / "src/pages/sitemap.xml.ts").read_text())

    def test_writing_again_changes_nothing_more_and_keeps_existing_entries(self):
        root = hybrid_approved()
        sitemap = site(root) / "src/pages/sitemap.xml.ts"
        self.apply(root, **{"src/pages/ruecken/index.astro": PAGE})
        sitemap.write_text(
            sitemap.read_text().replace("{ path: '/' },", "{ path: '/' },\n  { path: '/blog' },")
        )
        before = sitemap.read_text()
        again = building.apply(
            CONTEXT, root, SITE, f.stage(f.changed_index(root, "<!-- again -->\n"))
        )
        self.assertEqual(again["kept_in_step"], [])
        self.assertEqual(sitemap.read_text(), before)

    def test_the_model_cannot_stage_these_files(self):
        root = hybrid_approved()
        flowstate.implement_start(CONTEXT, root, SITE)
        for name in ("src/lib/site.ts", "src/pages/sitemap.xml.ts"):
            with self.assertRaises(Failure) as stop:
                building.apply(CONTEXT, root, SITE, f.stage({name: "x"}))
            self.assertEqual(stop.exception.code, "STAGE_OUTSIDE")

    def test_a_change_of_the_person_in_the_site_configuration_stops(self):
        root = hybrid_approved()
        flowstate.implement_start(CONTEXT, root, SITE)
        config = site(root) / "src/lib/site.ts"
        config.write_text(config.read_text() + "// mine\n")
        with self.assertRaises(Failure) as stop:
            building.apply(CONTEXT, root, SITE, f.stage(f.changed_index(root)))
        self.assertEqual(stop.exception.code, "PAGE_CHANGED")

    def test_a_site_without_the_expected_line_is_reported_and_left_alone(self):
        root = hybrid_approved()
        config = site(root) / "src/lib/site.ts"
        config.write_text(config.read_text().replace("export const LANG", "export const SPRACHE"))
        result = self.apply(root)
        self.assertIn("src/lib/site.ts", result["not_kept_in_step"])
        self.assertIn("SPRACHE", config.read_text())


class ApplyTests(unittest.TestCase):
    def test_all_pages_are_written_and_originals_are_kept(self):
        root = hybrid_approved()
        original = f.index_path(root).read_bytes()
        started = flowstate.implement_start(CONTEXT, root, SITE)
        self.assertEqual(list(started["templates"]), ["detail"])
        self.assertIn("src/pages/index.astro", started["existing"])
        self.assertEqual(started["plan"]["structure"], "hybrid")
        result = building.apply(
            CONTEXT,
            root,
            SITE,
            f.stage(dict(f.changed_index(root), **{"src/pages/ruecken/index.astro": PAGE})),
        )
        self.assertEqual((site(root) / "src/pages/ruecken/index.astro").read_text(), PAGE)
        self.assertEqual((root / result["backup"] / "src/pages/index.astro").read_bytes(), original)
        building.apply(
            CONTEXT, root, SITE, f.stage(f.changed_index(root, "<!-- fix -->\n"))
        )  # a repair keeps the first original
        self.assertEqual((root / result["backup"] / "src/pages/index.astro").read_bytes(), original)
        self.assertEqual(building.finish(CONTEXT, root, SITE)["state"], "implemented")
        self.assertEqual(building.finish(CONTEXT, root, SITE)["state"], "unchanged")
        self.assertEqual(status(root)["implementation"]["state"], "done")

    def test_a_page_of_the_plan_that_is_missing_is_named(self):
        root = hybrid_approved()
        flowstate.implement_start(CONTEXT, root, SITE)
        building.apply(CONTEXT, root, SITE, f.stage(f.changed_index(root)))
        with self.assertRaises(Failure) as stop:
            building.finish(CONTEXT, root, SITE)
        self.assertEqual(
            (stop.exception.code, stop.exception.facts["value"]), ("PAGES_MISSING", "/ruecken/")
        )

    def test_a_change_by_the_person_stops_and_nothing_is_written(self):
        root = hybrid_approved()
        flowstate.implement_start(CONTEXT, root, SITE)
        layout = site(root) / "src/layouts/BaseLayout.astro"
        layout.write_text(layout.read_text() + "<!-- mine -->\n")
        before = snapshot(root)
        staged = f.stage(dict(f.changed_index(root), **{"src/layouts/BaseLayout.astro": "neu"}))
        with self.assertRaises(Failure) as stop:
            building.apply(CONTEXT, root, SITE, staged)
        self.assertEqual(stop.exception.code, "PAGE_CHANGED")
        self.assertEqual(snapshot(root), before)

    def test_only_pages_layouts_components_and_styles_are_written(self):
        root = hybrid_approved()
        flowstate.implement_start(CONTEXT, root, SITE)
        before = snapshot(root)
        for relative in (
            "package.json",
            "src/lib/site.ts",
            "astro.config.mjs",
            "src/pages/robots.txt.ts",
            "public/x.png",
        ):
            with self.subTest(relative), self.assertRaises(Failure) as stop:
                building.apply(
                    CONTEXT, root, SITE, f.stage(dict(f.changed_index(root), **{relative: "x"}))
                )
            self.assertEqual(stop.exception.code, "STAGE_OUTSIDE")
        link = Path(f.stage(f.changed_index(root)))
        (link / "src/pages/x.astro").symlink_to(__file__)
        with self.assertRaises(Failure):
            building.apply(CONTEXT, root, SITE, str(link))
        self.assertEqual(snapshot(root), before)

    def test_a_failed_write_restores_what_was_written(self):
        root = hybrid_approved()
        flowstate.implement_start(CONTEXT, root, SITE)
        before = snapshot(root)
        staged = f.stage(dict(f.changed_index(root), **{"src/pages/ruecken/index.astro": PAGE}))
        real = flowstate.write_atomic

        def failing(base, path, data):
            if path.as_posix().endswith("ruecken/index.astro"):
                raise OSError("disk full")
            real(base, path, data)

        with mock.patch.object(flowstate, "write_atomic", failing), self.assertRaises(OSError):
            building.apply(CONTEXT, root, SITE, staged)
        self.assertEqual(snapshot(root), before)

    def test_a_later_change_of_any_written_file_is_reported(self):
        root = hybrid_approved()
        flowstate.implement_start(CONTEXT, root, SITE)
        building.apply(
            CONTEXT,
            root,
            SITE,
            f.stage(dict(f.changed_index(root), **{"src/pages/ruecken/index.astro": PAGE})),
        )
        building.finish(CONTEXT, root, SITE)
        (site(root) / "src/pages/ruecken/index.astro").write_text("mine")
        derived = status(root)
        self.assertEqual(
            (derived["implementation"]["state"], derived["next_step"]),
            ("user-changed", "resolve-user-change"),
        )
        with self.assertRaises(Failure) as stop:
            flowstate.implement_start(CONTEXT, root, SITE)
        self.assertEqual(stop.exception.code, "PAGE_CHANGED")
        self.assertEqual(
            flowstate.implement_start(CONTEXT, root, SITE, accept_current_page=True)["state"],
            "started",
        )
        self.assertEqual((site(root) / "src/pages/ruecken/index.astro").read_text(), "mine")


class PreflightTests(unittest.TestCase):
    """R69: what the check needs is tested before anything is written; nothing is installed and nothing is changed."""

    def approved_and_installed(self):
        """An approved project whose site has what the check needs (the fixture setup installs nothing)."""
        root = f.approved_project()
        (site(root) / "node_modules").mkdir()
        (site(root) / "package-lock.json").write_text("{}\n")
        return root

    def fake_npm(self):
        folder = Path(tempfile.mkdtemp()).resolve()
        (folder / "npm").write_text("#!/bin/sh\nexit 0\n")
        (folder / "npm").chmod(0o755)
        return {"PATH": f"{folder}:/usr/bin:/bin", "TMPDIR": os.environ.get("TMPDIR", "/tmp")}

    def run_flow(self, root, command, *more, env=None):
        done = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(f.FLOW),
                command,
                "--site",
                SITE,
                "--root",
                str(root),
                *more,
            ],
            capture_output=True,
            text=True,
            timeout=60,
            env=env or self.fake_npm(),
        )
        return done.returncode, json.loads(done.stdout)

    def tree(self, root):
        return {
            p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()
        }

    def test_a_prepared_site_is_ready(self):
        root = self.approved_and_installed()
        with mock.patch("site_common.building.shutil.which", return_value="/usr/bin/npm"):
            self.assertEqual(
                building.preflight(CONTEXT, root, SITE), {"state": "ready", "site": SITE}
            )

    def test_each_missing_prerequisite_stops_with_its_own_code(self):
        def no_modules(root):
            shutil.rmtree(site(root) / "node_modules")

        def no_lock(root):
            (site(root) / "package-lock.json").unlink()

        def no_check(root):
            package = json.loads((site(root) / "package.json").read_text())
            del package["scripts"]["check"]
            (site(root) / "package.json").write_text(json.dumps(package))

        def broken(root):
            (site(root) / "package.json").write_text("{")

        for label, damage, code in (
            ("packages", no_modules, "EDIT_NEEDS_PACKAGES"),
            ("lockfile", no_lock, "EDIT_NEEDS_LOCKFILE"),
            ("command", no_check, "EDIT_NEEDS_COMMAND"),
            ("package.json", broken, "EDIT_PACKAGE_UNUSABLE"),
        ):
            with self.subTest(label):
                root = self.approved_and_installed()
                damage(root)
                with (
                    mock.patch("site_common.building.shutil.which", return_value="/usr/bin/npm"),
                    self.assertRaises(Failure) as stop,
                ):
                    building.preflight(CONTEXT, root, SITE)
                self.assertEqual(stop.exception.code, code)

    def test_missing_npm_stops(self):
        root = self.approved_and_installed()
        with (
            mock.patch("site_common.building.shutil.which", return_value=None),
            self.assertRaises(Failure) as stop,
        ):
            building.preflight(CONTEXT, root, SITE)
        self.assertEqual(stop.exception.code, "NPM_MISSING")

    def test_start_and_apply_stop_before_writing_anything(self):
        root = self.approved_and_installed()
        shutil.rmtree(site(root) / "node_modules")
        before = self.tree(root)
        for command, more in (
            ("implement-preflight", ()),
            ("implement-start", ()),
            ("implement-apply", ("--staged", f.stage(f.changed_index(root)))),
        ):
            with self.subTest(command):
                code, report = self.run_flow(root, command, *more)
                self.assertEqual(
                    (code, report["state"], report["code"]),
                    (1, "stop", "EDIT_NEEDS_PACKAGES"),
                    report,
                )
                self.assertIn("npm ci", report["message"])
                self.assertEqual(self.tree(root), before)

    def test_a_prepared_site_passes_the_command_line(self):
        root = self.approved_and_installed()
        self.assertEqual(
            self.run_flow(root, "implement-preflight"), (0, {"state": "ready", "site": SITE})
        )


class CheckTests(unittest.TestCase):
    def check(self, root, script):
        folder = Path(tempfile.mkdtemp()).resolve()
        npm = folder / "npm"
        npm.write_text("#!/bin/sh\n" + script + "\n")
        npm.chmod(0o755)
        done = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(f.FLOW),
                "implement-check",
                "--site",
                SITE,
                "--root",
                str(root),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            env={"PATH": f"{folder}:/usr/bin:/bin", "TMPDIR": os.environ.get("TMPDIR", "/tmp")},
        )
        return json.loads(done.stdout)["state"]

    def test_the_technical_result_is_bound_to_the_written_files(self):
        root = f.approved_project()
        f.build(root)
        self.assertEqual(self.check(root, '[ "$2" = build ] && exit 0; exit 3'), "failed")
        flowstate.record_checks(CONTEXT, root, SITE, "passed", "angesehen")
        self.assertEqual(status(root)["checks"]["technical"], "failed")
        self.assertEqual(self.check(root, "exit 0"), "passed")
        flowstate.record_checks(CONTEXT, root, SITE, "passed", "angesehen")
        self.assertEqual(
            (status(root)["checks"]["technical"], status(root)["next_step"]), ("passed", "done")
        )


if __name__ == "__main__":
    unittest.main()
