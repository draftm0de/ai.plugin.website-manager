"""The finished report of an review run (R37): what the person reads, built here so that nothing is left out, in the
words of someone who is no technician (R41): no IDs, file names, selectors or technical values.

It reads the work list and the results this run printed; it writes nothing and judges nothing. The wording is German or
English (like the messages); texts the model drafted itself are shown as stored.
"""

import re

import findings as fx
import website_messages

# What every criterion means for someone who is no technician (R41): (German, English), each (what is wrong, what to do).
FIX_DE, FIX_EN = "Sag Bescheid, dann bringe ich das in Ordnung.", "Tell me and I will fix it."


def _p(de, en, de_do=FIX_DE, en_do=FIX_EN):
    return {"de": (de, de_do), "en": (en, en_do)}


PLAIN = {
    "seo.title-missing": _p(
        "Einer Seite fehlt die \u00dcberschrift f\u00fcr Suchergebnisse",
        "A page has no headline for search results",
    ),
    "seo.title-too-long": _p(
        "Die \u00dcberschrift f\u00fcr Suchergebnisse ist zu lang und wird abgeschnitten",
        "The headline for search results is too long and gets cut off",
    ),
    "seo.title-too-short": _p(
        "Die \u00dcberschrift f\u00fcr Suchergebnisse sagt sehr wenig",
        "The headline for search results says very little",
    ),
    "seo.description-missing": _p(
        "Der kurze Beschreibungstext f\u00fcr Suchergebnisse fehlt",
        "The short description for search results is missing",
    ),
    "seo.description-too-long": _p(
        "Der Beschreibungstext f\u00fcr Suchergebnisse ist zu lang",
        "The description for search results is too long",
    ),
    "seo.description-too-short": _p(
        "Der Beschreibungstext f\u00fcr Suchergebnisse ist sehr kurz",
        "The description for search results is very short",
    ),
    "seo.canonical-missing": _p(
        "Suchmaschinen fehlt der Hinweis, welche Adresse zu einer Seite geh\u00f6rt",
        "Search engines are not told which address belongs to a page",
    ),
    "seo.no-domain": _p(
        "Deine Internetadresse fehlt noch",
        "Your web address is still missing",
        "Ohne sie finden Suchmaschinen deine Seite schlechter.",
        "Without it search engines find your site less well.",
    ),
    "seo.canonical-without-domain": _p(
        "Eine Seite nennt eine Internetadresse, obwohl noch keine festgelegt ist",
        "A page names a web address although none is decided yet",
    ),
    "seo.canonical-offsite": _p(
        "Eine Seite verweist Suchmaschinen auf eine fremde Website",
        "A page points search engines to another website",
    ),
    "seo.h1-count": _p(
        "Eine Seite hat keine oder mehrere Haupt\u00fcberschriften",
        "A page has no main heading or several",
    ),
    "seo.lang-missing": _p(
        "Bei einer Seite ist nicht angegeben, in welcher Sprache sie ist",
        "A page does not say which language it is in",
    ),
    "seo.viewport-missing": _p(
        "Eine Seite passt sich am Handy nicht richtig an", "A page does not fit itself to phones"
    ),
    "seo.open-graph-missing": _p(
        "Beim Teilen des Links erscheint keine ordentliche Vorschau",
        "Sharing the link shows no proper preview",
    ),
    "seo.twitter-card-missing": _p(
        "Beim Teilen des Links erscheint keine ordentliche Vorschau",
        "Sharing the link shows no proper preview",
    ),
    "seo.image-alt-missing": _p("Ein Bild hat keine Beschreibung", "A picture has no description"),
    "seo.image-size-missing": _p(
        "Ein Bild l\u00e4sst die Seite beim Laden springen",
        "A picture makes the page jump while loading",
    ),
    "seo.json-ld-invalid": _p(
        "Eine versteckte Angabe f\u00fcr Suchmaschinen ist fehlerhaft",
        "Hidden information for search engines is broken",
    ),
    "seo.duplicate-title-description": _p(
        "Mehrere Seiten haben dieselbe \u00dcberschrift oder Beschreibung in Suchergebnissen",
        "Several pages share a headline or description in search results",
    ),
    "seo.site-file-missing": _p(
        "Eine Datei, die Suchmaschinen erwarten, fehlt",
        "A file that search engines expect is missing",
    ),
    "seo.sitemap-url-without-page": _p(
        "Das Seitenverzeichnis f\u00fcr Suchmaschinen nennt eine Seite, die es nicht gibt",
        "The page list for search engines names a page that does not exist",
    ),
    "seo.page-not-in-sitemap": _p(
        "Eine Seite fehlt im Seitenverzeichnis f\u00fcr Suchmaschinen",
        "A page is missing from the page list for search engines",
    ),
    "a11y.main-count": _p(
        "Vorleseprogramme finden den Hauptinhalt einer Seite nicht eindeutig",
        "Reading programs cannot find the main content of a page",
    ),
    "a11y.header-missing": _p(
        "Der Kopfbereich ist f\u00fcr Vorleseprogramme nicht erkennbar",
        "Reading programs cannot recognise the top of the page",
    ),
    "a11y.footer-missing": _p(
        "Der Fu\u00dfbereich ist f\u00fcr Vorleseprogramme nicht erkennbar",
        "Reading programs cannot recognise the bottom of the page",
    ),
    "a11y.nav-label-missing": _p(
        "Ein Men\u00fc hat keinen Namen f\u00fcr Vorleseprogramme",
        "A menu has no name for reading programs",
    ),
    "a11y.skip-link-missing": _p(
        "Man kann das Men\u00fc nicht \u00fcberspringen", "The menu cannot be skipped"
    ),
    "a11y.main-id-missing": _p(
        "Der Sprung zum Inhalt hat kein Ziel", "The jump to the content has no target"
    ),
    "a11y.heading-jump": _p(
        "Die \u00dcberschriften sind nicht sauber abgestuft", "The headings skip a level"
    ),
    "a11y.link-name-missing": _p("Ein Link hat keinen erkennbaren Namen", "A link has no name"),
    "a11y.link-text-vague": _p(
        "Ein Link sagt nicht, wohin er f\u00fchrt", "A link does not say where it leads"
    ),
    "a11y.link-text-ambiguous": _p(
        "Gleich lautende Links f\u00fchren an verschiedene Orte",
        "Links with the same words lead to different places",
    ),
    "a11y.button-name-missing": _p(
        "Ein Knopf hat keinen erkennbaren Namen", "A button has no name"
    ),
    "a11y.symbol-read-aloud": _p(
        "Ein Schmuckzeichen wird mit vorgelesen", "A decorative symbol is read aloud"
    ),
    "a11y.image-alt-missing": _p(
        "Ein Bild hat keine Beschreibung f\u00fcr Menschen, die es nicht sehen",
        "A picture has no description for people who cannot see it",
    ),
    "a11y.image-size-missing": _p(
        "Ein Bild l\u00e4sst die Seite beim Laden springen",
        "A picture makes the page jump while loading",
    ),
    "a11y.table-header-missing": _p(
        "Eine Tabelle hat keine Spalten\u00fcberschriften", "A table has no column headings"
    ),
    "a11y.form-label-missing": _p(
        "Ein Eingabefeld hat keine Beschriftung", "An input field has no label"
    ),
    "a11y.status-region-missing": _p(
        "\u00c4ndert sich eine gefilterte Liste, merkt ein Vorleseprogramm das nicht",
        "A reading program does not notice when a filtered list changes",
    ),
    "a11y.font-size-absolute": _p(
        "Die Schrift w\u00e4chst nicht mit, wenn jemand sie gr\u00f6\u00dfer einstellt",
        "The text does not grow when someone sets larger text",
    ),
    "a11y.root-font-size": _p(
        "Die eingestellte Schriftgr\u00f6\u00dfe der Besucher wird nicht beachtet",
        "The visitor's chosen text size is ignored",
    ),
    "browser.contrast.low": _p(
        "Eine Schrift ist schwer lesbar, weil sie sich zu wenig vom Hintergrund abhebt",
        "Some text is hard to read against its background",
    ),
    "browser.keyboard.focus-invisible": _p(
        "Wer ohne Maus bedient, sieht nicht, wo er gerade ist",
        "Someone without a mouse cannot see where they are",
    ),
    "browser.keyboard.unreachable": _p(
        "Etwas l\u00e4sst sich ohne Maus nicht erreichen",
        "Something cannot be reached without a mouse",
    ),
    "browser.keyboard.order-forced": _p(
        "Ohne Maus springt man in einer seltsamen Reihenfolge durch die Seite",
        "Without a mouse the page is walked in a strange order",
    ),
    "browser.zoom.sideways-scroll": _p(
        "Stark vergr\u00f6\u00dfert muss man seitlich schieben",
        "Enlarged, the page has to be pushed sideways",
    ),
    "browser.zoom.text-clipped": _p(
        "Stark vergr\u00f6\u00dfert wird Text abgeschnitten", "Enlarged, text gets cut off"
    ),
    "browser.screenreader.name-missing": _p(
        "Ein Knopf oder Link hat keinen Namen, den ein Vorleseprogramm sagen kann",
        "A button or link has no name a reading program can say",
    ),
    "browser.screenreader.hidden-focusable": _p(
        "Etwas ist anklickbar, aber f\u00fcr Vorleseprogramme unsichtbar",
        "Something can be used but is hidden from reading programs",
    ),
}
PLAIN_UNCLASSIFIED = _p(
    "Die Pr\u00fcfung meldet etwas, das ich nicht einordnen kann",
    "The check reports something I cannot place",
    "Sag Bescheid, dann sehe ich es mir an.",
    "Tell me and I will look at it.",
)

