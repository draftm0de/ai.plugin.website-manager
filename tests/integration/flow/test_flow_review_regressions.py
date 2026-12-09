"""Regression tests for the independent review of the guided flow: nested state validation, history safety, new vs. incomplete projects,
safe resumption of an implementation, integrity of the comparison page. Fictional projects, no network."""

import json
import unittest

from messages_base import Failure
from site_common import building, flowstate

from tests.support import flow_helpers as f
from tests.support import setup_helpers as h
from tests.support.context import CONTEXT

SITE = f.SITE


def status(root):
    return flowstate.derive(CONTEXT, root, SITE)


def record_path(root):
    return root / ".project/sites" / SITE / "flow.json"


def mutate(root, fn):
    path = record_path(root)
    data = json.loads(path.read_text())
    fn(data)
    path.write_text(json.dumps(data, indent=2))
    return path.read_bytes()


class NestedStateValidationTests(unittest.TestCase):
    def check_unreadable(self, root, raw):
        derived = status(root)
        self.assertEqual(
            (derived["state"], derived["next_step"]),
            ("unreadable", "report-damaged-state"),
            derived,
        )
        before = h.snapshot(root)
        for call in (
            lambda: flowstate.brief_save(root, SITE, f.brief(tone=f.field("anders"))),
            lambda: flowstate.design_new(CONTEXT, root, SITE),
            lambda: flowstate.design_feedback(root, SITE, "x"),
            lambda: flowstate.design_approve(CONTEXT, root, SITE, 1, "A", "ja"),
            lambda: flowstate.implement_start(CONTEXT, root, SITE),
        ):
            with self.assertRaises(Failure):
                call()
        self.assertEqual(h.snapshot(root), before)
        self.assertEqual(record_path(root).read_bytes(), raw)

    def test_damaged_nested_values_are_diagnosed_and_kept(self):
        cases = {
            "brief revision is a string": lambda d: d["brief"].update(revision="1"),
            "confirmed is a list": lambda d: d["brief"].update(confirmed=[]),
            "confirmed revision above brief revision": lambda d: d["brief"]["confirmed"].update(
                revision=9
            ),
            "confirmed sha not a sha": lambda d: d["brief"]["confirmed"].update(sha256="zz"),
            "revisions not numbered": lambda d: d["design"]["revisions"][0].update(revision=3),
            "variants is a list": lambda d: d["design"]["revisions"][0].update(variants=[]),
            "variant file mismatch": lambda d: d["design"]["revisions"][0]["variants"]["A"].update(
                file="evil.html"
            ),
            "variant without hash": lambda d: d["design"]["revisions"][0]["variants"]["B"].pop(
                "sha256"
            ),
            "comparison hash missing": lambda d: d["design"]["revisions"][0].pop(
                "comparison_sha256"
            ),
            "unknown key": lambda d: d["design"]["revisions"][0].update(extra=1),
            "approval of a missing revision": lambda d: d["design"].update(
                approval={
                    "revision": 5,
                    "variant": "A",
                    "variant_sha256": "0" * 64,
                    "brief_sha256": "0" * 64,
                    "statement": "ja",
                    "index_sha256_at_approval": None,
                }
            ),
            "approval hash differs": lambda d: d["design"].update(
                approval={
                    "revision": 1,
                    "variant": "A",
                    "variant_sha256": "1" * 64,
                    "brief_sha256": d["design"]["revisions"][0]["brief_sha256"],
                    "statement": "ja",
                    "index_sha256_at_approval": None,
                }
            ),
            "implementation of a missing variant": lambda d: d.update(
                implementation={
                    "status": "started",
                    "approval_revision": 1,
                    "variant": "Z",
                    "variant_sha256": "0" * 64,
                    "base_sha256": None,
                    "result_sha256": None,
                }
            ),
            "done without result": lambda d: d.update(
                implementation={
                    "status": "done",
                    "approval_revision": 1,
                    "variant": "A",
                    "variant_sha256": d["design"]["revisions"][0]["variants"]["A"]["sha256"],
                    "base_sha256": None,
                    "result_sha256": None,
                }
            ),
            "checks without implementation": lambda d: d.update(
                checks={
                    "for_sha256": "0" * 64,
                    "technical": "passed",
                    "visual": "passed",
                    "visual_note": "x",
                }
            ),
            "checks with an invalid word": lambda d: d.update(checks="done"),
        }
        for label, change in cases.items():
            with self.subTest(label):
                root = f.with_variants()
                raw = mutate(root, change)
                self.check_unreadable(root, raw)

    def test_non_integer_numbers_booleans_nulls_and_wrong_containers_are_diagnosed(self):
        revision_cases = {}
        for label, bad in (
            ("float", 1.0),
            ("boolean", True),
            ("null", None),
            ("string", "1"),
            ("list", [1]),
            ("object", {"n": 1}),
        ):
            revision_cases[f"revisions[0].revision {label}"] = (
                lambda b: lambda d: d["design"]["revisions"][0].update(revision=b)
            )(bad)
            revision_cases[f"revisions[0].brief_revision {label}"] = (
                lambda b: lambda d: d["design"]["revisions"][0].update(brief_revision=b)
            )(bad)
            revision_cases[f"brief.revision {label}"] = (
                lambda b: lambda d: d["brief"].update(revision=b)
            )(bad)
            revision_cases[f"confirmed.revision {label}"] = (
                lambda b: lambda d: d["brief"]["confirmed"].update(revision=b)
            )(bad)
            revision_cases[f"schema_version {label}"] = (
                lambda b: lambda d: d.update(schema_version=b)
            )(bad)
        revision_cases.update(
            {
                "brief is a list": lambda d: d.update(brief=[]),
                "design is a list": lambda d: d.update(design=[]),
                "revisions is an object": lambda d: d["design"].update(revisions={}),
                "revisions entry is a list": lambda d: d["design"].update(revisions=[[]]),
                "variants is a string": lambda d: d["design"]["revisions"][0].update(variants="AB"),
                "confirmed is a string": lambda d: d["brief"].update(confirmed="yes"),
                "site is a number": lambda d: d.update(site=3),
            }
        )
        for label, change in revision_cases.items():
            with self.subTest(label):
                root = f.with_variants()
                raw = mutate(root, change)
                self.check_unreadable(root, raw)

    def test_float_revision_one_point_zero_in_particular(self):
        root = f.with_variants()
        raw = mutate(root, lambda d: d["design"]["revisions"][0].update(revision=1.0))
        self.assertIn(b'"revision": 1.0', raw)
        derived = status(root)
        self.assertEqual(derived["state"], "unreadable")
        self.assertTrue(
            any("revision" in p and "integer" in p for p in derived["problems"])
            or "1.0" in " ".join(derived["problems"])
            or "revision" in " ".join(derived["problems"])
        )
        self.check_unreadable(root, raw)

    def test_numeric_fields_of_approval_and_implementation_are_integers(self):
        for label, change in (
            ("approval.revision", lambda d: d["design"]["approval"].update(revision=1.0)),
            (
                "implementation.approval_revision",
                lambda d: d["implementation"].update(approval_revision=1.0),
            ),
        ):
            with self.subTest(label):
                root = f.approved_project()
                flowstate.implement_start(CONTEXT, root, SITE)
                raw = mutate(root, change)
                self.check_unreadable(root, raw)

    def test_an_implementation_of_an_older_format_is_refused_with_its_reason_and_kept(self):
        session = {"folder": "/old/session", "original_sha256": "a" * 64, "writes": 1}
        for label, change, reason in (
            (
                "the old edit_session key",
                lambda d: d["implementation"].update(edit_session=session),
                "unknown key 'edit_session'",
            ),
            (
                "done without the written files",
                lambda d: d["implementation"].pop("files"),
                "without the list of written files",
            ),
            (
                "no files at the start",
                lambda d: d["implementation"].pop("base_files"),
                "missing key 'base_files'",
            ),
        ):
            with self.subTest(label):
                root = f.approved_project()
                f.build(root)
                raw = mutate(root, change)
                self.check_unreadable(root, raw)
                self.assertTrue(
                    any(reason in problem for problem in status(root)["problems"]),
                    status(root)["problems"],
                )

    def test_a_brief_with_non_integer_revision_or_schema_version_is_damaged(self):
        root = f.project()
        flowstate.brief_save(root, SITE, f.brief())
        path = root / ".project/sites" / SITE / "brief.json"
        for label, change in (
            ("revision float", {"revision": 1.0}),
            ("revision bool", {"revision": True}),
            ("schema_version float", {"schema_version": 1.0}),
            ("schema_version bool", {"schema_version": True}),
            ("revision null", {"revision": None}),
        ):
            with self.subTest(label):
                data = json.loads(path.read_text())
                data.update(change)
                path.write_text(json.dumps(data))
                raw = path.read_bytes()
                self.assertEqual(status(root)["brief"]["state"], "damaged")
                with self.assertRaises(Failure):
                    flowstate.brief_save(root, SITE, f.brief(tone=f.field("anders")))
                self.assertEqual(path.read_bytes(), raw)
        self.assertEqual(status(root)["next_step"], "report-damaged-state")

    def test_a_float_manifest_version_is_refused(self):
        root = f.project()
        file = root / ".project/specs/website.json"
        file.write_text(file.read_text().replace('"version": 2', '"version": 2.0'))
        derived = status(root)
        self.assertEqual(
            (derived["setup"]["state"], derived["next_step"]), ("contradictory", "resolve-setup")
        )
        self.assertTrue(
            any("integer 2" in p for p in derived["setup"]["problems"]),
            derived["setup"]["problems"],
        )

    def test_valid_records_stay_valid(self):
        for build in (f.project, f.confirmed_project, f.with_variants, f.approved_project):
            root = build()
            self.assertNotEqual(status(root)["state"], "unreadable")
        root = f.approved_project()
        flowstate.implement_start(CONTEXT, root, SITE)
        self.assertNotEqual(status(root)["state"], "unreadable")


