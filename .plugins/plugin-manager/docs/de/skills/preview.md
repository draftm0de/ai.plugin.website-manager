# :preview

**Deutsch** | [English](../../en/skills/preview.md)

[Start](../../../../../README.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Begriffe](../concepts.md) · [Entwicklung](../development.md) · [Gemeinsame Dateien](../files.md)

## Beschreibung

Zeigt eine Website deines Projekts lokal im Browser. Der Skill startet den Entwicklungsserver, prüft, dass die Seite wirklich antwortet, und gibt dir die Adresse. Er installiert nie Abhängigkeiten.

## Ablauf

Aufruf: `/website-manager:preview` (Codex: `$website-manager:preview`).

| Was du willst | Befehl | Was passiert |
|---|---|---|
| Seite ansehen | `start` | startet den Server oder verwendet deinen laufenden wieder |
| Stand wissen | `status` | fragt nur ab, startet nichts |
| beenden | `stop` | beendet nur einen Server, der nachweislich zum Skill gehört |
| ausgelieferte Seite prüfen | `inspect` | prüft, ob unter der Adresse die richtige Seite mit dem erwarteten Text liegt; startet und beendet nichts |

1. Der Assistent wählt die Site. Er rät nie: genannt von dir (Domain, Ordner, Titel, Alias), sonst Arbeitsverzeichnis in einer Site, sonst die einzige Site, sonst die zuletzt benutzte (er sagt es), sonst fragt er.
2. Vor `start` prüft er, ob das Projekt eingerichtet ist; sonst stoppt er.
3. Er startet den Server und meldet ihn erst als bereit, wenn die Seite geantwortet hat.
4. Hat dein Host ein Browserwerkzeug, öffnet er genau diese Adresse. Ohne tatsächliches Öffnen sagt er „läuft, noch nicht angesehen“.

### Ergebnisse

| Zustand | Bedeutung und was du tun kannst |
|---|---|
| `running-new`, `running-reused` | läuft |
| `needs-install` | Abhängigkeiten fehlen: führe `npm install` im Site-Ordner aus und starte neu |
| `port-conflict` | etwas anderes belegt den Port: Der Skill beendet und übernimmt es nicht; `inspect` kann die dort ausgelieferte Seite prüfen |
| `unknown-owner` | nicht nachweisbar eigener Prozess: nichts getan |
| `insufficient-evidence` | `ps` oder `lsof` fehlen oder sehen den Prozess nicht: nichts gestartet oder beendet |
| `unsafe-state` | der Zustandsordner ist unsicher, zum Beispiel ein symbolischer Link: nichts getan |
| `timeout`, `failed-early-exit`, `failed-after-start`, `failed` | Start nicht gelungen; die Meldung sagt, ob noch ein Prozess läuft |

Ein Start darf höchstens 600 Sekunden warten (Vorgabe 60).

### Grenzen

- Hat die Site keine Domain, erkennt `inspect` sie nur am Seitennamen; die Seite darf dann keine Adresse nennen.
- `inspect` ist eine Vorprüfung am gelieferten HTML und kein Beweis, wie die Seite aussieht.
- Nur das Ergebnis „Seite bestätigt“ (`page-confirmed`) gilt als Beleg. Andere Site, veraltete Seite, nur der Name stimmt, Name unbekannt und nicht erreichbar sind keiner.
- Welches Browserwerkzeug es gibt, hängt vom Host ab; `.claude/launch.json` ist eine Datei für Claude Desktop, keine Codex-Anbindung. Wirkung im Host: NOT RUN.
- Vorfahren des Zustandsordners (der Temp-Ordner des Systems) werden nicht geprüft; ein böswilliger Prozess unter deinem Benutzer liegt außerhalb des Schutzes.
- Die Prozesstests belegen das Verhalten auf macOS mit Python, nicht auf anderen Plattformen.

## Beispiel

Erfundenes Beispiel, kein aufgezeichneter Lauf:

> **Du:** `/website-manager:preview` demo.example
>
> **Assistent:** Die Vorschau von Demo Werkstatt läuft (noch nicht angesehen). Die Vorschau hat dafür ihren eigenen Eintrag in den Einstellungen deines Projekts angelegt.

## Liest und schreibt

- **Liest:** Manifest, Schemakopie, den Site-Ordner, `src/lib/site.ts`, `.claude/launch.json`.
- **Schreibt beim Start:** den eigenen Eintrag `website-manager-<site-id>` in `.claude/launch.json` (andere Einträge bleiben; der Assistent sagt es danach; ob die Datei von Git ignoriert wird, bestimmt dein Projekt).
- **Außerhalb des Projekts:** Besitzprotokoll und Log des Servers unter `<TMPDIR>/website-manager/` (änderbar mit `WEBSITE_MANAGER_STATE_DIR`).
- **Startet:** den Entwicklungsserver (`npm run dev`) und Anfragen an `127.0.0.1`.
- **Nie:** Installation, Änderungen an der Site, Commit, Beenden fremder Prozesse.
- **Beim ersten Mal:** deine Bedienersprache in `.plugins/operator.json`.
