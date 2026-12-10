# :publish

**Deutsch** | [English](../../en/skills/publish.md)

[Start](../../../../../README.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Begriffe](../concepts.md) · [Entwicklung](../development.md) · [Gemeinsame Dateien](../files.md)

## Beschreibung

Sagt dir ehrlich, dass Veröffentlichen **nicht verfügbar** ist. Der Skill veröffentlicht nichts und behauptet nie, eine Veröffentlichung sei möglich, vorbereitet oder erledigt. `publish` ist ein Platzhalter.

## Ablauf

Aufruf: `/website-manager:publish` (Codex: `$website-manager:publish`).

1. Der Assistent sagt, dass Veröffentlichen nicht verfügbar ist.
2. Er nennt allgemein, was fehlt: ein zentraler Ablauf, ein Protokoll auf dem Server und der Aufruf je Site.
3. Für eine lokale Qualitätsprüfung verweist er auf [`review`](review.md). Das ist keine Veröffentlichungsprüfung.

## Beispiel

Erfundenes Beispiel, kein aufgezeichneter Lauf:

> **Du:** `/website-manager:publish` demo.example
>
> **Assistent:** Veröffentlichen ist nicht verfügbar. Wenn du die Seite lokal auf SEO und Barrierefreiheit prüfen willst: `/website-manager:review` (Codex: `$website-manager:review`).

## Liest und schreibt

- **Liest:** nur deine Bedienersprache in `.plugins/operator.json`. Kein Manifest, keine Website-Dateien, kein Netzwerk.
- **Schreibt:** höchstens diese Sprache beim ersten Mal. Keine Workflow-Datei, kein Commit, kein Push, kein Deployment.