class BriefAndHistoryTests(unittest.TestCase):
    def setUp(self):
        self.root = f.project()
        flowstate.brief_save(self.root, SITE, f.brief())
        self.folder = self.root / ".project/sites" / SITE

    def test_damaged_existing_brief_is_diagnosed_and_not_overwritten(self):
        brief_file = self.folder / "brief.json"
        for label, content in (
            ("array", b"[]"),
            ("string", b'"x"'),
            (
                "bad field",
                json.dumps({"schema_version": 1, "revision": 1, "fields": {"purpose": 3}}).encode(),
            ),
            (
                "wrong revision",
                json.dumps({**json.loads(brief_file.read_text()), "revision": 7}).encode(),
            ),
            ("not json", b"{"),
        ):
            with self.subTest(label):
                brief_file.write_bytes(content)
                derived = status(self.root)
                self.assertEqual(derived["brief"]["state"], "damaged")
                self.assertEqual(derived["next_step"], "report-damaged-state")
                snapshot = h.snapshot(self.root)
                with self.assertRaises(Failure):
                    flowstate.brief_save(self.root, SITE, f.brief(tone=f.field("anders")))
                with self.assertRaises(Failure):
                    flowstate.brief_confirm(self.root, SITE, "ja")
                self.assertEqual(h.snapshot(self.root), snapshot)
                self.assertEqual(brief_file.read_bytes(), content)

    def test_missing_brief_file_with_a_recorded_revision_is_not_recreated(self):
        (self.folder / "brief.json").unlink()
        with self.assertRaises(Failure):
            flowstate.brief_save(self.root, SITE, f.brief())
        self.assertFalse((self.folder / "brief.json").exists())

    def test_existing_history_is_never_overwritten_after_an_interrupted_write(self):
        orphan = self.folder / "brief-history/r002.json"
        orphan.write_text("interrupted: foreign content\n")
        before = orphan.read_bytes()
        with self.assertRaises(Failure) as error:
            flowstate.brief_save(self.root, SITE, f.brief(tone=f.field("anders")))
        self.assertIn("never overwritten", error.exception.facts["detail"])
        self.assertEqual(orphan.read_bytes(), before)
        self.assertEqual(
            json.loads((self.folder / "flow.json").read_text())["brief"]["revision"], 1
        )
        self.assertEqual(json.loads((self.folder / "brief.json").read_text())["revision"], 1)

    def test_identical_orphan_history_completes_the_interrupted_save(self):
        candidate = f.brief(tone=f.field("anders"))
        candidate = {**candidate, "revision": 2}
        (self.folder / "brief-history/r002.json").write_bytes(flowstate.dumps(candidate))
        result = flowstate.brief_save(self.root, SITE, f.brief(tone=f.field("anders")))
        self.assertEqual((result["state"], result["revision"]), ("saved", 2))
        self.assertEqual(json.loads((self.folder / "brief.json").read_text())["revision"], 2)

    def test_brief_json_ahead_of_the_record_is_reported_not_repaired(self):
        data = json.loads((self.folder / "brief.json").read_text())
        data["revision"] = 2
        (self.folder / "brief.json").write_bytes(flowstate.dumps(data))
        self.assertEqual(status(self.root)["brief"]["state"], "damaged")
        raw = (self.folder / "brief.json").read_bytes()
        with self.assertRaises(Failure):
            flowstate.brief_save(self.root, SITE, f.brief())
        self.assertEqual((self.folder / "brief.json").read_bytes(), raw)

    def test_orphan_design_manifest_blocks_registration_without_overwriting(self):
        flowstate.brief_confirm(self.root, SITE, "ja")
        flowstate.direction_choose(self.root, SITE, "Richtung A", "A")
        flowstate.plan_set(self.root, SITE, f.ONE_PAGE, "eine Seite")
        flowstate.design_new(CONTEXT, self.root, SITE)
        folder = f.write_variants(self.root, 1)
        (folder / "manifest.json").write_text("orphan\n")
        with self.assertRaises(Failure):
            flowstate.design_register(CONTEXT.texts, self.root, SITE, 1)
        self.assertEqual((folder / "manifest.json").read_text(), "orphan\n")


