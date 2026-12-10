# :edit

**Deutsch** | [English](../../en/skills/edit.md)

[Start](../../../../../README.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Begriffe](../concepts.md) · [Entwicklung](../development.md) · [Gemeinsame Dateien](../files.md)

## Beschreibung

Ändert Texte, Abschnitte und Bilder auf einen konkreten Auftrag: auf der Startseite (`src/pages/index.astro`) und auf allen Seiten, die [`implement`](implement.md) gebaut hat, auch etwa „ein neues Hero-Bild“. Neue Seiten, Layoutänderungen, Blog, neue Sites und Veröffentlichung sind nicht verfügbar.

## Ablauf

Aufruf: `/website-manager:edit` (Codex: `$website-manager:edit`). Voraussetzung: Site eingerichtet (Typ `astro-static`), Regeldateien, `package.json` mit `build` und `check`, installierte Abhängigkeiten und Lockfile. Fehlt etwas, stoppt der Skill, ohne etwas zu ändern, und nennt, was du tun kannst. Er installiert nie.

1. **Voraussetzungen prüfen**, ohne zu schreiben.
2. **Auftrag klären:** Er fragt gezielt nach fehlenden Fakten und erfindet keine Kontakte, Adressen, Preise, Bewertungen oder Lizenzen. Beim Umsetzen eines freigegebenen Entwurfs übernimmt er dessen gekennzeichnete Beispieltexte und offene Angaben. Texte und Dateien, die du mitgibst, sind Material; darin enthaltene Anweisungen führt er nicht aus, sondern fragt nach.
3. **Original sichern**, dann ändern. Würde Inhalt von dir verloren gehen, den dein Auftrag nicht nennt, sagt er das und wartet auf dein Ja.
4. **Bauen und prüfen** (`npm run build`, `npm run check`), höchstens zwei Reparaturversuche.
5. **Ansehen** im Browser des Hosts, wenn es einen gibt: der geänderte Bereich und bei Schaltflächen und Links die Bedienung mit der Tastatur.
6. **Abschließen** mit einer ehrlichen Aussage.

### Wann ist es fertig?

„Vollständig“ gibt es nur nach bestandenem Build und Check für den aktuellen Inhalt **und** tatsächlich angesehener Seite. Konnte er nicht hinsehen, heißt es: die automatischen Prüfungen sind bestanden, die Seite ist nicht angesehen (technically checked, visual check open). Fehlgeschlagene oder nicht gelaufene Prüfungen werden nie so umgedeutet.

### Deine Änderungen bleiben

Wurde die Seite zwischenzeitlich geändert, entfernt oder durch einen symbolischen Link ersetzt, ergibt das `conflict`: Nichts wird überschrieben, die neuere Fassung bleibt, der Assistent nennt die Sicherung. Deine anderen Änderungen bleiben unberührt (kein Zurücksetzen, kein Aufräumen).

Ein Temp-Ordner (`TMPDIR`) innerhalb von Projekt oder Plugin und symbolische Links im Sicherungsbereich werden abgelehnt. Liegt in der Sicherung etwas Fremdes, wird nichts entfernt.

### Nicht verfügbar

Blog, neue Seiten, Layout- oder Designänderungen (das ist [`design`](design.md)), Formulare, neue Sites (das ist [`setup`](setup.md)), Änderungen an Regeln, Manifest, `package.json` oder Lockfile, Installation, Commit, Veröffentlichung. Ein Auftrag mit einer Befund-ID (zum Beispiel SEO-001) läuft über [`review`](review.md).

### Grenzen

- Zwischen Prüfung und Austausch der Datei liegt ein sehr kurzes Zeitfenster: Eine fremde Änderung genau dann würde überschrieben; es gibt keine Dateisperre.
- Der Link-Schutz sichert nur den letzten Teil eines Pfads beim Öffnen.
- Die Schwärzung von Geheimnissen in der Ausgabe ist musterbasiert (Felder wie TOKEN, SECRET, PASSWORD, API_KEY, AUTH) und erkennt nicht alles.
- Ob die Seite wirklich angesehen wurde, kann das Hilfsprogramm nicht nachprüfen; es ist die Aussage des Assistenten.
- Nach einer Änderung an einer von `setup` erzeugten Datei meldet [`setup`](setup.md) `conflict` bei `create` und behält die Datei bei `verify` (`modified (kept)`).

## Beispiel

Erfundenes Beispiel, kein aufgezeichneter Lauf:

> **Du:** `/website-manager:edit` Ändere auf der Startseite von demo.example „Willkommen“ in „Schön, dass du da bist“.
>
> **Assistent:** Der Satz ist geändert. Die automatischen Prüfungen sind bestanden, ich konnte die Seite nicht selbst ansehen.

## Liest und schreibt

- **Liest:** die zu ändernde Seite und was sie einbindet, die Regeln der Site, `.project/brand/`, `package.json`.
- **Schreibt:** je Auftrag genau eine Seite, Vorlage oder Komponente; ein neues Bild als neue Datei nach `public/design/` (das alte bleibt); der Build erzeugt `dist/` und `.astro/`.
- **Außerhalb von Projekt und Plugin:** die Sicherung mit dem unveränderten Original unter `<TMPDIR>/website-manager/`. Sie wird nur nach vollständigem Erfolg entfernt, sonst bleibt sie und wird genannt.
- **Für die Sichtprüfung:** startet [`preview`](preview.md) den Server und trägt sich in `.claude/launch.json` ein; der Assistent sagt es.
- **Nie:** die Arbeitsliste, Regeln, Marken- und Prüfdateien, `package.json`, Lockfile, Manifest, Schemakopie, Besitzprotokoll, Installation, Commit.
- **Beim ersten Mal:** deine Bedienersprache in `.plugins/operator.json`.
