# Website Manager

**Deutsch** | [English](README.en.md)

<img src="assets/icon.png" alt="Website Manager" width="48">

[Start](README.md) · [Installation](.plugins/plugin-manager/docs/de/installation.md) · [Skills](.plugins/plugin-manager/docs/de/skills.md) · [Begriffe](.plugins/plugin-manager/docs/de/concepts.md) · [Entwicklung](.plugins/plugin-manager/docs/de/development.md) · [Gemeinsame Dateien](.plugins/plugin-manager/docs/de/files.md)

Mit **Website Manager** legst du statische Astro-Websites an, siehst sie lokal an, prüfst sie auf Auffindbarkeit (SEO) und Barrierefreiheit und gestaltest ihre Startseite. Du sagst im Chat, was du willst; Kenntnisse in Astro brauchst du nicht. Das Plugin ist für Claude und Codex gedacht.

**Veröffentlichen ist nicht verfügbar** (`publish` ist ein Platzhalter). Das Plugin steht im Marketplace `draftmode-ai-plugins`; die Installation von dort ist noch nicht geprüft. Hostabnahme in Claude und Codex, Modellverhalten und tatsächliche Sichtprüfungen stehen aus (NOT RUN). Echte npm-Läufe sind nur an einer erfundenen Site belegt (Node v26.12.1, npm 11.20.0, macOS arm64); weitere Versionen und Plattformen sowie die Node-Untergrenze 22.23.4 von `review` sind offen. Ein Nachweis für Claude gilt nie für Codex und umgekehrt. Es gibt keine echten Screenshots; die Beispiele in dieser Doku sind erfunden.

Lizenz: MIT ([Lizenz](.plugins/plugin-manager/docs/license.md)). Änderungen: [CHANGELOG](CHANGELOG.md).

## ⚡ Schnellstart

### Was du brauchst