# Points that need nothing but a fact from the person: (German, English). While only such points are undecided, the report
# ends by asking for the fact instead of asking to go through them.
FACT = {
    "seo.no-domain": (
        "**Wie lautet deine Internetadresse?** Zum Beispiel deine-praxis.at. Hast du noch keine, kannst du das offen lassen.",
        "**What is your web address?** For example your-practice.com. If you have none yet, you can leave this open.",
    ),
}

# Placeholders the site still shows, listed per page: (German, English) lead-in, and the words that only mark them.
MISSING = ("Auf der {page} fehlen noch:", "Still missing on the {page}:")
MARK_RE = re.compile(r"[\s:\u2013-]*\b(offene Angabe|open fact)\W*$", re.I)
ALSO = ("Au\u00dferdem:", "Also:")
SUGGESTIONS = ("**Vorschl\u00e4ge \u2013 du entscheidest**", "**Suggestions \u2013 you decide**")
ASK_FACTS = (
    "**Welche dieser Angaben kannst du mir nennen?** Schreib einfach, was du hast; der Rest bleibt offen.",
    "**Which of these details can you tell me?** Just write what you have; the rest stays open.",
)

# Checks that broke off and were repeated once (R12): the names, and what the second try gave.
CHECK_NAMES = {
    "build": ("das Erstellen der Website", "building the website"),
    "seo": ("die Prüfung der Auffindbarkeit in Suchmaschinen", "the check of search visibility"),
    "a11y": ("die Prüfung der Barrierefreiheit", "the accessibility check"),
}
ABORTED = (
    "Abgebrochen und nicht erledigt: {name}{again}.",
    "Broke off and is not done: {name}{again}.",
)
AGAIN = (", auch beim zweiten Versuch", ", also on the second try")
RECOVERED = (
    "Zuerst abgebrochen, beim zweiten Versuch durchgelaufen: {name}.",
    "Broke off at first and ran on the second try: {name}.",
)


