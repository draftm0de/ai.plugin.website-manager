# :setup

**Deutsch** | [English](../../en/skills/setup.md)

[Start](../../../../../README.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Begriffe](../concepts.md) · [Entwicklung](../development.md) · [Gemeinsame Dateien](../files.md)

## Beschreibung

Legt den Ordner einer statischen Astro-Website an oder übernimmt einen vorhandenen und prüft die Einrichtung. Du bekommst eine Site unter `sites/<site-id>/`, die im Projekt eingetragen ist. Bestehende Sites aktualisieren kann der Skill nicht.

## Ablauf

Aufruf: `/website-manager:setup` (Codex: `$website-manager:setup`).

| Was du willst | Befehl | Was passiert |
|---|---|---|
| neue Site anlegen | `create` | schreibt das Template in einen fehlenden oder leeren Ordner und trägt die Site ein |
| vorhandenen statischen Ordner übernehmen | `adopt` | trägt ihn nur ein und ändert darin keine Datei |
| vorher sehen, was sich ändern würde | `plan create` oder `plan adopt` | schreibt, installiert und baut nichts; verspricht nicht, dass ein späterer Lauf gelingt |
| bauen und prüfen | `verify` (oder `--build`) | Installation, Build und Check mit echten Ergebnissen |
| Domain nachtragen | `set-domain` | ergänzt die Domain; ID, Ordner, Port und Zuordnungen bleiben, auch eigene Änderungen an der Website; bei einer übernommenen Website nicht möglich, dort trägst du die Domain selbst ein; mit `--plan` zeigt es nur, was sich ändern würde, ohne etwas zu schreiben |

1. Der Assistent nennt Befehl und Site. Fehlt eine Angabe, fragt er genau danach.
2. Er führt den Befehl aus und sagt dir, was sich geändert hat, auch außerhalb des Site-Ordners.

### Site-ID und Domain

Die Site-ID ist ein interner Kurzname (Kleinbuchstaben, Ziffern, `-`, `.`), zum Beispiel `physio-wien`, und gleichzeitig der Ordnername. Eine Domain wird nur gespeichert, wenn du eine nennst. Ohne Domain arbeitet die Site lokal ohne öffentliche Adressen (keine Canonical-, Sitemap- oder Social-Adressen). Eine schon festgelegte Domain ändert der Skill nicht. Widersprechen sich Manifest und Site-Konfiguration, stoppt er und meldet das, ohne zu reparieren.

### Installation: nur mit deinem Ja

`verify` und `--build` führen `npm install` aus: Pakete werden heruntergeladen (npm-Registry, Netzwerk), `node_modules/` entsteht und `package-lock.json` kann neu entstehen oder sich ändern. Nennt dein Auftrag die Installation („installiere“, „mit Abhängigkeiten“ oder `--build`), läuft sie ohne Rückfrage. „Prüf die Site“ nennt sie nicht: Dann sagt der Assistent, was passieren würde, und wartet auf dein Ja. Prüfe die geänderte `package-lock.json`; ein Commit ist für lokale Arbeit nicht nötig.

Vorher prüft `setup`, ob Node und npm vorhanden sind. Fehlt eines, schreibt und installiert es nichts und nennt dir den Befehl für dein System ([Voraussetzungen](../../architecture.md)).

### Ergebnisse

| Zustand | Bedeutung |
|---|---|
| `created`, `adopted`, `verified`, `updated`, `completed`, `planned` | erledigt |
| `not-available` | diesen Befehl gibt es nicht; nichts geschrieben |
| `unchanged` | alles war schon so; nichts geschrieben |
| `needs-input` | eine Angabe fehlt, der Assistent fragt |
| `conflict`, `invalid` | abgelehnt, nichts geschrieben |
| `failed-rolled-back` | Schreiben schlug fehl, alles ist wiederhergestellt |
| `failed-partial` | Wiederherstellen schlug fehl; der Assistent nennt den Rest |
| `failed-build`, `failed-check` | Dateien und Eintrag bleiben; repariere die Datei und führe `verify` aus |

Ein nicht gelaufener Schritt heißt „nicht gelaufen“, nie „bestanden“.

