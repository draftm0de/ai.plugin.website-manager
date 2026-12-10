# :review

**Deutsch** | [English](../../en/skills/review.md)

[Start](../../../../../README.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Begriffe](../concepts.md) · [Entwicklung](../development.md) · [Gemeinsame Dateien](../files.md)

## Beschreibung

Prüft eine Website: Auffindbarkeit in Suchmaschinen (SEO), Barrierefreiheit, Texte, fehlende Angaben und was sie speichert oder von fremden Anbietern lädt. Du siehst jeden Befund, und nur was du freigibst, ändert deine Site. Es gibt kein Ranking-Versprechen; GEO (Optimierung für KI-Antworten) ist nicht verfügbar.

## Ablauf

Aufruf: `/website-manager:review` (Codex: `$website-manager:review`). Voraussetzung: Site eingerichtet, mit `rules/seo.md` und `rules/accessibility.md`, installierten Abhängigkeiten, Lockfile und Node 22.23.4 oder neuer mit npm. Der Skill installiert nie, auch nicht bei der Umsetzung.

1. **Prüfen (Audit):** Build in das ignorierte `dist/`, danach SEO- und Barrierefreiheitsprüfung unabhängig voneinander. Bricht ein Schritt ab, wiederholt er ihn einmal und sagt es dir. Ein Aufruf nur mit „prüfe“ prüft, schreibt Vorschläge und aktualisiert die Arbeitsliste, repariert aber nichts.
2. **Im Browser prüfen:** Bei jedem Audit öffnet er die lokale Vorschau und prüft Farbkontrast, Tastaturbedienung (beides in heller und dunkler Darstellung) und 200 % Zoom. Gefundenes sind normale Befunde. Eine Prüfung gilt für eine Seite erst als erfolgt, wenn er beide Darstellungen gesehen hat; fehlt eine, nennt er sie und beendet keinen Befund dieser Prüfung. Bricht ein Schritt im Browser ab, wiederholt er ihn einmal und sagt es dir; bricht er wieder ab, nennt er die Prüfung als abgebrochen. Ohne Browser oder Vorschau nennt er diese Prüfungen als offen.
   Die Screenreader-Prüfung läuft nur, wenn du sie verlangst: `/website-manager:review <site> screenreader`. Selbst anhören: Seite mit [`preview`](preview.md) öffnen, dann VoiceOver (macOS `Cmd+F5`) oder die Windows-Sprachausgabe (`Strg+Windows+Eingabe`) starten.
3. **Entscheiden:** Er zeigt neue und noch offene Befunde, Abgelehntes nur als Anzahl. Der Bericht endet mit der Frage, ob ihr die offenen Punkte durchgehen wollt (zum Anklicken, wo die Oberfläche das kann; fehlt nur deine Internetadresse, fragt er direkt danach). Nach deinem Ja fragt er je Befund einmal, ob er ihn umsetzen, offen lassen oder nie umsetzen soll, zum Anklicken, wo die Oberfläche das kann. Ohne Antwort bleibt der Befund offen. Du kannst auch direkt je Befund-ID sagen, was gilt (zum Beispiel „SEO-001 freigeben“). Willst du bei einem Vorschlag etwas so lassen, ändert er zuerst den Vorschlag und zeigt ihn dir.
4. **Umsetzen:** Nur freigegebene Vorschläge, danach prüft er selbst noch einmal.

| Entscheidung | Bedeutung |
|---|---|
| `proposed` | offen |
| `approved` | freigegeben |
| `deferred` | später |
| `wont-do` | wird nicht umgesetzt; er merkt es sich mit deinem Grund und fragt nicht wieder |

Eine getroffene Entscheidung ändert sich nur auf deinen ausdrücklichen Wunsch. Eine Freigabe gilt für genau den gezeigten Vorschlag und seinen Ausgangstext; ändert sich einer davon, wirst du neu gefragt. Hast du den Vorschlag einer ID noch nicht gesehen, zeigt er ihn mit der betroffenen Datei und wartet auf dein Ja.

### Ergebnisse eines Prüflaufs

| Zustand | Bedeutung |
|---|---|
| `clean`, `clean-with-warnings` | keine Fehler |
| `errors` | technische Fehler vorhanden |
| `incomplete` | Werkzeug, Abhängigkeit, Lockfile, Build oder lesbare Ausgabe fehlt; gilt nie als sauber. Fehlen Abhängigkeiten, führe `npm ci` im Site-Ordner aus |
| `readonly-violated` | eine Projektdatei hat sich während der Prüfung geändert; sie wird genannt, nicht zurückgesetzt |

### Befunde