def broken_off(runs: list, code: str) -> list:
    """One line per check of this call that broke off: still not done, or done only on the second try."""
    nth = 0 if code == "de" else 1
    lines = {}
    for run in runs:
        aborted, retried = run.get("aborted", []), run.get("retried", [])
        for name in aborted:
            lines[name] = ABORTED[nth].format(
                name=CHECK_NAMES[name][nth], again=AGAIN[nth] if name in retried else ""
            )
        for name in retried:
            if name not in aborted:
                lines[name] = RECOVERED[nth].format(name=CHECK_NAMES[name][nth])
    return list(lines.values())


# What the pages load from others and store (R49): (German, English). Facts only, no statement that a banner is required.
KINDS = {
    "font": ("Schriften", "fonts"),
    "map": ("eine Karte", "a map"),
    "video": ("Videos", "videos"),
    "statistics": ("Besucherstatistik", "visitor statistics"),
    "program": ("ein Programm", "a program"),
    "image": ("Bilder", "pictures"),
    "frame": ("eine eingebettete Seite", "an embedded page"),
    "style": ("eine Gestaltungsvorlage", "a design template"),
    "other": ("etwas", "something"),
}
EXTERNAL = {
    "head": ("**Speichern und fremde Anbieter**", "**Storing and other providers**"),
    "loads": (
        "Deine Seite l\u00e4dt von fremden Anbietern:",
        "Your site loads from other providers:",
    ),
    "item": ("{what} von {who}", "{what} from {who}"),
    "cookies": (
        "Deine Seite legt Cookies im Browser deiner Besucher ab.",
        "Your site puts cookies into your visitors' browsers.",
    ),
    "storage": (
        "Deine Seite speichert etwas im Browser deiner Besucher.",
        "Your site stores something in your visitors' browsers.",
    ),
    "consent": (
        "Daf\u00fcr kann die Zustimmung deiner Besucher n\u00f6tig sein (Cookie-Banner). Ob das so ist, habe ich nicht beurteilt.",
        "This may need your visitors' consent (cookie banner). I have not judged whether it does.",
    ),
    "none": (
        "Ich habe nichts gefunden, was deine Seite im Browser speichert oder von fremden Anbietern l\u00e4dt.",
        "I found nothing your site stores in the browser or loads from other providers.",
    ),
    "limit": (
        "Was erst beim Benutzen dazukommt, kann ich nicht sehen.",
        "I cannot see what is only added while the site is used.",
    ),
}

