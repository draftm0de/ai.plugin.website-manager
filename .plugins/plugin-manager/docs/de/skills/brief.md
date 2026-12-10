# :brief

**Deutsch** | [English](../../en/skills/brief.md)

[Start](../../../../../README.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Begriffe](../concepts.md) · [Entwicklung](../development.md) · [Gemeinsame Dateien](../files.md)

## Beschreibung

Erarbeitet mit dir die inhaltliche Richtung einer Website, bevor etwas gestaltet wird: Zweck, Zielgruppe, Angebot, Ton und Farben. So entstehen Entwürfe auf einer bestätigten Grundlage. Der Skill gestaltet nichts und ändert keine Datei der Website.

## Ablauf

Aufruf: `/website-manager:brief` (Codex: `$website-manager:brief`). Voraussetzung ist eine fertig eingerichtete Site ([`setup`](setup.md)); sonst stoppt der Skill und sagt, was fehlt.

1. Er nimmt, was schon bekannt ist (dein erster Auftrag, ein früheres Briefing), und fragt nicht noch einmal danach.
2. Er stellt höchstens vier kurze Fragen auf einmal, jeweils mit einem Vorschlag.
3. Er schlägt zwei oder drei Farbpaletten mit je einem Satz Begründung vor.
4. Nach jeder Runde speichert er und zeigt dir, was bestätigt, vorgeschlagen und offen ist.
5. Sind alle Pflichtangaben bestätigt, fragt er, ob er daraus Entwürfe machen soll. Nur dein ausdrückliches Ja bestätigt das Briefing.

### Was im Briefing steht

Pflicht: Zweck, Zielgruppe, Angebot, Botschaft, gewünschte Handlung der Besucher, Ton, Sprache der Website, Gestaltungsrichtung, Farbpalette. Optional: Materialien (Texte, Bilder, Logos) und Notizen. Fakten, die du nicht genannt hast (Preise, Qualifikationen, Ergebnisse, Jahre, Zahlen), bleiben offen. Die Sprache der Website ist etwas anderes als die Sprache, in der der Assistent mit dir spricht.

### Spätere Änderungen

Speicherst du nach der Bestätigung etwas Neues, gilt die Bestätigung nicht mehr, und Entwürfe, Freigaben und Umsetzung auf dem alten Stand gelten als veraltet. Gelöscht wird nichts, deine Seite bleibt, wie sie ist.

## Beispiel

Erfundenes Beispiel, kein aufgezeichneter Lauf:

> **Du:** `/website-manager:brief` für demo.example: Fahrradreparatur in Musterstadt.
>
> **Assistent:** Wen willst du vor allem erreichen? Mein Vorschlag: Pendlerinnen und Pendler aus dem Viertel. Und was sollen Besucher tun: anrufen oder vorbeikommen?

## Liest und schreibt

- **Liest:** das Manifest, die gewählte Site, das gespeicherte Briefing und das gemerkte Projektwissen (`knowledge.json`).
- **Schreibt:** `.project/sites/<site-id>/brief.json`, jede gespeicherte Fassung unter `brief-history/` und den Ablaufstand `flow.json`. Keine Datei der Website.
- **Beim ersten Mal:** deine Bedienersprache in `.plugins/operator.json`.
