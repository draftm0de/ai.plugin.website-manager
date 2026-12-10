# :implement

**Deutsch** | [English](../../en/skills/implement.md)

[Start](../../../../../README.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Begriffe](../concepts.md) · [Entwicklung](../development.md) · [Gemeinsame Dateien](../files.md)

## Beschreibung

Überträgt ein freigegebenes Design auf deine echte Website, mit allen Seiten aus dem Seitenplan. Was schon auf deiner Website steht, wird übernommen. Veröffentlicht wird nichts.

## Ablauf

Aufruf: `/website-manager:implement` (Codex: `$website-manager:implement`). Voraussetzung ist eine Freigabe aus [`design`](design.md); sie ist dein Auftrag.

1. Der Assistent liest deine vorhandenen Seiten und bereitet die neuen vor. Echte Inhalte haben Vorrang vor Beispieltexten.
2. Hat etwas Vorhandenes im neuen Design keinen Platz, fragt er.
3. Bevor er etwas schreibt, prüft er, ob die Website gebaut werden kann (Node mit npm, installierte Pakete, Lockfile). Fehlt etwas, stoppt er, nennt dir den Befehl und ändert nichts. Installiert wird nie von selbst.
4. Er schreibt alle Seiten auf einmal. Die ersetzten Dateien bleiben als Sicherung erhalten. Hast du inzwischen etwas geändert, auch nach einer früheren Umsetzung, wird nichts geschrieben, bis du entschieden hast.
5. Er baut und prüft die Website und sieht sich die Seiten am Desktop und am Handy an.

## Beispiel

Erfundenes Beispiel, kein aufgezeichneter Lauf:

> **Du:** `/website-manager:implement` demo.example
>
> **Assistent:** Ich habe die Startseite und zwei Unterseiten geschrieben, dein Text zur Anreise ist übernommen. Die E-Mail-Adresse ist noch offen.

## Liest und schreibt

- **Liest:** den freigegebenen Entwurf, den Seitenplan und deine vorhandenen Seiten.
- **Schreibt:** Seiten, Vorlagen und Stile unter `sites/<site-id>/src/`, Bilder und Schriften unter `sites/<site-id>/public/design/`, Sicherungen unter `.drafts/<site-id>/backup/` und den Ablaufstand. Nie `package.json`, die Konfiguration oder die Regeln der Site.
- **Beim ersten Mal:** deine Bedienersprache in `.plugins/operator.json`.