TEXT = {
    "en": {
        "texts": "I read your texts for tone, clarity, contradictions and spelling.",
        "nothing": " I found no mistakes.",
        "unread": "I did not read your texts this time.",
        "head": "**Your website was checked. {verdict}**",
        "fine": "I found nothing that is open.",
        "fine_later": "Nothing is open; some things you put off for later.",
        "one": "One point is still open.",
        "many": "{n} points are still open.",
        "errors": "There are faults that should be fixed.",
        "incomplete": "The check did not run completely, so the result does not count yet.",
        "readonly-violated": "Files changed while checking, so the result does not count.",
        "open": "**Open**",
        "later": "**For later**",
        "done": "**Done \u2013 this is no longer the case**",
        "rejected": "You turned down {n} suggestion(s) earlier; ask if you want to see them.",
        "new": "new",
        "approved": "agreed, not finished yet",
        "where": "{what} ({page})",
        "draft": "My suggestion: \u201c{text}\u201d",
        "no_browser": "I did not look at your pages in the browser this time.",
        "go_one": "**Shall we go through the open point?**",
        "go_many": "**Shall we go through the open points?**",
        "manual": (
            "**What I have not checked**",
            "whether what you state is true",
            "whether text on pictures is readable, picture descriptions fit and the site feels good to use",
        ),
        "unheard": "whether your site works with a reading program (screen reader)",
    },
    "de": {
        "texts": "Deine Texte habe ich gelesen: auf Ton, Verst\u00e4ndlichkeit, Widerspr\u00fcche und Schreibfehler.",
        "nothing": " Fehler habe ich keine gefunden.",
        "unread": "Deine Texte habe ich diesmal nicht gelesen.",
        "head": "**Deine Website wurde gepr\u00fcft. {verdict}**",
        "fine": "Ich habe nichts Offenes gefunden.",
        "fine_later": "Offen ist nichts; manches hast du für später zurückgestellt.",
        "one": "Ein Punkt ist noch offen.",
        "many": "{n} Punkte sind noch offen.",
        "errors": "Es gibt Fehler, die behoben werden sollten.",
        "incomplete": "Die Pr\u00fcfung ist nicht vollst\u00e4ndig gelaufen, das Ergebnis z\u00e4hlt noch nicht.",
        "readonly-violated": "W\u00e4hrend der Pr\u00fcfung haben sich Dateien ge\u00e4ndert, das Ergebnis z\u00e4hlt nicht.",
        "open": "**Offen**",
        "later": "**F\u00fcr sp\u00e4ter**",
        "done": "**Erledigt \u2013 das ist jetzt nicht mehr so**",
        "rejected": "{n} Vorschlag/Vorschl\u00e4ge hast du fr\u00fcher abgelehnt; frag, wenn du sie sehen willst.",
        "new": "neu",
        "approved": "zugesagt, noch nicht fertig",
        "where": "{what} ({page})",
        "draft": "Mein Vorschlag: \u201e{text}\u201c",
        "no_browser": "Im Browser habe ich deine Seiten diesmal nicht angesehen.",
        "go_one": "**Wollen wir den offenen Punkt durchgehen?**",
        "go_many": "**Wollen wir die offenen Punkte durchgehen?**",
        "manual": (
            "**Was ich nicht gepr\u00fcft habe**",
            "ob deine Angaben wahr sind",
            "ob Schrift auf Bildern lesbar ist, Bildbeschreibungen passen und sich die Seite gut anf\u00fchlt",
        ),
        "unheard": "ob deine Seite mit einem Vorleseprogramm (Screenreader) funktioniert",
    },
}