class NewVersusIncompleteProjectTests(unittest.TestCase):
    def test_a_really_new_project_goes_to_setup(self):
        root = f.project(create=False)
        self.assertEqual(status(root)["next_step"], "setup")
        code, out = f.cli(root, "status")
        self.assertEqual((code, json.loads(out)["next_step"]), (0, "setup"))
        self.assertEqual(h.snapshot(root), {})

    def test_leftover_artifacts_without_a_manifest_are_not_a_new_project(self):
        leftovers = {
            "flow state": lambda r: (r / ".project/sites" / SITE).mkdir(parents=True),
            "site folder": lambda r: (r / "sites" / SITE / "src").mkdir(parents=True),
            "ownership record": lambda r: (
                (r / ".project/specs").mkdir(parents=True),
                (r / ".project/specs/website.managed.json").write_text("{}"),
            ),
            "schema copy only": lambda r: (
                (r / ".project/specs").mkdir(parents=True),
                (r / ".project/specs/website.schema.json").write_text("{}"),
            ),
        }
        for label, create in leftovers.items():
            with self.subTest(label):
                root = f.project(create=False)
                create(root)
                before = h.snapshot(root)
                for site_args in ((), ("--site", SITE)):
                    code, out = f.cli(root, "status", *site_args)
                    data = json.loads(out)
                    self.assertEqual(code, 0, out)
                    self.assertEqual(
                        (data["setup"]["state"], data["next_step"]),
                        ("contradictory", "resolve-setup"),
                        (site_args, data),
                    )
                    self.assertTrue(data["setup"]["problems"])
                self.assertEqual(h.snapshot(root), before)

    def test_manifest_removed_after_setup_is_reported_not_set_up_again(self):
        root = f.project()
        (root / ".project/specs/website.json").unlink()
        before = h.snapshot(root)
        derived = status(root)
        self.assertEqual(
            (derived["setup"]["state"], derived["next_step"]), ("contradictory", "resolve-setup")
        )
        self.assertEqual(h.snapshot(root), before)

    def test_manifest_without_this_site_but_with_its_artifacts_is_contradictory(self):
        root = f.project()
        other = f.project(create=False)
        import static_setup

        static_setup.execute(h.opts("create", "other-site", other), h.FakeRunner())
        (root / ".project/specs/website.json").write_text(
            (other / ".project/specs/website.json").read_text()
        )
        derived = status(root)
        self.assertEqual(
            (derived["setup"]["state"], derived["next_step"]), ("contradictory", "resolve-setup")
        )


