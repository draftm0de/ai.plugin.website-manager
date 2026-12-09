"""R37: `audit.py report` prints the whole report of a call from the work list and the results of that call. Fictional."""

import json
import unittest

import audit_commands as audit
import findings
import run_report

from tests.support import review_helpers as h
from tests.support.context import CONTEXT


class Wording(unittest.TestCase):
    def test_every_criterion_has_plain_wording_in_both_languages(self):
        self.assertEqual(set(run_report.PLAIN), set(findings.CATALOG))
        for wording in [*run_report.PLAIN.values(), run_report.PLAIN_UNCLASSIFIED]:
            for what, todo in wording.values():
                self.assertTrue(what and todo)
                self.assertNotRegex(
                    what + todo, r"<|aria-|\balt\b|tabindex|canonical|Meta|h1|CSS|rem\b"
                )


class Report(h.AuditCase):
    def save(self, name, *args):
        code, out = self.cli(*args)
        path = self.tmp / name
        path.write_text(out)
        return path

    def test_the_report_holds_every_part_in_the_operator_language_and_writes_nothing(self):
        editorial = self.tmp / "editorial.json"
        editorial.write_text(
            json.dumps(
                [
                    {
                        "criterion": "editorial.lead",
                        "location": "/",
                        "title": "Einleitung | doppelt",
                        "evidence": "gelesen",
                        "proposal": {"summary": "Kürzen", "kind": "opinion"},
                    }
                ]
            )
        )
        run = self.save("audit.json", "audit", "--editorial", str(editorial), "--language", "de")
        dist = self.site / "dist"
        dist.mkdir(exist_ok=True)
        (dist / "index.html").write_text("<p>Praxis</p>")
        view = {
            "scheme": "light",
            "texts": [],
            "unnamed": [],
            "hiddenFocusable": [],
            "positiveTabindex": [],
            "focusable": [],
        }
        results = self.tmp / "results.json"
        results.write_text(
            json.dumps(
                {
                    "pages": [
                        {
                            "url": "/",
                            "views": [{"view": view}, {"view": {**view, "scheme": "dark"}}],
                        }
                    ]
                }
            )
        )
        seen = self.save("browser.json", "browser", "--results", str(results), "--language", "de")
        before = self.stored()
        code, text = self.cli(
            "report", "--run", str(run), "--browser-run", str(seen), "--language", "de"
        )
        self.assertEqual((code, self.stored()), (0, before), text)
        for needle in (
            "**Deine Website wurde geprüft.",
            "**Offen**",
            "**Einleitung | doppelt (Startseite)** (neu). Kürzen.",
            "**Im Browser angesehen, hell und dunkel**",
            "- Die Schrift ist gut lesbar (Startseite).",
            "**Was ich nicht geprüft habe**",
            "- ob deine Angaben wahr sind",
            "- ob deine Seite mit einem Vorleseprogramm (Screenreader) funktioniert",
            "Soll ich das Vorleseprogramm prüfen",
        ):
            self.assertIn(needle, text)
        for finding in self.state()["findings"]:
            self.assertNotIn(finding["id"], text)
            if finding["family"] != "editorial":
                self.assertIn(run_report.PLAIN[finding["criterion"]]["de"][0], text)
        self.assertNotRegex(text, "Veröffentlichen|Google und Bing")
        for technical in ("sites/", ".astro", "<title>", "SEO-", "ED-", "package.json"):
            self.assertNotIn(technical, text)
        self.assertTrue(
            text.rstrip().endswith("**Wollen wir die offenen Punkte durchgehen?**"), text[-200:]
        )
        code, text = self.cli("report", "--run", str(run))
        self.assertIn("I did not look at your pages in the browser this time.", text)

    def test_states_done_findings_and_rejections_are_named(self):
        self.audit()
        first, second = [f["id"] for f in self.state()["findings"]][:2]
        self.decide([first], "approved")
        self.decide([second], "wont-do", reason="so lassen")
        state = self.state()
        done = {
            "id": "SEO-099",
            "title": "title is long",
            "location": "(site)",
            "family": "seo",
            "criterion": "seo.title-too-long",
        }
        text = run_report.render(
            CONTEXT.texts,
            "de",
            state,
            [{"site": "fx.test", "new": [], "done": [done]}],
            None,
            "website-manager",
        )
        self.assertIn("(zugesagt, noch nicht fertig)", text)
        self.assertIn("1 Vorschlag/Vorschläge hast du früher abgelehnt", text)
        self.assertIn(
            "**Erledigt – das ist jetzt nicht mehr so**\n- Die Überschrift für Suchergebnisse ist zu lang und wird abgeschnitten",
            text,
        )
        self.assertNotIn("SEO-099", text)

    def test_the_closing_question_comes_only_while_something_is_undecided_and_not_after_implementing(
        self,
    ):
        run = self.audit()
        state = self.state()
        self.assertIn(
            "Shall we go through",
            run_report.render(CONTEXT.texts, "en", state, [run], None, "website-manager"),
        )
        self.assertNotIn(
            "Shall we go through",
            run_report.render(
                CONTEXT.texts,
                "en",
                state,
                [dict(run, rechecked=["ED-001"])],
                None,
                "website-manager",
            ),
        )
        self.decide([f["id"] for f in state["findings"]], "deferred")
        self.assertNotIn(
            "Shall we go through",
            run_report.render(CONTEXT.texts, "en", self.state(), [run], None, "website-manager"),
        )

    def test_the_report_says_the_texts_were_read_only_when_the_audit_got_the_list(self):
        empty = self.tmp / "editorial.json"
        empty.write_text("[]")
        run = self.save("audit.json", "audit", "--editorial", str(empty))
        text = self.cli("report", "--run", str(run), "--language", "de")[1]
        self.assertIn(
            "Deine Texte habe ich gelesen: auf Ton, Verst\u00e4ndlichkeit, Widerspr\u00fcche und Schreibfehler. Fehler habe ich keine gefunden.",
            text,
        )
        self.assertNotRegex(text, "Impressum|Datenschutz")
        run = self.save("plain.json", "audit")
        text = self.cli("report", "--run", str(run), "--language", "de")[1]
        self.assertIn("Deine Texte habe ich diesmal nicht gelesen.", text)
        self.assertNotIn("Texte habe ich gelesen", text)
        self.assertNotRegex(self.cli("report", "--run", str(run))[1], "(?i)legal|privacy")
        done = run_report.render(
            CONTEXT.texts,
            "de",
            self.state(),
            [dict(json.loads(run.read_text()), rechecked=["ED-001"])],
            None,
            "website-manager",
        )
        self.assertNotIn("nicht gelesen", done)

    def test_a_rejected_missing_detail_stays_rejected_whatever_it_is_called_next_time(self):
        entry = {
            "criterion": "editorial.missing",
            "location": "(site)",
            "detail": "opening-hours",
            "title": "\u00d6ffnungszeiten fehlen",
            "evidence": "read",
            "proposal": {"summary": "Besucher wollen wissen, wann jemand da ist"},
        }
        self.audit(editorial=[entry])
        first = next(f for f in self.state()["findings"] if f["family"] == "editorial")
        self.decide([first["id"]], "wont-do")
        again = dict(entry, title="Wann ist ge\u00f6ffnet?", proposal={"summary": "Anders gesagt"})
        self.audit(
            minutes=2, editorial=[again, dict(entry, detail="phone", title="Telefonnummer fehlt")]
        )
        editorial = [
            (f["id"] == first["id"], f["status"])
            for f in self.state()["findings"]
            if f["family"] == "editorial"
        ]
        self.assertEqual(sorted(editorial), [(False, "proposed"), (True, "wont-do")])
        text = run_report.render(
            CONTEXT.texts, "de", self.state(), [{"site": "fx.test"}], None, "website-manager"
        )
        self.assertIn("- **Telefonnummer fehlt**", text)
        self.assertIn("**Vorschl\u00e4ge \u2013 du entscheidest**\n- **Telefonnummer fehlt**", text)
        seen = {
            "summary": "",
            "unchecked": ["ob jede Schrift gut lesbar ist (nicht messbar auf: Startseite)"],
        }
        self.assertIn(
            "**Was ich nicht gepr\u00fcft habe**\n- ob deine Angaben wahr sind\n- ob Schrift auf Bildern lesbar ist, Bildbeschreibungen passen und sich die Seite gut anf\u00fchlt\n- ob jede Schrift gut lesbar ist (nicht messbar auf: Startseite)\n\n",
            run_report.render(
                CONTEXT.texts, "de", self.state(), [{"site": "fx.test"}], seen, "website-manager"
            ),
        )
        read = [{"site": "fx.test", "texts_read": True}]
        self.assertIn(
            "Fehler habe ich keine gefunden.",
            run_report.render(CONTEXT.texts, "de", self.state(), read, None, "website-manager"),
        )
        spelling = {
            "id": "ED-902",
            "family": "editorial",
            "criterion": "editorial.spelling",
            "status": "wont-do",
            "title": "Tippfehler",
            "location": "/",
            "proposal": {},
        }
        state = self.state()
        state["findings"].append(spelling)
        self.assertNotIn(
            "keine gefunden",
            run_report.render(CONTEXT.texts, "de", state, read, None, "website-manager"),
        )
        self.assertNotIn("\u00d6ffnungszeiten", text)

    def test_placeholders_a_visitor_sees_are_open_and_the_facts_are_asked_for(self):
        page = self.tmp / "dist"
        page.mkdir()
        (page / "index.html").write_text(
            '<p><span class="open" data-open-fact data-x>E-Mail-Adresse:<br> <b>offene</b> Angabe</span> fertig</p>'
            "<p data-open-fact>E-Mail-Adresse: offene Angabe</p><p data-open-fact> </p>"
        )
        self.assertEqual(
            audit.placeholders(self.tmp, "."),
            [{"page": "/", "text": "E-Mail-Adresse: offene Angabe"}],
        )
        self.audit()
        state = dict(self.state(), findings=[])
        run = {
            "site": "fx.test",
            "texts_read": True,
            "placeholders": audit.placeholders(self.tmp, "."),
        }
        text = run_report.render(CONTEXT.texts, "de", state, [run], None, "website-manager")
        self.assertIn("Ein Punkt ist noch offen.", text)
        self.assertIn("**Offen**\n\nAuf der Startseite fehlen noch:\n- E-Mail-Adresse\n\n", text)
        self.assertNotIn("offene Angabe", text)
        two = [
            {"page": "/", "text": "Name: offene Angabe"},
            {"page": "/", "text": "Adresse der Praxis \u2013 offene Angabe."},
            {"page": "/", "text": "offene Angabe"},
            {"page": "/404", "text": "Telefon"},
        ]
        self.assertEqual(
            run_report.missing(CONTEXT.texts, two, "de"),
            [
                "Auf der Startseite fehlen noch:\n- Name\n- Adresse der Praxis\n- offene Angabe",
                "Auf der Seite \u201eNicht gefunden\u201c fehlen noch:\n- Telefon",
            ],
        )
        point = {
            "id": "ED-901",
            "family": "editorial",
            "criterion": "editorial.tone",
            "status": "approved",
            "title": "Einleitung",
            "location": "/",
            "proposal": {"summary": "K\u00fcrzen"},
        }
        self.assertIn(
            "- E-Mail-Adresse\n\nAu\u00dferdem:\n- **Einleitung",
            run_report.render(
                CONTEXT.texts, "de", dict(state, findings=[point]), [run], None, "website-manager"
            ),
        )
        self.assertIn("Fehler habe ich keine gefunden.", text)
        self.assertTrue(
            text.endswith("Schreib einfach, was du hast; der Rest bleibt offen."), text[-200:]
        )
        other = {
            "id": "ED-900",
            "family": "editorial",
            "criterion": "editorial.tone",
            "status": "proposed",
            "title": "Einleitung",
            "location": "/",
            "proposal": {"summary": "K\u00fcrzen"},
        }
        text = run_report.render(
            CONTEXT.texts, "de", dict(state, findings=[other]), [run], None, "website-manager"
        )
        self.assertTrue(
            text.endswith("**Wollen wir den offenen Punkt durchgehen?**")
            or text.endswith("**Wollen wir die offenen Punkte durchgehen?**"),
            text[-200:],
        )
        self.assertNotIn(
            "Welche dieser Angaben",
            run_report.render(
                CONTEXT.texts,
                "de",
                state,
                [dict(run, rechecked=["ED-001"])],
                None,
                "website-manager",
            ),
        )

    def test_while_only_a_fact_is_missing_the_report_asks_for_it_and_only_once(self):
        run = self.audit()
        state = self.state()
        point = dict(
            state["findings"][0],
            criterion="seo.no-domain",
            family="seo",
            location="(site)",
            status="proposed",
            proposal={"summary": findings.catalog_entry("seo.no-domain")[5]},
        )
        only = run_report.render(
            CONTEXT.texts, "de", dict(state, findings=[point]), [run], None, "website-manager"
        )
        self.assertTrue(
            only.endswith("Hast du noch keine, kannst du das offen lassen."), only[-200:]
        )
        self.assertEqual(only.count("Wie lautet deine Internetadresse?"), 1)
        for twice in ("durchgehen", "Nenne mir"):
            self.assertNotIn(twice, only)
        other = dict(
            state["findings"][0],
            id="ED-900",
            family="editorial",
            status="proposed",
            title="Einleitung",
            proposal={"summary": "K\u00fcrzen"},
        )
        both = run_report.render(
            CONTEXT.texts,
            "de",
            dict(state, findings=[point, other]),
            [run],
            None,
            "website-manager",
        )
        self.assertTrue(both.endswith("**Wollen wir die offenen Punkte durchgehen?**"), both[-200:])
        self.assertNotIn("Wie lautet", both)

    def test_a_file_that_is_not_a_result_of_this_site_is_refused(self):
        self.audit()
        wrong = self.tmp / "other.json"
        for content in ("[]", json.dumps({"site": "other"}), "no json"):
            wrong.write_text(content)
            code, out = self.cli("report", "--run", str(wrong))
            self.assertEqual(code, 1, out)
        self.assertEqual(self.cli("report")[0], 1)


if __name__ == "__main__":
    unittest.main()
