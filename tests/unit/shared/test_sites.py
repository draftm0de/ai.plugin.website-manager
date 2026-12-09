"""Site selection: never guessed; unknown = a stop with a catalogue code, ambiguous = ASK with options."""

import tempfile
import unittest
from pathlib import Path

from tests.support import projects as P

P.use_shared_scripts()
import website_messages  # noqa: E402
from messages_base import Failure  # noqa: E402
from site_common import sites  # noqa: E402
from site_common.errors import Ask  # noqa: E402

from tests.support.context import CONTEXT  # noqa: E402


class ResolveTests(unittest.TestCase):
    def setUp(self):
        self.root = P.make_project()
        self.components = sites.load(CONTEXT, self.root)

    def name(self, **kw):
        return sites.resolve(self.components, self.root, **kw)["component"]["name"]

    def test_defaults_filled(self):
        second = self.components[1]
        self.assertEqual(
            (second["title"], second["port"], second["aliases"]), ("beta.example", 4322, [])
        )

    def test_a_part_of_a_name_is_not_a_name(self):
        for q in ["beta", "alph", ".example", "a"]:
            with self.subTest(q=q), self.assertRaises(Failure) as stop:
                self.name(query=q)
            self.assertEqual(stop.exception.code, "SITE_UNKNOWN")

    def test_named_by_exact_alias_and_title(self):
        for q in ["alpha.example", "first", "Alpha Example", "ALPHA.EXAMPLE"]:
            self.assertEqual(self.name(query=q), "alpha.example", q)

    def test_unknown_explicit_site_stops(self):
        with self.assertRaises(Failure):
            self.name(query="nope")

    def test_ambiguous_explicit_site_asks_with_options(self):
        for component in self.components:
            component["title"] = "Same Name"
        with self.assertRaises(Ask) as ctx:
            self.name(query="same name")
        self.assertEqual(len(ctx.exception.options), 2)

    def test_working_directory_inside_site(self):
        cwd = self.root / "sites" / "beta.example" / "src"
        cwd.mkdir()
        self.assertEqual(self.name(cwd=cwd), "beta.example")

    def test_query_beats_working_directory(self):
        self.assertEqual(
            self.name(query="alpha.example", cwd=self.root / "sites" / "beta.example"),
            "alpha.example",
        )

    def test_last_used_needs_confirmation(self):
        self.assertTrue(sites.resolve(self.components, self.root, last="alpha.example")["confirm"])

    def test_nothing_known_asks_with_all_sites(self):
        with self.assertRaises(Ask) as ctx:
            self.name()
        self.assertEqual(
            [o["name"] for o in ctx.exception.options], ["alpha.example", "beta.example"]
        )

    def test_single_site_needs_no_question(self):
        root = P.make_project(P.ONE_SITE, ("alpha.example",))
        result = sites.resolve(sites.load(CONTEXT, root), root)
        self.assertEqual(
            (result["component"]["name"], result["reason"], result["confirm"]),
            ("alpha.example", "only site", False),
        )

    def test_missing_manifest_stops_and_names_the_setup_skill(self):
        with self.assertRaises(Failure) as ctx:
            sites.load(CONTEXT, Path(tempfile.mkdtemp()))
        self.assertEqual(ctx.exception.code, "SITE_LIST_MISSING")
        text = website_messages.message(ctx.exception, "en", "website-manager", "preview")
        self.assertIn("/website-manager:setup", text)

    def test_invalid_manifest_stops_before_any_selection(self):
        root = P.make_project(
            {"version": 2, "components": [{**P.component("a.example"), "type": "astro"}]},
            ("a.example",),
        )
        with self.assertRaises(Failure) as ctx:
            sites.load(CONTEXT, root)
        self.assertEqual(
            (ctx.exception.code, ctx.exception.facts["value"]), ("SITE_LIST_KIND", "astro")
        )

    def test_empty_component_list_stops(self):
        root = P.make_project({"version": 2, "components": []}, ())
        with self.assertRaises(Failure):
            sites.load(CONTEXT, root)


class ErrorClassTests(unittest.TestCase):
    def test_ask_carries_options_and_defaults_to_empty(self):
        self.assertEqual(Ask("SITE_WHICH").options, [])
        self.assertEqual(Ask("SITE_WHICH", [{"name": "x"}]).options, [{"name": "x"}])

    def test_stop_and_ask_are_distinct_exceptions(self):
        self.assertFalse(issubclass(Failure, Ask) or issubclass(Ask, Failure))
        from site_common import errors

        self.assertEqual((errors.EXIT_OK, errors.EXIT_STOP, errors.EXIT_ASK), (0, 1, 2))


if __name__ == "__main__":
    unittest.main()