class RegisteredArtifactIntegrityTests(unittest.TestCase):
    def folder(self, root):
        return root / ".drafts" / SITE / "designs/r001"

    def test_changed_or_missing_comparison_page_or_manifest_blocks_everything(self):
        for label, name in (
            ("comparison page", "index.html"),
            ("revision manifest", "manifest.json"),
        ):
            for how in ("changed", "missing"):
                with self.subTest(f"{label} {how}"):
                    root = f.with_variants()
                    path = self.folder(root) / name
                    if how == "changed":
                        path.write_text(path.read_text() + " ")
                    else:
                        path.unlink()
                    derived = status(root)
                    self.assertEqual(
                        (derived["design"]["state"], derived["next_step"]),
                        ("damaged", "report-damaged-state"),
                    )
                    self.assertTrue(
                        any(name in p for p in derived["problems"]), derived["problems"]
                    )
                    with self.assertRaises(Failure):
                        flowstate.design_approve(CONTEXT, root, SITE, 1, "A", "ja")
                    with self.assertRaises(Failure):
                        flowstate.design_register(CONTEXT.texts, root, SITE, 1)

    def test_a_manipulated_comparison_page_after_the_approval_blocks_status_and_implementation(
        self,
    ):
        root = f.approved_project()
        self.assertEqual(status(root)["design"]["state"], "approved")
        page = self.folder(root) / "index.html"
        page.write_text(page.read_text().replace('src="B.html"', 'src="X.html"'))
        derived = status(root)
        self.assertEqual(derived["design"]["state"], "damaged")
        self.assertEqual(derived["next_step"], "report-damaged-state")
        with self.assertRaises(Failure):
            flowstate.implement_start(CONTEXT, root, SITE)

    def test_a_started_implementation_is_blocked_when_a_registered_artifact_changes(self):
        root = f.approved_project()
        flowstate.implement_start(CONTEXT, root, SITE)
        (self.folder(root) / "index.html").unlink()
        derived = status(root)
        self.assertEqual(
            (derived["implementation"]["state"], derived["next_step"]),
            ("blocked", "report-damaged-state"),
        )
        with self.assertRaises(Failure):
            building.finish(CONTEXT, root, SITE)
        record = json.loads(record_path(root).read_text())
        self.assertEqual(record["implementation"]["status"], "started")  # the record is kept


