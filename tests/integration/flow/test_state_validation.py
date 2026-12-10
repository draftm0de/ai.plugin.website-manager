"""Damaged or outdated flow state is diagnosed and kept: nested values, number types, older formats. Fictional projects, no network."""

import json
import unittest

from messages_base import Failure
from site_common import flowstate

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


if __name__ == "__main__":
    unittest.main()
