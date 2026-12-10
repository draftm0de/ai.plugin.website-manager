# 🛠 Skills

**Deutsch** | [English](../en/skills.md)

[Start](../../../../README.md) · [Installation](installation.md) · [Skills](skills.md) · [Begriffe](concepts.md)

Ein Skill ist vergleichbar mit einer Arbeitsanleitung für einen Mitarbeiter.

Er beschreibt, wie der KI-Assistent eine bestimmte Aufgabe erledigen soll, welche Regeln dabei gelten und welche Schritte einzuhalten sind.

Website Manager bringt die folgenden Skills mit, je einen pro Aufgabe. In Claude Code rufst du sie mit `/` und ihrem Namen auf, in Codex mit `$`; beide Formen stehen bei jedem Skill. In ChatGPT beschreibst du die Aufgabe oder wählst den Skill aus.

## 📖 Skills

### brief

`/website-manager:brief` · Codex: `$website-manager:brief`

Erarbeitet mit dir die inhaltliche Richtung einer Website, bevor etwas gestaltet wird: Zweck, Zielgruppe, Angebot, Ton und Farben. So entstehen Entwürfe auf einer bestätigten Grundlage. Der Skill gestaltet nichts und ändert keine Datei der Website.

📖 [/website-manager:brief – Mehr dazu](skills/brief.md)

### design

`/website-manager:design` · Codex: `$website-manager:design`

Entwickelt aus dem bestätigten Briefing den Entwurf deiner Startseite: zuerst drei Richtungen zur Auswahl, dann eine davon ausgearbeitet und mit deinem Feedback verbessert, bis du sie freigibst. Deine Website ändert sich dabei nicht.

📖 [/website-manager:design – Mehr dazu](skills/design.md)

### edit

`/website-manager:edit` · Codex: `$website-manager:edit`

Ändert Texte, Abschnitte und Bilder auf einen konkreten Auftrag: auf der Startseite (`src/pages/index.astro`) und auf allen Seiten, die [`implement`](skills/implement.md) gebaut hat, auch etwa „ein neues Hero-Bild“. Neue Seiten, Layoutänderungen, Blog, neue Sites und Veröffentlichung sind nicht verfügbar.

📖 [/website-manager:edit – Mehr dazu](skills/edit.md)

### implement

`/website-manager:implement` · Codex: `$website-manager:implement`

Überträgt ein freigegebenes Design auf deine echte Website, mit allen Seiten aus dem Seitenplan. Was schon auf deiner Website steht, wird übernommen. Veröffentlicht wird nichts.

📖 [/website-manager:implement – Mehr dazu](skills/implement.md)

### preview

`/website-manager:preview` · Codex: `$website-manager:preview`

Zeigt eine Website deines Projekts lokal im Browser. Der Skill startet den Entwicklungsserver, prüft, dass die Seite wirklich antwortet, und gibt dir die Adresse. Er installiert nie Abhängigkeiten.

📖 [/website-manager:preview – Mehr dazu](skills/preview.md)

### publish

`/website-manager:publish` · Codex: `$website-manager:publish`

Sagt dir ehrlich, dass Veröffentlichen **nicht verfügbar** ist. Der Skill veröffentlicht nichts und behauptet nie, eine Veröffentlichung sei möglich, vorbereitet oder erledigt. `publish` ist ein Platzhalter.

📖 [/website-manager:publish – Mehr dazu](skills/publish.md)

### review

`/website-manager:review` · Codex: `$website-manager:review`

Prüft eine Website: Auffindbarkeit in Suchmaschinen (SEO), Barrierefreiheit, Texte, fehlende Angaben und was sie speichert oder von fremden Anbietern lädt. Du siehst jeden Befund, und nur was du freigibst, ändert deine Site. Es gibt kein Ranking-Versprechen; GEO (Optimierung für KI-Antworten) ist nicht verfügbar.

📖 [/website-manager:review – Mehr dazu](skills/review.md)

### setup

`/website-manager:setup` · Codex: `$website-manager:setup`

Legt den Ordner einer statischen Astro-Website an oder übernimmt einen vorhandenen und prüft die Einrichtung. Du bekommst eine Site unter `sites/<site-id>/`, die im Projekt eingetragen ist. Bestehende Sites aktualisieren kann der Skill nicht.

📖 [/website-manager:setup – Mehr dazu](skills/setup.md)

### start

`/website-manager:start` · Codex: `$website-manager:start`

Der geführte Einstieg: Er sagt dir, wo dein Websiteprojekt steht, und führt dich zum nächsten Schritt. So kommst du von „Ich brauche eine Website“ bis zur umgesetzten Website, ohne die einzelnen Skills zu kennen. Veröffentlichen ist nicht verfügbar.

📖 [/website-manager:start – Mehr dazu](skills/start.md)

<hr>

Diese Seite wird automatisch über `/plugin-manager:docs` (in Codex: `$plugin-manager:docs`) erstellt. Ändere sie nicht von Hand.