class NewApprovalKeepsHandChangesTests(unittest.TestCase):
    """R32, R33: a change the person made to the start page is never taken over silently by a newer approval."""

    def second_approval(self, root):
        flowstate.direction_choose(root, SITE, "Richtung B", "B bitte.")
        self.assertEqual(flowstate.design_new(CONTEXT, root, SITE)["revision"], 2)
        f.write_variants(root, 2, b=f.page_b(extra="<aside><p>heller</p></aside>"))
        flowstate.design_register(CONTEXT.texts, root, SITE, 2)
        flowstate.design_approve(
            CONTEXT, root, SITE, 2, "B", "Ja, Revision 2 Variante B setzen wir so um."
        )

    def change_by_hand(self, root):
        page = f.index_path(root)
        page.write_text(page.read_text() + "\n<!-- by hand -->\n")
        return page, page.read_bytes()

    def assert_conflict_and_choice(self, root, page, mine):
        with self.assertRaises(Failure) as stop:
            flowstate.implement_start(CONTEXT, root, SITE)
        self.assertEqual(stop.exception.code, "PAGE_CHANGED")
        self.assertEqual(page.read_bytes(), mine, "the page of the person is not overwritten")
        self.assertEqual(
            flowstate.implement_start(CONTEXT, root, SITE, accept_current_page=True)["state"],
            "started",
        )

    def test_a_change_after_the_approval_is_still_a_conflict_after_a_newer_approval(self):
        root = f.approved_project()
        page, mine = self.change_by_hand(root)
        self.second_approval(root)
        self.assert_conflict_and_choice(root, page, mine)

    def test_a_change_after_the_build_is_still_a_conflict_after_a_newer_approval(self):
        root = f.approved_project()
        f.build(root)
        page, mine = self.change_by_hand(root)
        self.second_approval(root)
        self.assert_conflict_and_choice(root, page, mine)

    def test_a_change_to_another_built_page_is_still_a_conflict_after_a_newer_approval(self):
        root = f.approved_project()
        f.build(root, **{"src/pages/extra.astro": "---\n---\n<h1>Extra</h1>\n"})
        page = root / "sites" / SITE / "src/pages/extra.astro"
        page.write_text(page.read_text() + "<!-- by hand -->\n")
        mine = page.read_bytes()
        self.second_approval(root)
        self.assert_conflict_and_choice(root, page, mine)

    def test_an_unchanged_page_starts_after_a_newer_approval_without_a_question(self):
        root = f.approved_project()
        self.second_approval(root)
        self.assertEqual(flowstate.implement_start(CONTEXT, root, SITE)["state"], "started")


if __name__ == "__main__":
    unittest.main()
