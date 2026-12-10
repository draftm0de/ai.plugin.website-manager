# Tests

## Struktur

```
tests/
  unit/<bereich>/         eine abgegrenzte Funktion oder Regel, nicht Benötigtes ist ersetzt
  integration/<bereich>/  mehrere Teile über echte Schnittstellen (Dateien, Git, Skriptaufruf), ohne Modell
  contracts/              prüft die ausgelieferten Dateien selbst (Manifeste, Meldungstexte, Skilltexte)
  native/                 ein echtes externes Werkzeug wie npm; läuft nur auf ausdrücklichen Wunsch
  behavior/<bereich>/     ein echtes Modell nimmt teil; läuft nur auf ausdrücklichen Wunsch
  fixtures/               keine Tests, nur erfundene Testdaten
  support/                keine Tests, nur gemeinsame Helfer
```

Gemeinsame Modell-Runner, die mehreren Bereichen dienen, liegen direkt in `behavior/`. Jeder Ordner mit Tests hat ein
`__init__.py`.

## Was ein Bereich ist

Das, dessen Verhalten der Test prüft: ein Skill, benannt wie sein Ordner unter `skills/`, oder eine gemeinsame
Komponente, benannt wie ihr Modul oder Ordner.

- Namen mit Unterstrich statt Bindestrich.
- Derselbe Bereich heißt unter `unit/` und `integration/` gleich.
- Prüft ein Test mehrere Bereiche, zählt der, dessen Verhalten das erwartete Ergebnis bestimmt.
- Keine Sammelordner wie `shared`, `misc` oder `common`, keine Ordner oder Dateien nach Anlass wie `regressions`,
  `fixes` oder `compat`.
- `contracts/` braucht keinen Bereichsordner.

## Einordnung

Die erste passende Regel gilt:

1. Ein echtes Modell nimmt teil: `behavior/`.
2. Der Test braucht ein echtes externes Werkzeug: `native/`.
3. Prüfgegenstand sind die ausgelieferten Dateien selbst: `contracts/`.
4. Verhalten einer abgegrenzten Funktion oder Regel: `unit/<bereich>/`.
5. Zusammenspiel über echte Schnittstellen: `integration/<bereich>/`.

Dass ein Test einen Prozess startet oder temporäre Ordner nutzt, entscheidet allein noch nichts. Git gehört zu den
Schnittstellen von `integration/`. `integration/design/test_layout_check.py` und
`integration/setup/test_seo_check.py` führen ein ausgeliefertes Skript mit `node` aus und gehören zum Standardlauf.

## Bereiche

| Bereich | Was dazugehört | unit | integration |
| --- | --- | :-: | :-: |
| `building` | einen freigegebenen Entwurf in die Website schreiben (`site_common/building.py`) | | ✓ |
| `consistency` | Abgleich der Website-Liste mit den Dateien einer Site (`site_common/consistency.py`) | ✓ | |
| `context` | Ort und Name des Plugins und seine Zustandsordner (`site_common/context.py`) | ✓ | |
| `design` | Skill `design`: das Messskript für Entwürfe | | ✓ |
| `edit` | Skill `edit` | ✓ | ✓ |
| `external_cleanup` | Aufräumen nach den Tests mit echten Werkzeugen (`support/external_cleanup.py`) | ✓ | |
| `flow` | geführter Ablauf und sein Zustand: Briefing, Richtungen, Entwürfe, Freigabe (`flow.py`, `site_common/flowstate.py`) | | ✓ |
| `gate` | die Sperre vor den schreibenden Skills (`gate.py`) | | ✓ |
| `image_assets` | Bilder und Schriften für Entwürfe (`image_assets.py`, `site_common/media.py`) | | ✓ |
| `manifest` | Prüfung der Website-Liste gegen das Schema des Plugins (`site_common/manifest.py`) | ✓ | |
| `messages_base` | Ausgabe der fertigen Meldungen (`messages_base.py`) | | ✓ |
| `npm_profile` | das abgeschottete npm-Profil der Tests (`support/npm_profile.py`) | ✓ | |
| `operator_language` | gespeicherte Operatorsprache je Projekt (`operator_language.py`) | | ✓ |
| `preview` | Skill `preview` | ✓ | ✓ |
| `project_files` | Dateien eines Projekts lesen, Ignore-Regeln, Momentaufnahmen (`site_common/project_files.py`) | ✓ | |
| `project_layout` | wo die Arbeitsdaten im Projekt liegen und dass ein gespeichertes Projekt lesbar bleibt (`site_common/project_layout.py`) | | ✓ |
| `redact` | Schwärzen von Geheimnissen in Ausgaben (`site_common/redact.py`) | ✓ | ✓ |
| `review` | Skill `review` | ✓ | ✓ |
| `run_tests` | die Testläufer (`scripts/run_tests.py`, `scripts/run_external_tests.py`) | | ✓ |
| `setup` | Skill `setup` | ✓ | ✓ |
| `sites` | Auswahl der Website, auch über den Aufruf `which_site.py` (`site_common/sites.py`) | ✓ | ✓ |
| `website_messages` | Wortlaut, den das Plugin zusammensetzt (`website_messages.py`) | ✓ | |

`behavior/` hat Fallbeschreibungen für `edit` und `operator_language`; keine davon läuft automatisch. In `native/` liegen
die npm-Tests von `setup` und ein Durchlauf über mehrere Skills (`test_real_tools.py`), der deshalb keinem Bereich gehört.

## Aufrufe

```bash
make test
```

Unit, Integration und Contracts. Ein Bereich allein:

```bash
make test TEST_GROUP=preview
```

Eine Schicht oder nur die Liste:

```bash
python3 -B scripts/run_tests.py --kind unit
```

```bash
python3 -B scripts/run_tests.py --list
```

```bash
python3 -B scripts/run_tests.py --kind native --list
```

Eine Auswahl ohne einen einzigen Test endet mit Fehler. Eine einzelne leere Schicht wird als `NOT RUN` gemeldet,
solange andere Schichten Tests haben.

Nur auf ausdrücklichen Wunsch: echte Werkzeuge (Netzwerk, Downloads)

```bash
python3 -B scripts/run_external_tests.py --approved
```

und Modellfälle (kann Guthaben verbrauchen). Der Runner liest `tests/fixtures/skills/cases.json`; solange es die Datei
nicht gibt, meldet er `NOT RUN`.

```bash
make test-behavior CLI=claude
```