- Technische Fehler, Warnungen und redaktionelle Empfehlungen bleiben getrennt.
- Bei jedem Lauf liest der Assistent deine Texte: Ton, Verständlichkeit, Widersprüche und Schreibfehler. Was auffällt, ist ein Vorschlag, den du entscheidest. Ob eine Angabe wahr ist, wird nicht geprüft. Er schlägt auch Angaben vor, die Besucher üblicherweise erwarten und nicht finden, etwa Öffnungszeiten; die Angaben selbst kommen von dir. Impressum, Datenschutz und Rechtsfragen prüft er nicht. Der Bericht sagt, ob die Texte diesmal gelesen wurden.
- Der Bericht nennt, was deine Website von fremden Anbietern lädt und ob sie etwas im Browser speichert. Ob du dafür einen Cookie-Banner brauchst, entscheidet er nicht und legt keinen an. Er weist darauf hin, dass dafür eine Zustimmung nötig sein kann, und sagt, dass er das nicht beurteilt hat. Was erst beim Benutzen der Seite hinzukommt, sieht er nicht. Findet er nichts, sagt er das.
- Der Bericht enthält die Befunde mit Vorschlag und Stand, Erledigtes, den Stand der Browserprüfung und eine Liste dessen, was nicht geprüft wurde. Die Antwort eines Laufs ist dieser Bericht, vollständig und unverändert.
- Zeigt deine Website noch Platzhalter, nennt der Bericht jeden als offen und fragt nach den Angaben.
- IDs bleiben stabil, Entscheidungen bleiben über Läufe erhalten.
- Erledigtes wird ganz entfernt, sobald ein vollständiger Lauf nach erfolgreichem Build es nicht mehr meldet. Kommt das Problem wieder, ist es ein neuer Befund.
- Bei dir bleiben: Text auf Bildern und Verläufen, das Anhören mit einem Screenreader, das Gefühl bei Tastatur und Zoom und der Wahrheitsgehalt. Diese Punkte gelten nie als bestanden. Als gut lesbar nennt er eine Seite nur, wenn er jeden ihrer Texte gemessen hat; sonst sollst du selbst hinsehen.
- Vorschläge erfinden keine Fakten, Bewertungen oder strukturierten Daten.
- Suchmaschinen-Registrierung, DNS und Weiterleitungen machst du selbst.

### Die Arbeitsliste

Je Website gibt es genau eine Datei, `.project/sites/<site-id>/optimize.json`. Sie enthält nur, was nicht erledigt ist, jeweils mit Status und Erfassungsdatum. Laufberichte und Historie gibt es nicht, die Datei wächst also nicht mit der Zahl der Läufe. Dateien früherer Versionen unter `.project/reports/` liest das Plugin nicht mehr; du kannst sie entfernen.

### Wenn die Arbeitsliste den Lauf stoppt

Die Liste wird erzeugt. Eine Änderung von Hand (auch nur umgewandelte Zeilenenden) oder eine Beschädigung stoppt alle Befehle vor dem Bauen, ohne die Datei anzufassen. Stelle sie aus deiner Sicherung wieder her.

### Nicht verfügbar

GEO, Lighthouse, Linkgraph-Prüfung, getrennte Abhängigkeitskopie, Live-Crawling, Messung von Rankings oder Besuchern.

## Beispiel

Erfundenes Beispiel, kein aufgezeichneter Lauf:

> **Du:** `/website-manager:review` demo.example
>
> **Assistent:** Es gibt keine Fehler, aber Warnungen. Auf der Startseite ist die Beschreibung für Suchergebnisse zu kurz; ein Vorschlag liegt vor. Wollen wir den offenen Punkt durchgehen?

## Liest und schreibt

- **Liest:** die Site, ihre Regeln, die Markenregeln unter `.project/brand/`, das gespeicherte Briefing (für Ton und Sprache der Texte) und die Arbeitsliste.
- **Schreibt:** nur die Arbeitsliste `.project/sites/<site-id>/optimize.json`; der Build erzeugt `dist/` und `.astro/`.
- **Ändert deine Site nur bei der Umsetzung:** die eine Projektdatei des freigegebenen Vorschlags, oder von Hand genau im beschriebenen Umfang.
- **Startet für die Browserprüfung:** die lokale Vorschau (wie [`preview`](preview.md)), dabei kann `.claude/launch.json` einen Eintrag bekommen.
- **Nie:** Installation, Commit, Push, Änderung von Regeln, `package.json`, Lockfile oder Manifest.
- **Beim ersten Mal:** deine Bedienersprache in `.plugins/operator.json`.

Geheimnisse in der Prüfausgabe werden musterbasiert geschwärzt; das erkennt nicht alles.