### Wenn `conflict` kommt

Entweder weichen deine Angaben von der eingetragenen Site ab, oder eine erzeugte Datei fehlt oder wurde geändert. Es wird nichts überschrieben. Nimm `verify`: Er behält geänderte Dateien (`modified (kept)`).

**Bekannte Einschränkung mit [`edit`](edit.md):** Ändert `edit` eine Datei, die `setup` erzeugt hat, stimmt der gespeicherte Prüfwert nicht mehr. Ein erneutes `create` ergibt dann `conflict`, `verify` behält die Datei (`modified (kept)`). Die Prüfwerte lassen sich nicht neu setzen. Das ist eine Grenze des heutigen Umfangs, keine Reparaturanleitung.

### Nicht verfügbar

`update`, `--add-missing`, `--regenerate`, `--adopt-edits`, der Typ `astro` (Docker, Caddy) und seine Optionen, Formulare, Veröffentlichung. Sie werden abgelehnt, nie umgedeutet.

## Beispiel

Erfundenes Beispiel, kein aufgezeichneter Lauf:

> **Du:** `/website-manager:setup` Lege eine neue statische Website demo.example an, Titel „Demo Werkstatt“.
>
> **Assistent:** Die Site ist angelegt und im Projekt eingetragen. Installiert, gebaut oder geprüft wurde nichts. Soll ich die Pakete installieren und prüfen? Dabei entsteht `package-lock.json`.

## Liest und schreibt

- **Liest:** die Vorlagen und das Schema des Plugins, das Manifest, das Besitzprotokoll und den Site-Ordner.
- **Schreibt bei jedem Aufruf außer beim Planen (`complete`):** in einem eingerichteten Projekt nur, was fehlt: die Schemakopie und je Website die leere `.project/sites/<site-id>/optimize.json`. Nichts wird überschrieben; nur das Besitzprotokoll erhält den Eintrag einer wiederhergestellten Schemakopie.
- **Schreibt bei `create`:** den Site-Ordner; den Eintrag im Manifest `.project/specs/website.json`; die Schemakopie `.project/specs/website.schema.json` (nur wenn sie fehlt; eine abweichende Kopie wird nie überschrieben, `setup` meldet `conflict`, und du verschiebst sie selbst); das Besitzprotokoll `.project/specs/website.managed.json` mit Prüfwerten der erzeugten Dateien; den Arbeitsordner `.tmp/` und die zugehörige Zeile in `.gitignore`; den Ordner `.project/sites/<site-id>/` mit der leeren Arbeitsliste `optimize.json`. Gibt es noch den früheren Ordner `.project/website/`, stoppt das Plugin: verschiebe seinen Inhalt selbst nach `.project/sites/`. `adopt` schreibt dasselbe, aber keine Datei im Site-Ordner.
- **Schreibt bei `verify` und `--build`:** `node_modules/`, `dist/`, `.astro/` und gegebenenfalls `package-lock.json`.
- **Nie:** Commit, Push, Serverzugriff, Docker, globale Installationen, Änderungen außerhalb des Projekts.
- **Beim ersten Mal:** deine Bedienersprache in `.plugins/operator.json`.

### Was im Manifest steht

`$schema` = `./website.schema.json`, `version` = 2, je Site `name` (Site-ID), `domain` nur wenn genannt, `path` (`sites/<site-id>`), `type` (`astro-static`), `title` (Angabe oder Site-ID), `aliases`, `port` (Angabe, sonst automatisch ab 4321) und `environment` nur auf deinen Wunsch. Vorhandene Einträge werden nie umgeschrieben. Geprüft wird immer gegen das Schema des Plugins, nicht gegen eine lockerere Projektkopie.

### Was eine neue Site enthält

Regeln für Barrierefreiheit und SEO (`rules/`), die Prüfskripte (`npm run check`), das CSS-Grundgerüst mit Styleguide, ein Basislayout, Sitemap, `robots.txt`, eine 404-Seite, Favicon und ein Platzhalter-Bild zum Teilen (`public/assets/og-default.png`, bitte ersetzen).