def plain(criterion: str, language: str) -> tuple:
    return PLAIN.get(criterion, PLAIN_UNCLASSIFIED)[website_messages.pick_language(language)]


def _sentence(text) -> str:
    text = " ".join(str(text).split())
    return text if text.endswith((".", "!", "?", "\u201c")) else text + "."


def _item(texts, f: dict, language: str, new: set) -> str:
    """One point: what it is, what to do, and its state; no ID, file name or technical value."""
    code = website_messages.pick_language(language)
    t = TEXT[code]
    proposal = f["proposal"]
    if f["family"] == "editorial":
        what, todo = f["title"], proposal["summary"]
    else:
        what, todo = plain(f["criterion"], code)
        if proposal["summary"] != fx.catalog_entry(f["criterion"])[5]:  # drafted for this site
            todo = proposal["summary"]
    if f["location"] != fx.GLOBAL:
        what = t["where"].format(
            what=what, page=website_messages.page_name(texts, code, f["location"])
        )
    words = [_sentence(todo)]
    if proposal.get("proposed"):
        words.append(t["draft"].format(text=" ".join(proposal["proposed"].split())))
    tag = t["approved"] if f["status"] == "approved" else t["new"] if f["id"] in new else ""
    return f"- **{what}**{f' ({tag})' if tag else ''}. {' '.join(words)}"


def done_title(f: dict, language: str) -> str:
    return f["title"] if f["family"] == "editorial" else plain(f["criterion"], language)[0]


def missing(texts, marked: list, language: str) -> list:
    """One block per page: what is still missing there, each fact once and without the words that only mark it."""
    code = website_messages.pick_language(language)
    pages = {}
    for item in marked:
        text = " ".join(str(item["text"]).split())
        pages.setdefault(item["page"], {})[MARK_RE.sub("", text) or text] = True
    return [
        "\n".join(
            [
                MISSING[0 if code == "de" else 1].format(
                    page=website_messages.page_name(texts, code, page)
                ),
                *(f"- {name}" for name in names),
            ]
        )
        for page, names in pages.items()
    ]


def external_block(found: dict, language: str) -> str:
    nth = 0 if website_messages.pick_language(language) == "de" else 1
    t = {key: value[nth] for key, value in EXTERNAL.items()}
    lines = [t["head"]]
    if found["loads"]:
        lines += [
            t["loads"],
            *(
                "- " + t["item"].format(what=KINDS[x["kind"]][nth], who=x["provider"])
                for x in found["loads"]
            ),
        ]
    lines += [t[key] for key in found["stores"]]
    lines.append(t["consent"] if found["loads"] or found["stores"] else t["none"])
    lines.append(t["limit"])
    return "\n".join(lines)


