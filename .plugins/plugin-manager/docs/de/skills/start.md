# :start

**Deutsch** | [English](../../en/skills/start.md)

[Start](../../../../../README.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Begriffe](../concepts.md) · [Entwicklung](../development.md) · [Gemeinsame Dateien](../files.md)

## Beschreibung

Der geführte Einstieg: Er sagt dir, wo dein Websiteprojekt steht, und führt dich zum nächsten Schritt. So kommst du von „Ich brauche eine Website“ bis zur umgesetzten Website, ohne die einzelnen Skills zu kennen. Veröffentlichen ist nicht verfügbar.

## Ablauf

Aufruf: `/website-manager:start` (Codex: `$website-manager:start`).

1. Der Assistent liest den Stand deines Projekts, ohne etwas zu ändern. Ein vorhandenes, unbekanntes oder widersprüchliches Projekt gilt nie als leer.
2. Er sagt dir in ein, zwei Sätzen, wo das Projekt steht und was als Nächstes kommt.
3. Er führt den Schritt aus: [`setup`](setup.md), [`brief`](brief.md), [`design`](design.md), dann [`implement`](implement.md) mit den Prüfungen.
4. Angaben aus deinem ersten Auftrag (Sitename, Domain, Branche, Ort, Sprache) übernimmt er und fragt nicht noch einmal danach. Eine Domain erfindet er nie.
5. Ein späterer Aufruf macht dort weiter, wo das Projekt steht. Nichts Erledigtes wird wiederholt.

### Stände, die er unterscheidet

| Bereich | Mögliche Stände |
|---|---|
| Einrichtung | fehlt, vollständig, widersprüchlich |
| Briefing | fehlt, in Arbeit, bestätigt |
| Design | fehlt, Varianten liegen vor, wird überarbeitet, freigegeben, veraltet |
| Umsetzung | fehlt, begonnen, fertig, veraltet, von dir geändert |
| Technische und visuelle Prüfung | offen, bestanden, fehlgeschlagen (gilt nur für die zuletzt geschriebenen Dateien) |

Widersprüche und beschädigte Daten meldet er und repariert sie nicht. Hast du die Startseite nach der Freigabe selbst geändert, überschreibt er sie nicht, sondern fragt einmal, ob dein Stand der neue Ausgangspunkt ist.

### Frühere Ordner

Gibt es noch den früheren Ordner `.project/website/`, stoppen `start`, `setup`, `preview`, `review` und die Skills mit Prüfung vor der Arbeit (`brief`, `design`, `implement`, `edit`) mit einer Meldung. Gibt es noch `.project/sites/<site-id>/design/`, stoppen diese Skills und `start`. Sie lesen, schreiben und verschieben nichts darin; du ziehst selbst um (Entwürfe gehören nach `.drafts/<site-id>/designs/`, alles andere nach `.project/sites/<site-id>/`).

### Umsetzung des freigegebenen Designs

Die Umsetzung macht [`implement`](implement.md). Deine Freigabe in [`design`](design.md) ist der Auftrag; er fragt nicht noch einmal.

### Start durch einen Satz

Der Aufruf mit Skillname ist der sichere Weg. Ob dein Host den Skill schon durch einen Satz wie „Erstelle mir eine Website“ startet, ist nicht belegt (NOT RUN). Ein einzelnes Wort startet ihn nicht garantiert.

## Beispiel

Erfundenes Beispiel, kein aufgezeichneter Lauf:

> **Du:** `/website-manager:start` Erstelle eine Website für demo.example für eine fiktive Physiotherapie in Wien.
>
> **Assistent:** Für dieses Projekt gibt es noch keine Website. Ich lege zuerst die Site an, danach stimmen wir den Inhalt ab. Soll die Seite auf Deutsch sein?

## Liest und schreibt

- **Liest:** das Manifest `.project/specs/website.json`, die gewählte Site und den Ablaufstand unter `.project/sites/<site-id>/`. Die Statusabfrage selbst schreibt nichts.
- **Schreibt:** den Ablaufstand unter `.project/sites/<site-id>/`. Alles andere schreibt der jeweils aufgerufene Skill.
- **Beim ersten Mal:** die Sprache, in der er mit dir spricht, in `.plugins/operator.json`. Das ist nicht die Sprache der Website.