- Claude oder Codex.
- Python 3.10 oder neuer.
- Für Build und Prüfung einer Site: Node 22.23.4 oder neuer und npm, zu installieren auf macOS mit `brew install node`, auf Windows mit `winget install OpenJS.NodeJS.LTS`, sonst von [nodejs.org](https://nodejs.org). `setup` prüft das vor dem Installieren.
- Für die Vorschau zusätzlich `ps` und `lsof` (unter Windows nicht vorhanden).
- Einen lokalen Ordner als **Websiteprojekt**. Git ist nicht nötig.

Kein Skill installiert Werkzeuge. Alles Weitere steht in den [Voraussetzungen](.plugins/plugin-manager/docs/prerequisites.md) und in der [Architektur](.plugins/plugin-manager/docs/architecture.md).

### Erste Schritte

1. Installiere das Plugin über den Marketplace: [Installation](.plugins/plugin-manager/docs/de/installation.md). Danach öffne eine neue Unterhaltung. Wird es nicht angeboten, prüfe den Zugriff auf das Repository, synchronisiere den Marketplace und starte die App neu.
2. Öffne den Ordner deines Websiteprojekts.
3. Rufe den geführten Einstieg auf: `/website-manager:start` (Codex: `$website-manager:start`) und sage zum Beispiel „Erstelle eine Website für demo.example“. Beim ersten Mal fragt dich der Assistent nach der Sprache, in der er mit dir sprechen soll.
4. Er führt dich über Einrichtung, Briefing und Entwürfe zur Startseite. Installiere die Pakete selbst (`npm install` im Site-Ordner) oder bestätige es, wenn er danach fragt.
5. Zum Ansehen: `/website-manager:preview` (Codex: `$website-manager:preview`).

Willst du zuerst nur sehen, was passieren würde: „Zeig mir, was das Anlegen von demo.example ändern würde.“ An der Website wird dabei nichts geschrieben, installiert oder gebaut.

### Gut zu wissen

- **Dein Auftrag ist die Freigabe** für genau das, was er nennt. Vorher fragt der Assistent, wenn Dateien betroffen wären, die der Auftrag nicht erkennen lässt, wenn Inhalt von dir verloren ginge oder wenn etwas Ungenanntes passieren würde, etwa eine Installation. Kein Skill committet, pusht oder veröffentlicht.
- **Die Site wird nie geraten.** Es gilt die, die du nennst (Domain, Ordner, Titel, Alias, immer der ganze Name), sonst die im Arbeitsverzeichnis, die einzige oder die zuletzt benutzte (der Assistent sagt es). Sonst fragt er.
- **Nichts wird „repariert“, indem es überschrieben wird.** Alte oder unbekannte Formate werden abgelehnt; es gibt keine automatische Umwandlung.
- **Antworten** sind kurz. Technische Details bekommst du auf Nachfrage. „Bestanden“ oder „gebaut“ heißt: In diesem Aufruf gelaufen und erfolgreich.
- **Deine Daten** liegen im Websiteprojekt (`sites/`, `.project/`, Entwürfe mit Bildern und Schriften unter `.drafts/`, `.tmp/` samt Zeile in `.gitignore`, ein Eintrag in `.claude/launch.json`). Serverprotokolle und Sicherungen liegen im Temp-Ordner des Systems, nichts im installierten Plugin. Es wird nur das gewählte Websiteprojekt gelesen.
- **Grenzen:** `edit` ändert Texte und Bilder vorhandener Seiten (`src/pages/index.astro` und gebaute Seiten), legt keine an und baut kein Layout um. Nach einer solchen Änderung an einer von `setup` erzeugten Datei meldet `setup create` `conflict`, `setup verify` behält sie (`modified (kept)`). Blog, Formulare und Updates bestehender Sites gibt es nicht.
- **Wenn ein Skill meldet, dass eine Datei des Plugins fehlt:** Aktualisiere das Plugin und öffne eine neue Unterhaltung.
- Aktualisieren oder Entfernen des Plugins ändert und löscht deine Websiteprojekte nicht.

## 🛠 Features

### :start

Geführter Einstieg: sagt, wo deine Website steht, und führt dich zum nächsten Schritt bis zur umgesetzten Website.

📖 [:start – Mehr dazu](.plugins/plugin-manager/docs/de/skills/start.md)

### :setup

Legt eine statische Astro-Site an oder übernimmt einen Ordner, zeigt Änderungen vorab und prüft Build und Check.

📖 [:setup – Mehr dazu](.plugins/plugin-manager/docs/de/skills/setup.md)

### :brief

Klärt mit dir Zweck, Zielgruppe, Angebot, Ton und Farben, bevor etwas gestaltet wird.

📖 [:brief – Mehr dazu](.plugins/plugin-manager/docs/de/skills/brief.md)

### :design

Zeigt drei Richtungen zur Auswahl, arbeitet eine zum Entwurf der Startseite aus, verbessert ihn mit deinem Feedback und hält deine Freigabe fest.

📖 [:design – Mehr dazu](.plugins/plugin-manager/docs/de/skills/design.md)

### :implement

Überträgt das freigegebene Design auf deine Website und übernimmt vorhandene Inhalte.

📖 [:implement – Mehr dazu](.plugins/plugin-manager/docs/de/skills/implement.md)

### :preview

Zeigt deine Site lokal: Server starten, abfragen, beenden und die gelieferte Seite prüfen.

📖 [:preview – Mehr dazu](.plugins/plugin-manager/docs/de/skills/preview.md)

### :review

Prüft Auffindbarkeit in Suchmaschinen, Barrierefreiheit, Texte, fehlende Angaben und fremde Anbieter und setzt nur um, was du freigibst.

📖 [:review – Mehr dazu](.plugins/plugin-manager/docs/de/skills/review.md)

### :edit

Ändert Texte und Bilder der gebauten Seiten, mit Sicherung, Build und Prüfung.

📖 [:edit – Mehr dazu](.plugins/plugin-manager/docs/de/skills/edit.md)

### :publish

Platzhalter: sagt ehrlich, dass Veröffentlichen nicht verfügbar ist.

📖 [:publish – Mehr dazu](.plugins/plugin-manager/docs/de/skills/publish.md)