def render(texts, language: str, state: dict, runs: list, browser_run, plugin: str) -> str:
    """`runs`: the audit or apply results of this call; `browser_run`: the result of `audit.py browser`, or None."""
    code = website_messages.pick_language(language)
    t = TEXT[code]
    everything = [*runs, *([browser_run] if browser_run else [])]
    new = {f["id"] for run in everything for f in run.get("new", [])}
    findings = sorted(state["findings"], key=lambda f: f["id"])
    now = [f for f in findings if f["status"] in ("proposed", "approved")]
    later = [f for f in findings if f["status"] == "deferred"]
    status = (state["last_run"] or {}).get("status")
    nth = 0 if code == "de" else 1
    marked = next((run["placeholders"] for run in reversed(runs) if "placeholders" in run), [])
    open_facts = missing(texts, marked, code)
    count = len(now) + sum(block.count("\n") for block in open_facts)
    verdict = (
        t[status]
        if status in ("errors", "incomplete", "readonly-violated")
        else t["fine_later" if later else "fine"]
        if not count
        else t["one"]
        if count == 1
        else t["many"].format(n=count)
    )
    blocks = [t["head"].format(verdict=verdict)]
    stopped = broken_off(runs, code)
    if stopped:
        blocks.append("\n".join(stopped))
    ideas = [
        f for f in now if f["criterion"] == "editorial.missing"
    ]  # judgement the person may simply turn down
    points = [_item(texts, f, code, new) for f in now if f not in ideas]
    if open_facts:
        blocks += [t["open"], *open_facts]
        if points:
            blocks.append("\n".join([ALSO[nth], *points]))
    elif points:
        blocks.append("\n".join([t["open"], *points]))
    if ideas:
        blocks.append("\n".join([SUGGESTIONS[nth], *(_item(texts, f, code, new) for f in ideas)]))
    if later:
        blocks.append("\n".join([t["later"], *(_item(texts, f, code, new) for f in later)]))
    still = {f["id"] for f in findings}
    done = {f["id"]: f for run in everything for f in run.get("done", []) if f["id"] not in still}
    if done:
        blocks.append(
            "\n".join([t["done"], *(f"- {done_title(f, code)}" for _, f in sorted(done.items()))])
        )
    rejected = len(findings) - len(now) - len(later)
    if rejected:
        blocks.append(t["rejected"].format(n=rejected))
    rechecked = any(run.get("rechecked") for run in runs)
    if any(run.get("texts_read") for run in runs):  # never claimed unless the run says so (R46)
        # a suggestion about a missing detail is no mistake in a text
        mistaken = any(
            f["family"] == "editorial" and f["criterion"] != "editorial.missing" for f in findings
        )
        blocks.append(t["texts"] + ("" if mistaken else t["nothing"]))
    elif not rechecked:
        blocks.append(t["unread"])
    found = next((run["external"] for run in reversed(runs) if "external" in run), None)
    if found is not None:  # only what a built page was read for (R49)
        blocks.append(external_block(found, code))
    seen = browser_run["summary"] if browser_run else t["no_browser"]
    if seen:
        blocks.append(seen)
    head, *unchecked = t["manual"]
    unheard = not browser_run or "on_request" in browser_run
    unchecked = [
        *unchecked,
        *(browser_run.get("unchecked", []) if browser_run else []),
        *([t["unheard"]] if unheard else []),
    ]
    blocks.append("\n".join([head, *(f"- {p}" for p in unchecked)]))
    if unheard:
        blocks.append(website_messages.screenreader_hint(texts, language, plugin, state["site"]))
    # the answer ends here and the choice comes in the next one; not again right after implementing
    undecided = [f for f in findings if f["status"] == "proposed"]
    facts_only = all(f["criterion"] in FACT for f in undecided)
    if not rechecked and (undecided or open_facts):
        if facts_only and open_facts:
            blocks.append(ASK_FACTS[nth])
        elif facts_only:
            blocks += dict.fromkeys(FACT[f["criterion"]][nth] for f in undecided)
        else:
            blocks.append(t["go_one" if len(undecided) == 1 else "go_many"])
    return "\n\n".join(blocks)
