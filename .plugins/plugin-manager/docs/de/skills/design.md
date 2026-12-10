# :design

**Deutsch** | [English](../../en/skills/design.md)

[Start](../../../../../README.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Begriffe](../concepts.md) · [Entwicklung](../development.md) · [Gemeinsame Dateien](../files.md)

## Beschreibung

Entwickelt aus dem bestätigten Briefing den Entwurf deiner Startseite: zuerst drei Richtungen zur Auswahl, dann eine davon ausgearbeitet und mit deinem Feedback verbessert, bis du sie freigibst. Deine Website ändert sich dabei nicht.

## Ablauf

Aufruf: `/website-manager:design` (Codex: `$website-manager:design`). Voraussetzung sind eine fertig eingerichtete Site und ein bestätigtes Briefing ([`brief`](brief.md)).

1. Der Assistent zeigt drei Richtungen nebeneinander, jeweils den ersten Bildschirm und zwei weitere Abschnitte, mit unterschiedlichen Gestaltungsmustern wie Kacheln oder Schritten. Vorhandene Bilder verwendet er wieder. Du wählst eine oder mischst sie. Vorher fragt er, ob du Seiten kennst, die dir gefallen (Link oder Screenshot, ohne Begründung), und ob er sich an deine gespeicherten Farben halten soll. Zwei Richtungen orientieren sich an genannten Seiten, eine bleibt frei; kopiert wird nichts. Wählt er die Farben frei, werden die der gewählten Richtung deine neue Palette.
2. Er arbeitet die gewählte Richtung zu einem Entwurf aus. Weitere Varianten gibt es auf Wunsch.
Bilder: Deine eigenen Fotos haben Vorrang. Sonst erzeugt der Assistent über Codex passende Demobilder, aber erst nach deinem Ja; sie sind als Demobild gekennzeichnet. Dafür muss Codex installiert und angemeldet sein, die Bildbeschreibung geht an OpenAI und zählt gegen dein Kontingent.

Nach der Wahl der Richtung empfiehlt er einen Aufbau (eine Seite, Startseite mit Unterseiten, mehrere Seiten) mit Seitenliste; du entscheidest. Entworfen wird eine Vorlage je Seitenart.

3. Bevor du etwas siehst, öffnet er die Seiten in Desktop- und Handybreite, misst Ausrichtung und Abstände und bessert nach. Ohne Browser sagt er das.
4. Aus deinem Feedback entsteht eine neue Revision. Klingt eine Änderung grundsätzlich („ohne ‚Mein Team‘“), fragt er, ob das generell gilt, und merkt es sich nur nach deinem Ja.
5. Gibst du ein konkretes Layout der gezeigten Revision frei („Ja, Revision 2, Variante A bauen“), speichert er die Freigabe. Er sagt vorher, dass der Bau die Startseite und alle Seiten des Seitenplans samt Layouts und Stilen neu schreibt; vorhandene Inhalte werden übernommen, die Originale bleiben gesichert.
6. Die Umsetzung macht [`implement`](implement.md), ohne noch einmal zu fragen.

### Was eine Variante sein muss

- Eine vollständige Startseite in einer HTML-Datei in der Sprache der Website, mit der bestätigten Hauptfarbe und genau einer Hauptüberschrift.
- Gibt es mehrere Varianten, unterscheiden sie sich deutlich im Aufbau. Ein Farbwechsel ist keine zweite Variante.
- Ausführliche Beispieltexte, auch erfunden, sichtbar als Beispieltext gekennzeichnet; keine erfundenen Kundenstimmen.
- Keine erfundenen Fakten. Preise, Zahlen, Jahre oder Auszeichnungen stehen nur als gekennzeichnete offene Angaben da. Diese Prüfung findet Muster und beweist nicht, dass nichts erfunden ist.

„Variante A gefällt mir“ ist Feedback, keine Freigabe. Eine neuere Revision macht eine ältere Freigabe veraltet.

### Ansehen

Öffne `index.html` im Revisionsordner. Wenn dein Host keine lokalen Dateien öffnet, kann der Assistent den Ordner lokal auf `127.0.0.1` bereitstellen. Prototypen enthalten keine Skripte und laden nichts von fremden Servern; Bilder und Schriften liegen bei ihnen. Mitgeliefert sind die frei lizenzierten Schriften Archivo, Fraunces und Manrope. Weitere frei lizenzierte Schriften von Google Fonts lädt der Assistent bei Bedarf als Datei in dein Projekt und sagt dir, welche; übertragen wird dabei nur der Schriftname.

## Beispiel

Erfundenes Beispiel, kein aufgezeichneter Lauf:

> **Du:** `/website-manager:design` Zeig mir Entwürfe für die Startseite von demo.example.
>
> **Assistent:** Ich habe drei Richtungen: A mit großem Einstiegsbild, B mit Leistungsliste, C ruhig und textbetont. Welche gefällt dir, oder soll ich mischen?

## Liest und schreibt

- **Liest:** das bestätigte Briefing, das gemerkte Projektwissen und den Ablaufstand.
- **Schreibt:** `.drafts/<site-id>/images/` (Bilder), `.drafts/<site-id>/designs/` (Richtungen, Varianten, Vergleichsseite, Prüfwerte, Feedback; nicht in Git, dafür legt der Ablauf beim ersten Schreiben `.drafts/.gitignore` an), `.project/sites/<site-id>/knowledge.json` (Gemerktes und gewählte Richtung), `flow.json` und, wenn du Farben frei wählen ließest, das Briefing mit seinem Verlauf. Registrierte Revisionen bleiben unverändert. Unter `sites/` wird nichts geschrieben.
- **Beim ersten Mal:** deine Bedienersprache in `.plugins/operator.json`.
