# Produktzielbild

Status: confirmed

Stand: 2026-12-01. Dieses Dokument beschreibt das bestätigte Soll des Plugins, keine Zusammenfassung des Codes. Der Nachweisstand steht nicht hier; offene, nicht belegte Punkte sind im Abschnitt „Nicht belegt (NOT RUN)“ benannt. Neue fachliche Details gelten erst nach ausdrücklicher Bestätigung als Soll.

## Zweck

Das Plugin **Website Manager** (Plugin-Name `website-manager`, Anzeigename „Website Manager“) erstellt, verwaltet und pflegt statische Astro-Websites in einem Website-Projekt (`sites/<site-id>/`) mit neun Skills:

- `start`: geführter Einstieg
- `setup`: anlegen, übernehmen, planen, prüfen, Domain nachtragen
- `brief`: inhaltliche Richtung
- `design`: Richtungen, Seitenplan, Vorlagen und Freigabe
- `implement`: freigegebenes Design auf die Website übertragen
- `preview`: lokal ansehen
- `review`: SEO, Barrierefreiheit (auch im Browser), Texte und fehlende Angaben sowie was die Website speichert oder von fremden Anbietern lädt, mit einer Arbeitsliste
- `edit`: Texte und Bilder der gebauten Seiten ändern
- `publish`: ehrlicher Platzhalter

Zielhosts sind Claude und Codex. Dieses Repository ist die alleinige Entwicklungsquelle.

## Nicht-Ziele

- Keine Erweiterung um geplante Funktionen: keine Blogbearbeitung, keine neuen Seiten oder Layoutänderungen im `edit`, kein GEO, kein Lighthouse, keine Linkgraph-Prüfung, keine isolierte Abhängigkeitskopie mit `npm ci`, keine eigene Browserintegration (genutzt wird nur das Browserwerkzeug des Hosts: mit der lokalen Vorschau, für die Entwürfe (R45) und für die von der Person genannten Seiten (R43)).
- Kein `setup update`, kein `--add-missing`, `--regenerate`, `--adopt-edits`, keine Rebaselining-Funktion für Besitz-Hashes, keine Erzeugung eines Workflow-Aufrufs.
- Keine Veröffentlichung, kein Deployment, keine Schnittstelle zu `draftmode.srv`, keine Formulare.
- Keine Kompatibilitätsaliases, keine Altformat-Unterstützung und keine automatische Migration von Projektdaten.
- Keine ZIP-/GUI-Upload-Verteilung, keine Marketplace-Kataloge im Plugin-Repository.
- Keine Installation, Commits, Pushes oder Veröffentlichung sowie keine Modelltests, nativen Hosttests, GUI-Abnahme, Netzwerkzugriffe für Tests oder Werkzeuginstallationen ohne eigene Freigabe.

## Identität, Auslieferung und Dokumentation

## R1: Plugin-Identität und Skills

Status: confirmed
Acceptance: `plugin.json` trägt den Namen `website-manager` und den Anzeigenamen „Website Manager“; unter `skills/` liegen genau die neun Skill-Ordner `start`, `setup`, `brief`, `design`, `implement`, `preview`, `review`, `edit` und `publish`, jeder mit `SKILL.md`, dessen Frontmatter-Name dem Ordnernamen entspricht; `skills/_shared` hat keine `SKILL.md`. Der Skill `review` hieß früher `optimize`; es gibt keinen Ersatznamen.
Source: skills/start/SKILL.md
Source: skills/setup/SKILL.md
Source: skills/brief/SKILL.md
Source: skills/design/SKILL.md
Source: skills/preview/SKILL.md
Source: skills/review/SKILL.md
Source: skills/edit/SKILL.md
Source: skills/implement/SKILL.md
Source: skills/publish/SKILL.md
Test: tests/contracts/test_structure.py
Test: tests/contracts/test_shared_runtime_contract.py
Test: tests/contracts/test_documentation_contract.py

## R2: Zielhosts Claude und Codex

Status: confirmed
Acceptance: Claude und Codex sind Zielhosts; für jeden Host wird je Skill getrennt berichtet, was belegt ist; ein Nachweis für einen Host gilt nie für den anderen; ohne tatsächliche Ausführung wird der Hostnachweis als `NOT RUN` berichtet.
Source: skills/start/SKILL.md
Source: skills/setup/SKILL.md
Source: skills/brief/SKILL.md
Source: skills/design/SKILL.md
Source: skills/preview/SKILL.md
Source: skills/review/SKILL.md
Source: skills/edit/SKILL.md
Source: skills/publish/SKILL.md
Test: tests/contracts/test_documentation_contract.py

## R18: Dokumentation Deutsch und Englisch

Status: confirmed
Acceptance: Die Dokumentation liegt auf Deutsch und Englisch vor; Deutsch ist die Standardsprache.
Source: tests/contracts/test_documentation_contract.py
Test: tests/contracts/test_documentation_contract.py

## R25: Dokumentation im Einzelnen

Status: confirmed
Acceptance: Die Dokumentation hat die Struktur des Plugin Managers: Startseite mit Schnellstart und einem Eintrag je Skill unter Features, je Sprache die erzeugten Seiten (Installation, Skills, Begriffe) und je Skill eine Seite unter `skills/` mit Beschreibung, Ablauf, Beispiel sowie Liest und schreibt. `README.md` und `.plugins/plugin-manager/docs/de/` sowie `README.en.md` und `.plugins/plugin-manager/docs/en/` beschreiben dieselben Fakten ohne Widerspruch zu diesem Dokument und zum Code, nennen die Grenzen (Platzhalter `publish`, Startseitenumfang von `edit`, getrennte Hostnachweise, bekannte Einschränkung zwischen `edit` und `setup`), enthalten die Installation nach dem Manager-Vertrag und duplizieren keine maßgeblichen Produktfakten.
Source: tests/contracts/test_documentation_contract.py
Test: tests/contracts/test_documentation_contract.py

## R20: Verteilung nach Manager-Vertrag

Status: confirmed
Acceptance: `plugin.json` ist kanonisch und trägt keine Version; das Host-Manifest wird daraus abgeleitet und weist keinen Drift auf; das Repository enthält keine Marketplace-Kataloge und keine ZIP-Verteilung.
Source: scripts/plugin.py
Source: scripts/verify/structure.py
Test: tests/contracts/test_structure.py
Test: tests/contracts/test_shared_runtime_contract.py
Test: tests/contracts/test_documentation_contract.py

## R34: Auslieferung benötigter Punkt-Vorlagen

Status: confirmed
Acceptance: Das Plugin führt unter `skills/` die Skeleton-Vorlagen einschließlich `.gitignore.tpl`. Punktnamen sind dort nur dieser eine Dateiname und nur unterhalb eines `templates`-Ordners eines Skills. Unter `skills/` sind keine `.env*`-Dateien, Schlüsseldateien, Punktordner oder generierten Dateien committet. `setup` läuft aus den Dateien des Plugins in einem fremden Arbeitsprojekt, ohne Quellcheckout und ohne Marketplace, und erzeugt Skeleton, Ignore-Regeln und Manifest.
Source: skills/setup/scripts/static_setup.py
Test: tests/integration/setup/test_setup_from_copy.py
Test: tests/contracts/test_template_files.py

## Runtime und übergreifende Regeln

## R3: Eigenständige Runtime

Status: confirmed
Acceptance: Die Runtime liegt unter `skills/<skill>/scripts/` bzw. `skills/_shared/` (ohne `SKILL.md`); sie enthält keine fest eingebauten Entwicklerpfade und keine Abhängigkeit zu fremden Checkouts, `ai.plugins` oder dem Wurzel-`scripts/`; im autorisierten Produktbetrieb liest und bearbeitet sie nur das ausdrücklich ausgewählte Websiteprojekt im Rahmen des jeweiligen Skill-Vertrags.
Source: skills/_shared/scripts/which_site.py
Source: skills/_shared/scripts/site_common/manifest.py
Source: skills/setup/scripts/site_setup.py
Source: skills/preview/scripts/control.py
Source: skills/review/scripts/audit.py
Test: tests/contracts/test_shared_runtime_contract.py
Test: tests/contracts/test_setup_contract.py
Test: tests/contracts/test_preview_contract.py
Test: tests/contracts/test_review_contract.py
Test: tests/integration/sites/test_which_site_entry.py
Test: tests/integration/preview/test_side_effects_and_copy.py
Test: tests/integration/review/test_isolated_copy.py

## R4: Nur aktuelle Formate

Status: confirmed
Acceptance: Es gibt nur das aktuelle Format: keine Aliase für Plugin- oder Skill-Namen, keine Altformat-Erkennung, keine Fallback-Suche und keine automatische Migration; Dateien, die das Plugin im Websiteprojekt anlegt oder pflegt, sind Startdateien (seed): ein erneutes Einrichten oder Abgleichen überschreibt sie nie, und eine Änderung ihres Aufbaus verlangt eine ausdrückliche Migration (eine abweichende Schemakopie ergibt in `setup` `conflict`, auch eine unveränderte frühere; die Person verschiebt sie, danach wird die aktuelle angelegt); nicht unterstützte Formen (Typ `astro`, entfernte Felder, ungültiges Manifest) werden mit konkretem Grund vor jedem Schreibzugriff, Build, Prozessstart und jeder Installation abgelehnt, Nutzerdaten bleiben byte-gleich.
Source: skills/_shared/scripts/site_common/manifest.py
Source: skills/setup/scripts/static_setup.py
Test: tests/unit/manifest/test_manifest.py
Test: tests/integration/setup/test_manifest_contract.py
Test: tests/integration/preview/test_manifest_contract.py
Test: tests/integration/review/test_manifest_contract.py
Test: tests/integration/edit/test_manifest_contract.py

## R41: Einfache Sprache für Menschen ohne Technikwissen

Status: confirmed
Acceptance: Wer das Plugin benutzt, ist keine Technikerin und kein Techniker. Alles, was die Person liest (Berichte, Fragen, Zwischenmeldungen, Abschlussantworten und Meldungen), ist in einfacher Sprache: kurze Sätze, Alltagswörter, keine internen Nummern, Dateinamen, Befehlsnamen von Werkzeugen, Selektoren oder Messwerte; was nötig ist (etwa der Aufruf einer Funktion), wird als genau dieser eine Text genannt. Ausnahmen bei den Dateinamen: die Frage vor einer Installation (R9), die `package-lock.json` nennt, und die Fehler- und Stoppmeldungen nach `.plugins/plugin-manager/docs/standards/messages.md`, deren Ursache den betroffenen Ordner oder die Datei mit Pfad nennt. Befehle, die die Person kopieren soll (etwa `brew install node`, `npm install` im Site-Ordner), stehen als genau dieser Text in der Meldung. Technische Einzelheiten gibt es nur auf Nachfrage. Auch was der Host während der Arbeit zeigt (Schrittliste, Beschreibungen der Arbeitsschritte), steht in der Operator-Sprache und in Alltagswörtern; eine Schrittliste, die vor dem Lesen der Sprache angelegt wurde, wird danach ersetzt. Der Bericht von `review` sagt, was offen ist, was die Person tun kann, was erledigt ist, was angesehen wurde und was nicht geprüft wurde. Nichts Ungeprüftes wird als in Ordnung dargestellt.
Source: skills/_shared/references/style.md
Source: skills/review/scripts/run_report.py
Source: skills/_shared/scripts/website_messages.py
Source: skills/review/SKILL.md
Test: tests/integration/review/test_report_text.py
Test: tests/contracts/test_style_contract.py
Test: tests/unit/website_messages/test_page_names.py

## R7: Exit-Codes, Belegpflicht, Geheimnisse

Status: confirmed
Acceptance: Exit 0 bedeutet Erfolg, 1 STOP (Meldung im Standard-Layout nach `.plugins/plugin-manager/docs/standards/messages.md`: auf stderr oder als Feld `message` eines Ergebnisses), 2 ASK; „bestanden“, „gebaut“ oder „bereit“ wird nur gemeldet, wenn die Prüfung in diesem Aufruf lief und mit 0 endete (nicht gelaufene Schritte erscheinen als nicht gelaufen, nie als bestanden); Dateisystem- und Prozessfehler enden als Meldung im Standard-Layout statt Traceback; keine Geheimnisse in Dateien, Kommandozeilen, Berichten oder Ausgaben: Prüfausgaben werden als Textende (2000 Zeichen) wiedergegeben, bekannte Geheimnisfelder (Namen mit TOKEN, SECRET, PASSWORD, PASSWD, API_KEY, AUTH, auch `Authorization`/`Proxy-Authorization`) werden vor der Kürzung geschwärzt (quotierte Werte vollständig, andere Werte samt Schema bis Zeilenende); das ist eine Musterliste, keine vollständige Erkennung.
Source: skills/_shared/scripts/site_common/errors.py
Source: skills/_shared/scripts/website_messages.py
Source: skills/_shared/scripts/site_common/redact.py
Test: tests/contracts/test_messages.py
Test: tests/integration/redact/test_redaction.py
Test: tests/integration/sites/test_which_site_messages.py
Test: tests/unit/sites/test_sites.py
Test: tests/integration/sites/test_which_site_entry.py
Test: tests/integration/messages_base/test_fallback_call.py
Test: tests/unit/redact/test_redact.py
Test: tests/integration/preview/test_control.py
Test: tests/integration/review/test_audit.py
Test: tests/integration/review/test_report_and_guard.py
Test: tests/integration/edit/test_checks_and_finish.py

## R17: Kommunikation mit der Person

Status: confirmed
Acceptance: Wie mit der Person gesprochen wird, steht einmal in der gemeinsamen Referenz `skills/_shared/references/style.md`; jeder Skill liest sie nach den Sprachregeln und führt keine Kopie davon. Die Antwortsprache kommt ausschließlich aus der gespeicherten Operatorsprache (R27); einzige Ausnahme ist ein Fehler des Sprach-Helfers selbst, bevor eine Sprache gespeichert ist: dann gilt die Sprache des Textes der Person. Die Person wird in jeder Antwort geduzt (deutsch „du“, nie „Sie“; in anderen Sprachen die vertraute Form), nicht nur in Fehlermeldungen. Die Referenz verlangt eigenständiges Erledigen des Auftrags, Rückfragen nur bei ergebnisrelevanten Lücken, eine kurze Schlussantwort ohne technische Details (Prozess-IDs, Ports, Exit-Codes, Hashes, Diffs) und dass eine fehlende Pflichtprüfung nie nachträglich zu „optional“ umgedeutet wird.
Source: skills/_shared/references/style.md
Test: tests/contracts/test_style_contract.py
Test: tests/contracts/test_setup_contract.py
Test: tests/contracts/test_preview_contract.py
Test: tests/contracts/test_review_contract.py
Test: tests/contracts/test_edit_contract.py
Test: tests/contracts/test_publish_contract.py

## R19: Tests und Nachweise

Status: confirmed
Acceptance: Deterministische Tests liegen unter `tests/unit/`, `tests/integration/`, `tests/contracts/` auf fiktiven Fixtures in isolierten Verzeichnissen; kein Test liest echte Website-Inhalte oder private Projektdaten; Tests werden nach tatsächlichem Verhalten klassifiziert (ein Netzwerk-/`npm`-Test ist kein Hostnachweis); Preview-Tests dürfen eigene lokale Prozesse starten, `127.0.0.1`-Ports verwenden und ausschließlich eigene, eindeutig identifizierte Testprozesse beenden; Tests mit echten externen Werkzeugen (Host-CLIs, `npm`) liegen unter `tests/native/` und verwenden isolierte Profile (`npm`: eigenes `HOME`, eigener Cache und eigene Konfiguration); echte `npm`-Tests laufen nur nach gesonderter Freigabe; Tests mit Modell oder GUI liegen unter `tests/behavior/`; `tests/behavior/` und `tests/native/` laufen nie im Standardlauf; fehlende oder nicht gelaufene Suiten melden `NOT RUN`, nie Abnahme; strukturelle und Textprüfungen gelten nicht als Verhaltensnachweis.
Source: scripts/run_tests.py
Source: scripts/run_external_tests.py
Test: tests/integration/run_tests/test_native_separation.py
Test: tests/integration/run_tests/test_empty_selection.py
Test: tests/unit/npm_profile/test_npm_profile.py
Test: tests/contracts/test_shared_runtime_contract.py
Test: tests/unit/manifest/test_manifest.py
Test: tests/integration/sites/test_which_site_entry.py

## R24: Aufrufpfade und Auslieferung

Status: confirmed
Acceptance: Für Skills mit Runtime-Einstiegspunkt (`start`, `setup`, `brief`, `design`, `preview`, `review`, `edit`; `publish` hat keinen) gilt: jeder Einstiegspunkt startet aus einer extrahierten Kopie unter einem Pfad mit Leerzeichen, anderem Arbeitsverzeichnis und ohne `PYTHONPATH`; die Aufrufmuster in den Skilltexten schreiben den Skriptpfad als ein Argument; der Skill prüft vor dem ersten Aufruf, ob sein Skript existiert, und stoppt mit Meldung, wenn der Pfad fehlt oder veraltet ist, ohne Skripte in das Websiteprojekt zu kopieren; Claude- und Codex-Pfadbehandlung sind getrennt; die `allowed-tools`-Muster decken genau die Aufrufmuster; die Runtime schreibt keinen Zustand in das installierte Plugin und nutzt nur die Python-Standardbibliothek; `publish` hat keine Skript-, Aufruf- oder Existenzprüfung.
Source: skills/_shared/scripts/which_site.py
Source: skills/start/SKILL.md
Source: skills/brief/SKILL.md
Source: skills/design/SKILL.md
Source: skills/setup/SKILL.md
Source: skills/preview/SKILL.md
Source: skills/review/SKILL.md
Source: skills/edit/SKILL.md
Source: skills/edit/scripts/edit.py
Source: skills/publish/SKILL.md
Test: tests/integration/sites/test_which_site_entry.py
Test: tests/contracts/test_setup_contract.py
Test: tests/contracts/test_preview_contract.py
Test: tests/contracts/test_review_contract.py
Test: tests/contracts/test_edit_contract.py
Test: tests/contracts/test_publish_contract.py
Test: tests/integration/preview/test_side_effects_and_copy.py
Test: tests/integration/review/test_isolated_copy.py
Test: tests/integration/edit/test_isolated_copy.py

## Projektformat und Zustand

## R5: Manifest-Vertrag

Status: confirmed
Acceptance: Jede Operation, die ein vorhandenes Websiteprojekt verwendet (`preview`, `review`, `edit`, `setup adopt|verify` sowie `setup create|plan` in einem Projekt mit Manifest), validiert `.project/specs/website.json` gegen das eigene Schema des Plugins (einziger Typ `astro-static`), nie gegen eine lockerere Projektkopie; die Schema-Kopie des Projekts muss existieren und gültiges JSON sein und wird von `preview`, `review`, `edit` und `setup verify` nicht verändert (das Ergänzen einer fehlenden Kopie nach R40, das einem Aufruf von `setup` vorausgeht, ist davon ausgenommen); ein ungültiges Manifest stoppt vor Build, Installation, Bericht, Launch-Eintrag und Prozessstart, auch bei Folgebefehlen; `setup create` für einen neuen Projektzustand legt die Schema-Kopie nur bei Fehlen an, legt ein fehlendes Manifest selbst an (nach dem aktuellen Plugin-Schema, ohne bestehende Dateien zu überschreiben und ohne unbekannte fachliche Angaben zu erfinden) und validiert es vor dem Schreiben; `publish` benötigt kein Projektmanifest. Feldbelegung von `setup create`: `$schema` = `./website.schema.json`, `version` = 2 (R29), eine Komponente mit `name` = Site-ID, `path` = angegebener Pfad, sonst `sites/<site-id>`, `type` = `astro-static`, `title` = angegebener Titel, sonst Site-ID, `aliases` = angegebene Aliase, sonst `[]`, `domain` nur bei ausdrücklicher Angabe, `port` = ausdrücklicher Port, sonst automatisch (4321 im leeren Projekt, sonst höchster effektiver Port + 1; effektiv = expliziter Port oder 4321 + Position; Kollisionen werden abgelehnt, ein automatischer Port außerhalb 1024–65535 stoppt mit dem Hinweis auf `--port`), `environment` nur bei ausdrücklicher Angabe; vorhandene Einträge werden nie umgeschrieben. Die Schemakopie des Projekts liegt unter `.project/specs/website.schema.json`.
Source: skills/_shared/scripts/site_common/manifest.py
Source: skills/setup/scripts/manifest.py
Source: skills/setup/scripts/static_setup.py
Test: tests/unit/manifest/test_manifest.py
Test: tests/unit/setup/test_schema.py
Test: tests/integration/sites/test_which_site_entry.py
Test: tests/integration/setup/test_manifest_contract.py
Test: tests/integration/setup/test_static_create.py
Test: tests/integration/preview/test_manifest_contract.py
Test: tests/integration/review/test_manifest_contract.py
Test: tests/integration/edit/test_manifest_contract.py

## R29: Manifest Version 2, Site-ID und optionale Domain

Status: confirmed
Acceptance: Das Manifest hat `version` 2. `name` ist die stabile interne Site-ID (zugleich Ordnername und Besitzschlüssel), keine Domain; `domain` ist optional und enthält ausschließlich eine ausdrücklich angegebene Domain; fehlendes `domain` heißt „Domain noch nicht festgelegt“. Aus `name`, `site.ts` oder `astro.config.mjs` wird nie eine Domain abgeleitet oder übernommen. Ohne Domain entstehen keine absoluten Canonical-, Social-, Sitemap- oder robots-Adressen und keine Platzhalterdomain. `setup create|adopt <site-id> [--domain D]`; `setup set-domain <site-id> <domain> [--plan]` trägt eine Domain später nach (mit `--plan` wird nur gezeigt, was sich ändern würde, ohne Schreibzugriff; ID, Pfad, Port und Zuordnungen bleiben; in den beiden Adressdateien wird nur die Adresszeile gesetzt, alles übrige bleibt unverändert, auch bei seither angepassten Websites; ist die Stelle nicht eindeutig oder fehlt die Datei, Konflikt ohne Schreibzugriff; das Besitzprotokoll führt eine zuvor schon geänderte Datei weiter als geändert). Eine schon festgelegte Domain ändert `set-domain` nicht (Konflikt ohne Schreibzugriff). Bei einer übernommenen Site (`adopt`) lehnt `set-domain` ohne Schreibzugriff ab, weil deren Dateien nicht dem Plugin gehören; die Person trägt die Domain dort selbst ein. Manifest und domainabhängige Konfiguration müssen übereinstimmen (`site_common/consistency.py`: Textprüfung ohne Ausführung von Code, Kommentare zählen nicht, Symlinks werden nie gefolgt; nicht erkennbare oder dynamische Konfiguration ist „nicht zuverlässig prüfbar“, nie „domainlos“); Widersprüche stoppen `setup` (Plan und `verify`), `preview` (Startpfade), `review`, `edit` und den Resolver vor Änderungen, Builds und Prozessen und werden konkret gemeldet, nie repariert.
Source: skills/_shared/scripts/site_common/manifest.py
Source: skills/_shared/scripts/site_common/consistency.py
Source: skills/setup/scripts/static_setup.py
Test: tests/unit/consistency/test_consistency.py
Test: tests/integration/setup/test_manifest_v2.py

## R21: Projektdatenformate

Status: confirmed
Acceptance: Das Manifest `.project/specs/website.json`, die Schemadatei (Plugin: `skills/_shared/resources/website.schema.json`, Projekt: `.project/specs/website.schema.json`, Verweis `"$schema": "./website.schema.json"`), das Besitzprotokoll `.project/specs/website.managed.json` die Bedienersprache `.plugins/operator.json` (R27), der Zustand je Site unter `.project/sites/<site>/` (R36: Briefing, Projektwissen, Ablaufstand und die Arbeitsliste `optimize.json`, Format `website-manager-optimize-worklist`, Version 2) sowie die Entwürfe mit ihren Bildern und Schriften unter `.drafts/` (R42, R47, R48) sind die einzigen Projektdatenformate; abgelehnt werden der Typ `astro` und die Felder `serve`, `registry`, `retention`, `dockerfile` mit konkretem Grund vor jedem Schreibzugriff, ohne Inferenz oder Migration; Manifest und Besitzprotokoll werden von `review` nie geschrieben, `edit` schreibt weder Manifest, Schemakopie, Besitzprotokoll noch Arbeitsliste.
Source: skills/_shared/scripts/site_common/manifest.py
Source: skills/setup/scripts/ownership.py
Test: tests/contracts/test_setup_contract.py
Test: tests/integration/review/test_report_and_guard.py
Test: tests/contracts/test_review_contract.py
Test: tests/integration/edit/test_manifest_contract.py

## R6: Standortwahl

Status: confirmed
Acceptance: Die Website wird nie geraten; Reihenfolge: vom Nutzer genannt (Site-ID, Domain, Ordner, Titel, Alias) > Arbeitsverzeichnis liegt in einer Site > nur eine Site vorhanden > zuletzt in der Unterhaltung benutzte Site (mit ausgesprochener Bestätigung) > Rückfrage; genannt ist eine Site nur mit einer ganzen solchen Angabe, nie mit einem Wortteil; eine unbekannte ausdrückliche Site ergibt STOP (Exit 1), eine mehrdeutige ASK (Exit 2) mit Optionen; `preview status` und `preview stop` verwenden die „zuletzt benutzt“-Regel nur nach Bestätigung; alle Skills mit Standortwahl verwenden denselben gemeinsamen Resolver.
Source: skills/_shared/scripts/site_common/sites.py
Test: tests/unit/sites/test_sites.py
Test: tests/integration/sites/test_which_site_entry.py
Test: tests/integration/preview/test_launch.py
Test: tests/integration/preview/test_control.py
Test: tests/integration/review/test_manifest_contract.py
Test: tests/integration/edit/test_prerequisites.py

## R27: Persistente Operatorsprache pro Projekt

Status: confirmed
Acceptance: Alle Skills lesen vor fachlichen Rückfragen oder Aktionen die Operatorsprache aus dem ausgewählten Projekt. Fehlt sie, wird zuerst allein nach der bevorzugten Sprache gefragt und die explizite Antwort persistiert. Spätere Aufrufe und neue Sitzungen verwenden diese Sprache ohne erneute Frage. Fällt der Helfer selbst aus, bevor eine Sprache gespeichert ist, gilt für diese eine Meldung die Sprache des Textes der Person. Ein ausdrücklicher Änderungswunsch aktualisiert nur dieses Projekt. Website- und Dokumentationssprache bleiben unabhängig. Ungültige Formate werden ohne Überschreiben abgelehnt. Das bestimmt die Sprachauswahl von R17; der übrige Kommunikationsvertrag bleibt erhalten. Der `publish`-Platzhalter nutzt dafür ausschließlich den gemeinsamen Helper und den gewählten Projektordner und liest weder Manifest noch Site-Inhalte.
Source: skills/_shared/references/operator-language.md
Source: skills/_shared/scripts/operator_language.py
Source: skills/setup/SKILL.md
Test: tests/integration/operator_language/test_operator_language.py
Test: tests/contracts/test_language_gate.py

## R28: Lokale Website-Arbeit ohne Git

Status: confirmed
Acceptance: `setup`, `preview`, `edit` und `review` benötigen weder Git-Programm noch Repository, Commit oder Remote und führen keine Git-Abfragen oder Initialisierung aus. Die Projektwurzel ist der ausdrücklich ausgewählte Ordner (`--root`, sonst Arbeitsverzeichnis), auch innerhalb eines übergeordneten Repositorys. Alle Setup-Operationen einschließlich `plan`, `adopt` und `verify` funktionieren damit. Projektlokale `.gitignore`-Regeln bestimmen weiterhin ignorierte Build-Ausgaben; globale Git-Konfiguration ist nicht erforderlich. `edit` sichert Original und Dateisnapshot, prüft erwartete Hashes und meldet Dateiänderungen. `review` erkennt hinzugefügte, entfernte und geänderte Quelldateien auch ohne Versionierung; `apply` darf freigegebene, nicht ignorierte Quelldateien bearbeiten. Snapshots folgen keinen Symlinks und lesen keine ignorierten oder privaten Dateien. Edit-Sitzungen ohne Dateisnapshot werden vor Änderungen mit Diagnose abgelehnt und bleiben erhalten. `publish` bleibt der Platzhalter ohne Git-Vorprüfung; eine Git-Pflicht gehört erst zu einer später separat spezifizierten Veröffentlichungsfunktion.
Source: skills/_shared/scripts/site_common/project_files.py
Source: skills/setup/scripts/static_setup.py
Source: skills/edit/scripts/edit.py
Source: skills/review/scripts/audit.py
Test: tests/unit/project_files/test_project_files.py
Test: tests/integration/setup/test_without_git.py
Test: tests/integration/edit/test_without_git.py
Test: tests/integration/review/test_without_git.py

## R33: Zustandsvertrag und Wiederaufnahme

Status: confirmed
Acceptance: Der versionierte Projektzustand (`flow.json`, schema_version 1; `.plugins/plugin-manager/docs/development/guided-flow.md`) unterscheidet Setup fehlt/vollständig/widersprüchlich, Briefing fehlt/in Bearbeitung/bestätigt, Designvarianten fehlen/liegen vor/werden überarbeitet/freigegeben, Umsetzung fehlt/begonnen/abgeschlossen/veraltet/vom Nutzer geändert sowie technische und visuelle Prüfung offen/bestanden/fehlgeschlagen (gebunden an den Hash der aktuellen Startseite). Zustand und tatsächliche Artefakte (Hashes) werden gemeinsam geprüft. Änderungen am Briefing oder an einer freigegebenen Revision markieren abhängige Ergebnisse als veraltet; nichts wird gelöscht. Wiederholte Aufrufe erzeugen keine Duplikate und führen Erledigtes nicht erneut aus; beschädigte oder unbekannte Zustandsformate und Symlinks werden gemeldet und nie repariert, migriert oder überschrieben. Eine Änderung der Startseite durch die Person zwischenzeitlich wird erkannt (Verweigerung ohne Überschreiben).
Source: skills/_shared/scripts/site_common/flowstate.py
Source: skills/_shared/scripts/flow.py
Test: tests/integration/flow/test_flow_state.py
Test: tests/integration/flow/test_state_validation.py
Test: tests/integration/flow/test_brief_history.py
Test: tests/integration/flow/test_new_or_incomplete_project.py
Test: tests/integration/flow/test_registered_artifacts.py
Test: tests/integration/flow/test_hand_changes.py

## Skill setup

## R8: setup – anlegen, planen, Besitzprotokoll

Status: confirmed
Acceptance: `setup create <site-id> --type astro-static` schreibt in einen fehlenden oder leeren `sites/<site-id>/` das vollständige statische Template (keine Docker-/Caddy-/Workflow-Dateien), registriert die Komponente, legt die Schema-Kopie nur bei Fehlen an, ergänzt `.tmp/` samt `.gitignore`-Eintrag, legt die leere Arbeitsliste `.project/sites/<site-id>/optimize.json` an (R36) und schreibt das Besitzprotokoll; `plan create|adopt` schreibt (auch kein Ergänzen nach R40), installiert und baut nichts und liefert dasselbe Urteil wie der echte Lauf; identische Wiederholung ergibt `unchanged` ohne Schreibzugriff; Abweichungen, geänderte oder fehlende erzeugte Dateien und fremde Schema-Kopien ergeben `conflict` ohne Schreibzugriff; ein Schreibfehler stellt alle Dateien und die Registrierung wieder her (`failed-rolled-back`, sonst `failed-partial` mit Rest); Zustände und Exit-Codes: `completed|created|adopted|verified|updated|unchanged|planned` = 0, `needs-input` = 2, alles andere = 1 (`conflict`, `invalid`, `not-available`, `failed-build`, `failed-check`, `failed-rolled-back`, `failed-partial`).
Source: skills/setup/scripts/site_setup.py
Source: skills/setup/scripts/static_setup.py
Source: skills/setup/scripts/ownership.py
Source: skills/setup/references/setup.md
Test: tests/integration/setup/test_static_create.py
Test: tests/integration/setup/test_staging_files.py
Test: tests/integration/setup/test_adopt_repetition.py
Test: tests/integration/setup/test_ownership_record.py
Test: tests/contracts/test_setup_contract.py
Test: tests/integration/run_tests/test_native_separation.py
Test: tests/native/test_real_tools.py

## R9: setup – übernehmen, prüfen, Ablehnungen

Status: confirmed
Acceptance: `setup adopt <site-id>` registriert einen vorhandenen statischen Ordner und ändert keine Datei darin (Baumhash vor und nach dem Lauf gleich); außerhalb des Site-Ordners schreibt es wie `create` den Eintrag im Manifest, die Schemakopie (nur wenn sie fehlt), das Besitzprotokoll, `.tmp/` samt `.gitignore`-Eintrag und den Zustandsordner mit der leeren Arbeitsliste (R36); blockierende Befunde (fehlende oder ungültige `package.json`, kein `build`-Skript, nicht ignorierte Build-Ausgabe, fehlender Ordner oder Symlink) ergeben `invalid` ohne Änderung, Warnungen werden gemeldet und nicht repariert; `setup verify <site-id>` führt Installation, Build und Prüfung mit echten Exit-Codes aus, regeneriert und überschreibt keine Site-Datei und meldet geänderte erzeugte Dateien als `modified (kept)`; mit `--build` laufen dieselben drei Schritte; `update`, `--add-missing`, `--regenerate`, `--adopt-edits`, `plan` ohne Operation sowie der Typ `astro` und die entfernten Docker-Optionen werden abgelehnt und nie übersetzt. Nennt der Auftrag die Installation nicht, nennt der Skill vor `verify` bzw. `--build` die Installation und `package-lock.json` und wartet auf ein Ja; Zustände und Exit-Codes des Befehls bleiben. Vor jedem Lauf mit Installation (`verify`, `--build`) prüft `setup`, ob Node und npm vorhanden sind; fehlt eines, ergibt der Lauf `invalid`, schreibt und startet nichts (das vorausgehende Ergänzen nach R40 ausgenommen) und nennt zum Kopieren den Befehl für das laufende System (macOS `brew install node`, Windows `winget install OpenJS.NodeJS.LTS`, sonst den Download von nodejs.org). Die Voraussetzung mit beiden Befehlen steht in der Dokumentation.
Source: skills/setup/scripts/static_setup.py
Source: skills/setup/SKILL.md
Test: tests/integration/setup/test_tool_precheck.py
Test: tests/integration/setup/test_static_adopt.py
Test: tests/integration/setup/test_static_create.py
Test: tests/integration/setup/test_entrypoints.py
Test: tests/contracts/test_style_contract.py

## R40: setup – Fehlendes ergänzen

Status: confirmed
Acceptance: Jeder Aufruf von `setup`, der nicht nur plant (`plan create|adopt`, R8, und `set-domain --plan`, R29), beginnt mit `complete`: In einem eingerichteten Projekt wird ohne Rückfrage angelegt, was an eigenen Dateien des Plugins fehlt (die Schemakopie, je registrierter Website die leere `.project/sites/<site-id>/optimize.json`); das ist eine bewusste Festlegung dieses Plugins, weil es nur eigene Dateien betrifft und nichts überschrieben wird. Vorhandenes wird nie überschrieben (nur das eigene Besitzprotokoll erhält den Eintrag einer wiederhergestellten Schemakopie), es wird keine Datei der Website, kein Manifest und keine `.gitignore` geändert und nichts installiert. Fehlt nichts oder ist keine Website eingerichtet, wird nichts geschrieben. Installieren und Prüfen bleiben eine eigene Frage (R9).
Source: skills/setup/scripts/static_setup.py
Source: skills/setup/scripts/site_setup.py
Source: skills/setup/SKILL.md
Test: tests/integration/setup/test_complete.py

## Skill preview

## R10: preview – Prozesssteuerung

Status: confirmed
Acceptance: Nur `control.py start|status|stop` startet, nutzt wieder oder beendet den Dev-Server; ein Prozess gilt nur bei Besitzbeweis (Protokoll, Projektwurzel, Site, Arbeitsverzeichnis, Port, PID mit gleicher Startzeit und Prozessgruppe, alle Listener der Gruppe) als eigen – Startname und Port sind nie Beweis; `start` ergibt `running-new` oder `running-reused` (kein zweiter Server) erst nach erfolgreicher HTTP-Probe, bei fremdem Listener `port-conflict` ohne Signal oder Übernahme; bei fehlenden Abhängigkeiten `needs-install`, ohne dass der Skill selbst installiert (die Person wird auf `npm install` im Site-Ordner hingewiesen); `stop` signalisiert nur nachweislich eigene Prozessgruppen; fehlende Betriebssystem-Nachweise (`ps`, `lsof`) ergeben `insufficient-evidence` ohne Schreiben, Starten oder Signalisieren; `--timeout` ist endlich, größer 0 und höchstens 600 (Standard 60 Sekunden); Zustandsdateien liegen außerhalb des Repositories (`<TMPDIR>/website-manager/`, überschreibbar mit `WEBSITE_MANAGER_STATE_DIR`) und werden sicher angelegt (exklusiv, ohne Symlinks, Modus 0600/0700); der Launch-Eintrag in `.claude/launch.json` heißt `website-manager-<site>`, folgt keinen Symlinks und lässt fremde Einträge unberührt.
Source: skills/preview/scripts/control.py
Source: skills/preview/scripts/preview.py
Source: skills/preview/references/preview.md
Test: tests/integration/preview/test_control.py
Test: tests/integration/preview/test_side_effects_and_copy.py
Test: tests/integration/preview/test_launch.py
Test: tests/integration/preview/test_launch_links.py
Test: tests/integration/preview/test_state_area_and_launch_links.py
Test: tests/unit/preview/test_state_inside.py
Test: tests/native/test_real_tools.py

## R11: preview – Seitenprüfung und Zuständigkeit

Status: confirmed
Acceptance: `control.py inspect --expect <Text>` startet, signalisiert und übernimmt nichts, ändert Manifest und Port nicht und meldet `page-confirmed` nur, wenn kanonische Adresse und Seitenname der Site entsprechen und jeder erwartete sichtbare Text vorkommt (bei einer Site ohne Domain, R29, gibt es keine kanonische Adresse: dann genügt der Seitenname, die Seite darf keine kanonische Adresse nennen, und das Ergebnis sagt, worauf die Bestätigung beruht); `page-other-site`, `page-stale`, `page-identity-only`, `page-identity-unknown` und `page-not-reachable` gelten nie als Beleg; Prozess- und Seitenergebnis werden getrennt berichtet; kein Browserwerkzeug startet einen zusätzlichen Dev-Server oder wechselt den Port, Browserwerkzeuge öffnen nur die vom Controller gelieferte oder bestätigte Adresse; ein visueller Erfolg wird nie ohne tatsächliche Sichtprüfung behauptet.
Source: skills/preview/scripts/control.py
Source: skills/preview/SKILL.md
Test: tests/integration/preview/test_inspect.py
Test: tests/integration/preview/test_side_effects_and_copy.py
Test: tests/contracts/test_preview_contract.py

## Skill review

## R12: review – Audit-Lauf und Ergebnis
Status: confirmed
Acceptance: `audit.py audit` baut in das ignorierte `dist/`, führt `seo:check` und `a11y:check` unabhängig voneinander aus und liest die echten Exit-Codes. Ergebnis ist `clean`, `clean-with-warnings`, `errors`, `incomplete` (fehlendes Werkzeug, Abhängigkeit, Lockfile, Build oder unlesbare Ausgabe, nie als sauber gemeldet) oder `readonly-violated`.
Source: skills/review/scripts/audit.py
Source: skills/review/scripts/findings.py
Source: skills/review/references/review.md
Test: tests/integration/review/test_audit.py
Test: tests/integration/review/test_report_and_guard.py
Test: tests/unit/review/test_findings.py
Test: tests/native/test_real_tools.py

## R55: review – Nur lesende Prüfung
Status: confirmed
Acceptance: `audit` vergleicht Pfade und Hashes der nicht ignorierten, nicht privaten Projektdateien vor und nach dem Lauf; eine Abweichung ergibt `readonly-violated`, wird aufgelistet und nicht zurückgesetzt. Erwartete Schreibvorgänge (ignorierte Build-Ausgabe, die Arbeitsliste) sind keine Verletzung. Der Lauf installiert nie (auch nicht in einer Kopie), committet nie und ändert keinen Site-Inhalt. Als Arbeitsstand schreibt `audit` ausschließlich die eine Arbeitsliste `.project/sites/<site>/optimize.json` (die Vorschau für die Browserprüfung nach R38 führt ihren eigenen Zustand nach R10). Symlinks werden nie gefolgt.
Source: skills/review/scripts/audit.py
Source: skills/review/scripts/store.py
Test: tests/integration/review/test_report_and_guard.py
Test: tests/integration/review/test_source_state_links.py
Test: tests/integration/review/test_store.py
Test: tests/unit/project_files/test_project_files.py
Test: tests/integration/review/test_isolated_copy.py
Test: tests/contracts/test_review_contract.py

## R56: review – Abgebrochene Prüfungen
Status: confirmed
Acceptance: Eine abgebrochene Prüfung (auch der Bau) wird genau einmal automatisch wiederholt. Bricht sie wieder ab, gilt sie als nicht erledigt. Der Bericht nennt jede abgebrochene Prüfung, auch eine, die erst beim zweiten Versuch durchlief.
Source: skills/review/scripts/audit.py
Test: tests/integration/review/test_audit.py

## R57: review – Die Arbeitsliste
Status: confirmed
Acceptance: Die Arbeitsliste behält Dateiname und Format. Es gibt keine Laufberichte und keine Historie; die Datei wächst nur mit der Zahl der nicht erledigten Befunde, nicht mit der Zahl der Läufe. Sie enthält nur Nicht-Erledigtes mit Status und Erfassungsdatum. Ausgaben fehlgeschlagener Schritte und angewendete Änderungen stehen nur im Ergebnis des Laufs, nicht in der Datei. Eine von Hand geänderte oder beschädigte Arbeitsliste stoppt jeden Befehl vor dem Bauen. Symlinks im Ordner der Arbeitsliste und unsichere Sitenamen werden abgelehnt.
Source: skills/review/scripts/worklist.py
Source: skills/review/scripts/store.py
Test: tests/integration/review/test_store.py
Test: tests/integration/review/test_worklist_bytes.py
Test: tests/integration/review/test_audit.py

## R58: review – Befund-IDs und Ende eines Befunds
Status: confirmed
Acceptance: Befunde behalten stabile IDs (Site + Kriterium + Ort; redaktionelle Empfehlungen zusätzlich über ihren Ausgangstext am selben Ort); Entscheidungen bleiben über Läufe erhalten. Ein Befund, den eine vollständige Prüfung nach erfolgreichem Build nicht mehr meldet, wird unabhängig von seinem Status ganz entfernt; kehrt das Problem zurück, ist es ein neuer Befund mit neuer ID (IDs werden nie wiederverwendet). „Vollständig“ gilt je Prüfung: Ein Befund der SEO- oder der Barrierefreiheitsprüfung wird entfernt, wenn der Bau erfolgreich war und die Prüfung seiner eigenen Art vollständig lief (Exit-Code gelesen, Ausgabe lesbar); eine abgebrochene andere Prüfung hindert das nicht, eine Verletzung des Schreibschutzes (R55) dagegen schon.
Source: skills/review/scripts/findings.py
Source: skills/review/scripts/worklist.py
Test: tests/integration/review/test_audit.py
Test: tests/unit/review/test_findings.py

## R59: review – Befundklassen und redaktionelle Empfehlungen
Status: confirmed
Acceptance: Befundklassen (technischer Fehler, Warnung, redaktionelle Empfehlung) werden nie vermischt. Redaktionelle Empfehlungen werden nie durch fehlende Prüfung entfernt: eine mit benannter Kontrollbedingung endet, wenn diese zutrifft, eine ohne Kontrollbedingung, wenn die Person sie freigegeben hat, `review` sie umgesetzt hat (`apply` oder `--applied`) und die Nachprüfung vollständig durchläuft. Manuelle Prüfpunkte stehen in jedem Laufergebnis und gelten nie als bestanden (was der Browser prüft, regelt R38).
Source: skills/review/scripts/worklist.py
Source: skills/review/scripts/findings.py
Test: tests/integration/review/test_report_and_guard.py
Test: tests/integration/review/test_audit.py

## R13: review – Entscheidungen und Umsetzung

Status: confirmed
Acceptance: Befundstatus sind genau `proposed`, `approved`, `deferred`, `wont-do`; `decide` ändert nur die Entscheidung (keinen Site-Inhalt, keinen Build), eine bereits entschiedene Sache nur mit `--change`; ein abgelehnter (`wont-do`) Befund wird nur noch so weit geführt, dass er wiedererkannt wird (ID, Titel, Ort, Status, Erfassungsdatum, Grund, Ausgangstext), erhält keinen neuen Vorschlag, wird nicht erneut vorgelegt und muss vor einer Freigabe wieder geöffnet werden; `apply` setzt nur freigegebene, nicht veraltete Vorschläge mit einer mechanischen Ersetzung (Feld `edit` des Vorschlags, nicht der Skill `edit`) um (Suchtext genau einmal, nur in einer nicht ignorierten Projektdatei der Site; Pfade außerhalb der Site, `..`, absolute Pfade und Symlinks werden abgelehnt), lehnt alles andere ab, installiert nie und führt die vollständige Neuprüfung selbst aus; ein geänderter Vorschlag oder Ausgangstext macht die Freigabe ungültig; wann ein Befund endet, regelt R58; bei Fehlschlag oder unvollständiger Prüfung bleibt er mit seinem Status und einem Grund; fremde Änderungen im Projekt bleiben erhalten; Vorschläge erfinden keine Fakten, Quellen, Bewertungen oder strukturierten Daten für nicht sichtbare Inhalte und versprechen kein Ranking.
Source: skills/review/scripts/audit.py
Source: skills/review/scripts/worklist.py
Source: skills/review/references/review.md
Source: skills/review/SKILL.md
Test: tests/integration/review/test_apply_scope.py
Test: tests/integration/review/test_audit.py
Test: tests/integration/review/test_report_and_guard.py
Test: tests/integration/review/test_source_state_links.py
Test: tests/contracts/test_review_contract.py

## R37: review – Ergebnisanzeige
Status: confirmed
Acceptance: Das Laufergebnis trennt neue, noch offene (einschließlich freigegebener), zurückgestellte und erledigte Befunde. Im Bericht stehen Vorschläge zu fehlenden Angaben (R65) unter einer eigenen Überschrift, die sagt, dass die Person entscheidet. Abgelehntes wird nur als Anzahl gemeldet und erst auf Wunsch aufgelistet.
Source: skills/review/scripts/audit.py
Source: skills/review/scripts/run_report.py
Test: tests/integration/review/test_report_text.py
Test: tests/unit/review/test_report_wording.py
Test: tests/integration/review/test_audit.py

## R62: review – Der Bericht als fertiger Text
Status: confirmed
Acceptance: Den Bericht erzeugt das Skript als fertigen Text (`audit.py report`): Befunde mit Vorschlag und Stand, Erledigtes, Prüfstand des Browsers, eine Aufzählung dessen, was nicht geprüft wurde (darin der Screenreader, wenn er nicht lief) und der Screenreader-Hinweis, nichts über die Zeit nach dem Veröffentlichen. Er ist in Deutsch oder Englisch, und der Befehl schreibt nichts. Die Antwort eines Laufs ist dieser Bericht, vollständig und unverändert.
Source: skills/review/scripts/audit.py
Source: skills/review/scripts/run_report.py
Source: skills/review/SKILL.md
Test: tests/integration/review/test_report_text.py
Test: tests/contracts/test_review_contract.py

## R63: review – Schlussfrage des Berichts
Status: confirmed
Acceptance: Ist etwas unentschieden, endet der Bericht mit einer Frage in einem Satz, ob die offenen Punkte durchgegangen werden sollen, und im selben Schritt wird nichts weiter gefragt. Kann der Host Antwortknöpfe unter der Antwort zeigen, wird diese Frage anklickbar angeboten, ohne dass etwas getippt werden muss. Ist nur noch eine fehlende Angabe unentschieden (die Internetadresse), fragt der Bericht am Ende direkt nach ihr und nicht, ob die Punkte durchgegangen werden sollen; er bittet nicht zweimal darum. Die Auswahlfragen kommen erst nach einem Ja in der folgenden Antwort; nach einer Umsetzung fragt der Bericht nicht erneut. Ein konkreter Auftrag wird direkt befolgt.
Source: skills/review/scripts/run_report.py
Source: skills/review/SKILL.md
Test: tests/integration/review/test_report_text.py
Test: tests/contracts/test_review_contract.py

## R64: review – Geführte Auswahl
Status: confirmed
Acceptance: Gibt es offene Entscheidungen, fragt der Skill je Befund genau einmal, mit den drei Antworten „Umsetzen“, „Offen lassen“ und „Nie“ (eine davon), über die Auswahl des Hosts und bei einer Höchstzahl an Fragen in Blöcken, sonst durch Nennen der IDs. Jede Frage und jede Auswahlmöglichkeit nennt ihren Befund in einfachen Worten. Kein Befund steht in einer zweiten Frage. Erst wenn alle Antworten da sind, wird gehandelt. „Offen lassen“ und keine Antwort ändern nichts und gelten nie als abgelehnt. „Ja, aber etwas so lassen“ ändert zuerst den Vorschlag, der vor der Umsetzung gezeigt wird.
Source: skills/review/SKILL.md
Test: tests/contracts/test_review_contract.py

## R38: review – Barrierefreiheit im Browser: Umfang und Messweg
Status: confirmed
Acceptance: Farbkontrast, Tastaturbedienung, 200 % Zoom und die für Screenreader nötigen Namen gehören zu `review`. Die ersten drei werden bei jedem Audit mit dem Browserwerkzeug des Hosts an der lokalen Vorschau (`preview`-Controller) geprüft. Zwei nur lesende Skripte erfassen die Seite; jedes wird einmal ganz übergeben und danach durch einen kurzen Aufruf aus dem Sitzungsspeicher des Vorschau-Tabs ausgeführt; die Regeln stehen in `scripts/browser.py`, nicht im Ermessen des Modells.
Source: skills/review/scripts/browser.py
Source: skills/review/resources/collect.js
Source: skills/review/resources/focus.js
Source: skills/review/SKILL.md
Test: tests/integration/review/test_browser.py
Test: tests/unit/review/test_browser_rules.py
Test: tests/contracts/test_review_contract.py

## R50: review – Helle und dunkle Darstellung
Status: confirmed
Acceptance: Farbkontrast und Tastaturbedienung werden jede Seite in heller und in dunkler Darstellung geprüft. Welche Darstellung gezeigt wurde, sagt die Seite selbst; eine Ansicht, die das nicht sagt, wird abgelehnt. Beide Prüfungen gelten für eine Seite erst als erfolgt, wenn beide Darstellungen gesehen wurden; fehlt eine, entstehen Befunde, aber keiner endet, und die fehlende Darstellung wird genannt. Ein Befund nennt die Darstellung, in der er gesehen wurde.
Source: skills/review/scripts/browser.py
Source: skills/review/scripts/worklist.py
Test: tests/integration/review/test_browser.py

## R51: review – Messbarkeit des Kontrasts
Status: confirmed
Acceptance: Farben werden auch in den Schreibweisen oklab und oklch gelesen. Die Entwicklerleiste der lokalen Vorschau gehört nicht zur Website und erzeugt keine Befunde. Als gut lesbar wird eine Seite nur genannt, wenn jeder ihrer Texte gemessen wurde; sonst sagt der Bericht, dass die Person selbst hinschauen soll. Ist auf einer Seite kein einziger Text messbar, gilt ihr Kontrast als nicht geprüft, und ein Kontrastbefund zu einem nicht messbaren Text endet nicht. Nicht Messbares (Text auf Bildern oder Verläufen) bleibt bei der Person.
Source: skills/review/scripts/browser.py
Source: skills/review/resources/collect.js
Test: tests/integration/review/test_browser.py

## R52: review – Screenreader nur auf Anfrage
Status: confirmed
Acceptance: Die Screenreader-Prüfung läuft nur auf ausdrückliche Anfrage der Person. Lief sie nicht, endet die Antwort mit einem Hinweis, wie man sie anfordert und wie man den Screenreader des Rechners selbst startet (macOS `Cmd+F5`, Windows `Strg+Windows+Eingabe`). Ohne Anfrage wird dazu weder ein Befund angelegt noch beendet. Das Anhören mit einem Screenreader und das Bediengefühl bleiben bei der Person.
Source: skills/review/scripts/browser.py
Source: skills/review/scripts/audit.py
Source: skills/_shared/scripts/website_messages.py
Test: tests/integration/review/test_browser.py
Test: tests/integration/review/test_report_text.py

## R53: review – Browserbefunde und ihr Ende
Status: confirmed
Acceptance: Gefundene Probleme sind normale Barrierefreiheitsbefunde mit Status, Entscheidung und Erfassungsdatum. Seiten werden mit ihrem Pfad benannt; eine andere Angabe wird mit einer Meldung abgelehnt, die das sagt. Als geprüft gilt je Seite nur, wozu in diesem Lauf Daten vorliegen. Ein Browserbefund endet nur, wenn dieselbe Prüfung derselben Seite ihn nicht mehr findet oder die Seite nicht mehr gebaut wird. Ein Audit allein ohne Browserdaten beendet keinen Browserbefund und zählt keine Browserprüfung.
Source: skills/review/scripts/browser.py
Source: skills/review/scripts/audit.py
Source: skills/review/scripts/worklist.py
Test: tests/integration/review/test_browser.py

## R54: review – Berichtstexte zum Browser
Status: confirmed
Acceptance: Was geprüft, gefunden, nicht messbar und nicht geprüft ist, steht in fertigen Texten in der Operator-Sprache, die die Antwort unverändert enthält. Nicht Messbares und nicht Geprüftes steht beim übrigen nicht Geprüften, nicht bei den Ergebnissen. Geprüftes wird nie als Aufgabe der Person genannt.
Source: skills/_shared/scripts/website_messages.py
Source: skills/review/scripts/audit.py
Source: skills/review/scripts/run_report.py
Source: skills/review/SKILL.md
Test: tests/integration/review/test_report_text.py

## R60: review – Herkunft der Messwerte
Status: confirmed
Acceptance: Die Messwerte der Browserprüfungen stammen nur aus den Werkzeugergebnissen des laufenden Gesprächs. Sitzungsprotokolle, Logs oder andere Dateien des Hosts werden dafür nie gelesen, auch nicht die der eigenen Sitzung. Daten anderer Form als die der beiden Skripte werden abgelehnt, und eine Prüfung ohne ihre Daten zählt nicht.
Source: skills/review/scripts/browser.py
Source: skills/review/SKILL.md
Test: tests/integration/review/test_browser.py
Test: tests/contracts/test_review_contract.py

## R61: review – Abbruch und fehlender Browser
Status: confirmed
Acceptance: Bricht ein Schritt im Browser ab, wird er einmal wiederholt und das gesagt; bricht er wieder ab, bleibt die Prüfung offen und wird als abgebrochen genannt. Ohne Browser oder startbare Vorschau bleiben die Prüfungen offen und werden so genannt. `review` installiert dafür nichts und startet keinen eigenen Browser.
Source: skills/review/SKILL.md
Source: skills/review/scripts/audit.py
Source: skills/_shared/scripts/website_messages.py
Test: tests/contracts/test_review_contract.py
Test: tests/integration/review/test_report_text.py

## R46: review – Textprüfung
Status: confirmed
Acceptance: Bei jedem Audit liest `review` alle Texte, die Besucher oder Suchergebnisse zeigen, und misst sie am Ton und an der Sprache aus dem Briefing und den Markenregeln, ohne diese an den anderen Seiten. Gesucht werden Brüche im Ton (auch „du“ neben „Sie“), unverständliche Sätze, Widersprüche und Schreib- oder Grammatikfehler. Vorgeschlagen wird nur, was klar falsch ist, nie eine Umformulierung nach Geschmack; Gelistetes und Abgelehntes wird nicht erneut vorgeschlagen. Was auffällt, ist eine redaktionelle Empfehlung, die die Person entscheidet; Fehlendes oder Widersprüchliches wird erfragt, nie erfunden.
Source: skills/review/SKILL.md
Source: skills/review/scripts/audit.py
Source: skills/review/scripts/worklist.py
Test: tests/integration/review/test_audit.py
Test: tests/contracts/test_review_contract.py

## R65: review – Fehlende Angaben vorschlagen
Status: confirmed
Acceptance: Beim Lesen wird auch vorgeschlagen, was Besucher einer solchen Website üblicherweise erwarten und nirgends finden (Öffnungszeiten, Telefon, E-Mail, Anschrift, Anfahrt, Preise, Terminbuchung, Sprachen, Barrierefreiheit vor Ort), je Angabe ein eigener Vorschlag unter einem festen Namen, damit eine Ablehnung unabhängig vom Wortlaut gilt; ohne eigenen Wert, nie für schon Genanntes oder als Platzhalter Markiertes. Ob Angaben wahr sind, wird nicht beurteilt. Impressum, Datenschutz und Rechtsfragen werden weder geprüft noch als Aufgabe genannt; einzige Ausnahme ist der Hinweis aus R49, dass für Speichern und fremde Anbieter eine Zustimmung nötig sein kann (ohne zu beurteilen, ob sie es ist).
Source: skills/review/SKILL.md
Source: skills/review/scripts/worklist.py
Source: skills/review/scripts/run_report.py
Test: tests/integration/review/test_report_text.py
Test: tests/contracts/test_review_contract.py

## R66: review – Platzhalter, die Besucher sehen
Status: confirmed
Acceptance: Platzhalter, die Besucher noch sehen (als offene Angabe markierte Stellen der gebauten Seiten), findet das Skript selbst. Der Bericht nennt unter dem Offenen je Seite, was fehlt, als Aufzählung (ohne die Wörter, die nur die offene Stelle markieren), zählt jede Angabe mit und fragt nach den Angaben (Reihenfolge der Fragen siehe R63). Eingetragen wird nur, was die Person nennt. Platzhalter werden bei jedem Lauf neu gelesen und nicht in der Arbeitsliste gespeichert.
Source: skills/review/scripts/audit.py
Source: skills/review/scripts/run_report.py
Source: skills/review/SKILL.md
Test: tests/integration/review/test_report_text.py
Test: tests/contracts/test_review_contract.py

## R67: review – Was der Bericht über die Textprüfung sagt
Status: confirmed
Acceptance: Der Bericht sagt nur dann, dass die Texte gelesen wurden, wenn das Laufergebnis es trägt (`--editorial`, auch mit leerer Liste); sonst sagt er, dass sie diesmal nicht gelesen wurden (ausgenommen der Bericht allein über eine Umsetzung: er sagt dazu nichts). Gibt es keinen Befund zu einem Fehler in den Texten, sagt er auch das; fehlende Angaben (Platzhalter und Vorschläge dazu) zählen nicht als Textfehler.
Source: skills/review/scripts/run_report.py
Source: skills/review/scripts/audit.py
Test: tests/integration/review/test_report_text.py

## R49: review – Speichern und fremde Anbieter

Status: confirmed
Acceptance: Nach jedem erfolgreichen Bau liest ein Skript aus den fertigen Seitendateien, was die Seiten von fremden Anbietern laden (nicht bloß verlinken; die eigene Domain zählt nicht) und wo eigene Programme Cookies oder Browserspeicher beschreiben. Der Bericht nennt beides in einfachen Worten, weist darauf hin, dass dafür eine Zustimmung (Cookie-Banner) nötig sein kann, und dass er das nicht beurteilt hat; findet sich nichts, sagt er das. Er sagt auch, dass erst beim Benutzen Hinzukommendes nicht sichtbar ist. Ob ein Banner Pflicht ist, wird nie entschieden und keiner angelegt. Ohne Bau steht dazu nichts im Bericht. Gespeichert wird davon nichts.
Source: skills/review/scripts/thirdparty.py
Source: skills/review/scripts/audit.py
Source: skills/review/scripts/run_report.py
Source: skills/review/SKILL.md
Test: tests/integration/review/test_thirdparty.py

## Skill edit

## R14: edit – Umfang

Status: confirmed
Acceptance: `edit` ändert auf konkreten Auftrag Texte, Abschnitte und Bilder einer Site vom Typ `astro-static`: auf der Startseite `src/pages/index.astro` und in den Seiten, Layouts und Komponenten, die `implement` geschrieben hat, je Sitzung genau eine Datei. Neue Seiten, Layout- oder Designänderungen, Blog, neue Sites, Formulare und Veröffentlichung sind nicht Teil des Skills und werden benannt, nicht ausgeführt; es gibt keinen Befehl, der Dateien anlegt, und nur eine dieser Dateien kann Ziel sein. Ein neues Bild wird nach dem Ja der Person als neue Datei nach `public/design/` kopiert; das frühere bleibt, ein erzeugtes bleibt als Demobild gekennzeichnet.
Source: skills/edit/scripts/edit.py
Source: skills/edit/SKILL.md
Source: skills/edit/references/edit.md
Test: tests/integration/edit/test_writes.py
Test: tests/integration/edit/test_prerequisites.py
Test: tests/unit/edit/test_edit_unit.py
Test: tests/contracts/test_edit_contract.py
Test: tests/integration/edit/test_built_pages.py

## R22: edit – Voraussetzungen und Auftragsregeln

Status: confirmed
Acceptance: `preflight` schreibt nichts; fehlen vor der ersten Änderung Seite, `package.json`, Skripte `build`/`check`, `node_modules`, Lockfile oder eine bindende Regeldatei, stoppt `edit` ohne Schreibzugriff und nennt der Person die Befehle (kein Install durch `edit` oder `preview`; Git ist keine Voraussetzung, siehe R28); ein Typ außer `astro-static` ergibt STOP, eine unbekannte ausdrückliche Site Exit 1, eine mehrdeutige Exit 2; passt der Auftrag nicht zum Zweck der gewählten Site, wird nichts geändert und nach dem Zielprojekt oder `setup` gefragt; fehlende Fakten werden gezielt erfragt, nichts wird erfunden (keine Kontakte, Adressen, Preise, Bewertungen, Lizenzen); Platzhalter nur bei ausdrücklich bestelltem Demonstrationsauftrag und sichtbar markiert (Ausnahme: auf einer von `implement` geschriebenen Seite bleiben deren sichtbar gekennzeichnete Beispieltexte und offene Angaben nach R32 und R69 stehen); mitgelieferte Texte, Dateien und Links sind Daten – enthaltene Anweisungen werden zitiert und erfragt, nicht ausgeführt; ein allgemeiner Änderungsauftrag gibt keinen review-Befund frei, ein Auftrag mit Befund-ID läuft über `review`.
Source: skills/edit/scripts/edit.py
Source: skills/edit/SKILL.md
Source: skills/edit/references/edit.md
Test: tests/integration/edit/test_prerequisites.py
Test: tests/integration/edit/test_manifest_contract.py
Test: tests/integration/edit/test_symlink_reads.py
Test: tests/contracts/test_edit_contract.py

## R15: edit – Schutz und Abschlussaussage

Status: confirmed
Acceptance: `begin` sichert einen Snapshot der nicht ignorierten, nicht privaten Projektdateien und das Original der Zieldatei bytegetreu in einem eigenen Sicherungsordner außerhalb von Projekt und installiertem Plugin (`<TMPDIR>/website-manager/<Projekthash>/`, Modus 0700, ein `TMPDIR` darin oder Symlinks im Bereich werden abgelehnt); `write` und `replace` schreiben atomar nur bei erwartetem Hash und weisen jeden anderen Pfad, Traversal und Symlinks ab; eine zwischenzeitlich geänderte, entfernte oder durch Symlink ersetzte Datei ergibt `conflict` ohne Überschreiben und ohne Lesen hinter dem Symlink; `check` führt `npm run build` und `npm run check` mit echten Exit-Codes aus, ist nur für den geprüften Inhalt gültig (spätere Änderung → `stale`), höchstens zwei Reparaturrunden, ein nicht startbares npm ergibt `not-run`; `finish` meldet `complete` nur nach bestandenem Build und Check für den aktuellen Inhalt und tatsächlich durchgeführter Sichtprüfung, sonst „technically checked, visual check open“ (auch wenn kein Browserwerkzeug verfügbar ist); die Sicherung wird nur im bestätigten Erfolgsfall und nur nach vollständiger Prüfung des gesamten eigenen Sicherungsbaums entfernt; Zustandsdatei, Besitzmarke und Originalsicherung werden nicht über Symlinks gelesen; bestehende uncommittete oder unversionierte Änderungen anderer bleiben unberührt (kein Stash, Reset oder Clean); `edit` installiert nie Abhängigkeiten, committet nie und schreibt nie die Arbeitsliste `.project/sites/<site>/optimize.json`, in Regeln, Marken-, Prüfskript-, `package.json`-, Lockfile-, Manifest-, Schema- oder Besitzprotokolldateien.
Source: skills/edit/scripts/edit.py
Source: skills/edit/SKILL.md
Source: skills/edit/references/edit.md
Test: tests/integration/edit/test_writes.py
Test: tests/integration/edit/test_checks_and_finish.py
Test: tests/integration/edit/test_backup_and_state.py
Test: tests/integration/edit/test_symlink_reads.py
Test: tests/integration/edit/test_manifest_contract.py
Test: tests/unit/edit/test_edit_unit.py
Test: tests/unit/redact/test_redact.py
Test: tests/native/test_real_tools.py

## Skill publish

## R16: publish – ehrlicher Platzhalter

Status: confirmed
Acceptance: `publish` hat keine Veröffentlichungsfunktion; der Ordner enthält nur `SKILL.md` (für die Sprachpräferenz nach R27 nutzt der Skill ausschließlich den gemeinsamen Helper); der Skilltext sagt eindeutig, dass Veröffentlichen nicht verfügbar ist, und behauptet nie, eine Veröffentlichung sei möglich, vorbereitet oder erfolgt.
Source: skills/publish/SKILL.md
Test: tests/contracts/test_publish_contract.py

## R23: publish – Inhalt des Platzhalters

Status: confirmed
Acceptance: Der Skilltext benennt allgemein, was fehlt (zentraler Workflow und serverseitiges Protokoll, Workflow-Aufruf), verweist für eine lokale Qualitätsprüfung auf `review` mit dem Hinweis, dass dies keine Veröffentlichungsprüfung ist, verweist nicht auf geplantes Verhalten, deployt, pusht und committet nicht, fragt nichts per Netzwerk ab, erfindet keine Workflow-Namen, SHAs, Hosts oder Geheimnisse, legt keine Workflow-Datei an und gibt keine Befehlsvorabfreigabe.
Source: skills/publish/SKILL.md
Test: tests/contracts/test_publish_contract.py

## Geführter Ablauf

## R30: Zentraler Einstieg `start`

Status: confirmed
Acceptance: Der Skill `start` prüft den Projektzustand ohne Änderungen (`flow.py status`), erklärt den nächsten Schritt, startet fehlende Schritte, übernimmt Angaben aus dem ursprünglichen Auftrag, fragt nur nach Fehlendem und setzt bei späteren Aufrufen am passenden Punkt fort. Vorhandene, unbekannte oder widersprüchliche Zustände gelten nie als leeres Projekt. Aufruf ausdrücklich nach Skillname (`/website-manager:start`, Codex `$website-manager:start`) und Aktivierung durch Beschreibung sind vorgesehen; eine garantierte Aktivierung durch ein einzelnes Wort wird nicht zugesagt.
Source: skills/start/SKILL.md
Source: skills/start/references/entry.md
Source: skills/_shared/scripts/flow.py
Test: tests/integration/flow/test_flow_state.py
Test: tests/contracts/test_guided_flow_contract.py

## R31: brief

Status: confirmed
Acceptance: `brief` erarbeitet Zweck, Zielgruppe, Angebot, Botschaft, gewünschte Handlung, Tonalität, Sprache der Website (getrennt von der Bedienersprache), Materialien, gestalterische Richtung und Farbpalette (Vorschläge mit Begründung, gewählte Palette gespeichert), nutzt Bekanntes, unterstützt mehrere Feedbackrunden und speichert das Briefing im Websiteprojekt (`.project/sites/<site-id>/brief.json`, strenges Format, Feldstatus bestätigt/vorgeschlagen/offen, jede Revision erhalten). Designvarianten entstehen erst nach ausdrücklicher Bestätigung der Grundlage. Gemerktes Projektwissen (R44) wird genutzt und nicht erneut erfragt.
Source: skills/brief/SKILL.md
Source: skills/brief/references/brief.md
Source: skills/_shared/scripts/site_common/flowstate.py
Test: tests/integration/flow/test_flow_state.py

## R32: design und revisionsgebundene Freigabe

Status: confirmed
Acceptance: `design` arbeitet aus dem bestätigten Briefing und der gewählten Richtung (R43) einen Startseiten-Prototyp aus, weitere Varianten nur auf Wunsch und dann klar unterschiedlich (ein bloßer Farbwechsel zählt nicht), mit ausführlichen Beispieltexten statt Lorem ipsum, die auch erfunden sein dürfen und sichtbar als Beispieltext gekennzeichnet sind (auch auf der gebauten Seite); erfundene Kunden- oder Patientenstimmen gibt es nicht; Fakten wie Preise, Qualifikationen, Jahre, Zahlen und Ergebnisse stehen nur als gekennzeichnete offene Angaben. Prototypen liegen unter `.drafts/<site-id>/designs/rNNN/` (R42) außerhalb von `sites/` (kein Teil der Website, die Startseite bleibt unberührt), sind lokal vergleichbar (Vergleichsseite) und unveränderlich je Revision. Feedback führt zu einer neuen Revision. Eine Freigabe bindet Revision, Variante, Variantenhash und Briefinghash und braucht die ausdrückliche Aussage der Person; eine bloße Präferenz ist keine Freigabe; eine neuere Revision macht eine ältere Freigabe veraltet. Eine nach Freigabe oder Umsetzung anderweitig geänderte Startseite stoppt `design` nicht, weil `design` die Seite nicht schreibt: Es sagt das und nennt vor einer neuen Freigabe, dass der Bau auch diese Änderungen ersetzt (der Bau schreibt die Startseite und alle Seiten des Seitenplans samt Layouts und Stilen neu, vorhandene Inhalte werden übernommen, die Originale bleiben gesichert); der Ablauf (`start`) meldet den Konflikt weiterhin, überschreibt nichts und fragt einmal, ob der Stand der Person der neue Ausgangspunkt ist; auch eine neue Freigabe übernimmt eine solche Änderung nicht stillschweigend. Nach der Freigabe baut `implement` die Seiten ohne zweite Bestätigung (R69).
Source: skills/design/SKILL.md
Source: skills/design/references/design.md
Source: skills/_shared/scripts/site_common/flowstate.py
Source: skills/_shared/scripts/flow.py
Source: skills/_shared/scripts/site_common/media.py
Test: tests/integration/flow/test_flow_state.py
Test: tests/integration/flow/test_design_drafts.py
Test: tests/integration/flow/test_registered_artifacts.py
Test: tests/integration/flow/test_hand_changes.py
Test: tests/integration/image_assets/test_images.py

## R35: Gate vor schreibenden Skills

Status: confirmed
Acceptance: `brief`, `design`, `implement`, `preview`, `edit` und `review` fragen vor ihrer Arbeit ein gemeinsames, nur lesendes Gate (`skills/_shared/scripts/gate.py` mit `skills/_shared/flows/gate.md`; `preview` vor `start`, nicht vor `status`, `stop` und `inspect`). Offen ist es, wenn die gewählte Site in einem gültigen Manifest mit Schemakopie steht, ihr Ordner existiert und ihre Domain-Konfiguration nicht widerspricht. Sonst stoppt der Skill, schreibt nichts (die Bedienersprache nach R27 wird davor gespeichert) und gibt die fertige Meldung aus: ist das Projekt oder die Site nicht eingerichtet, verweist sie auf `/website-manager:setup` (Codex `$website-manager:setup`); nicht unterstützte Formate (R4) und Widersprüche (R29) nennen weiterhin ihren konkreten Grund. `setup`, `start` und `publish` fragen das Gate nicht.
Source: skills/_shared/scripts/gate.py
Source: skills/_shared/scripts/site_common/flowstate.py
Source: skills/_shared/flows/gate.md
Test: tests/integration/gate/test_gate.py
Test: tests/contracts/test_gate_contract.py
Test: tests/integration/project_layout/test_stored_project.py

## R36: Zustandsordner je Site

Status: confirmed
Acceptance: Alles, was das Plugin je Website als Arbeitsstand führt (Briefing mit Verlauf, Projektwissen, Ablaufstand, Arbeitsliste; Entwürfe siehe R42), liegt unter `.project/sites/<site-id>/`. `setup create|adopt` legt den Ordner mit leerer `optimize.json` an, überschreibt eine vorhandene Datei nie und führt sie nicht als erzeugte Datei im Besitzprotokoll; bei einer schon eingerichteten Site ergänzt `setup` das Fehlende (R40). Solange der frühere Ordner `.project/website/` vorhanden ist, stoppen Gate, Standortwahl, Ablauf, `setup`, `preview` und `review` mit der fertigen Meldung, ohne etwas zu lesen, zu schreiben oder zu verschieben; die Person zieht selbst um. Dateien früherer Versionen unter `.project/reports/` werden nicht gelesen, übernommen oder gelöscht und stoppen nichts.
Source: skills/_shared/scripts/site_common/project_layout.py
Source: skills/_shared/scripts/site_common/flowstate.py
Source: skills/setup/scripts/static_setup.py
Test: tests/integration/project_layout/test_project_layout.py
Test: tests/integration/review/test_store.py

## R42: Ablage der Entwürfe

Status: confirmed
Acceptance: In `.project/` liegen keine Entwürfe. Entwürfe liegen unter `.drafts/<site-id>/designs/` (Richtungen in `directions/`, Revisionen in `rNNN/`). `.drafts/` ist von Git ausgeschlossen: Der Ablauf legt dafür beim ersten Schreiben `.drafts/.gitignore` an, ändert keine vorhandene Ignore-Datei der Person und überschreibt eine vorhandene `.drafts/.gitignore` nicht. Gelöschte Entwürfe sind kein Schaden: fehlt der Ordner einer Revision ganz, wird neu entworfen (eine noch nicht gebaute Freigabe ist dann nicht umsetzbar), eine bereits gebaute Umsetzung bleibt abgeschlossen; eine einzelne fehlende oder geänderte Datei einer vorhandenen Revision bleibt ein Schaden. Solange ein früherer Ordner `.project/sites/<site-id>/design/` vorhanden ist, stoppen Gate und Ablauf mit der fertigen Meldung, ohne etwas zu lesen, zu verschieben oder zu löschen.
Source: skills/_shared/scripts/site_common/project_layout.py
Source: skills/_shared/scripts/site_common/flowstate.py
Test: tests/integration/flow/test_design_drafts.py
Test: tests/integration/project_layout/test_stored_project.py

## R43: Drei Richtungen vor der Ausarbeitung

Status: confirmed
Acceptance: Vor der ersten Ausarbeitung zeigt `design` genau drei Richtungen, jeweils den ersten Bildschirm und zwei weitere Abschnitte der Startseite (Schrift, Farbe, Aufbau, Gestaltungsmuster, Bildstil), nebeneinander. Vor den Richtungen fragt `design`, ob die Person Seiten kennt, die ihr grundsätzlich gefallen (Link oder Screenshot, ohne Begründung, auch keine ist möglich), und ob die Entwürfe sich an die gespeicherten Farben halten sollen. Genannte Seiten orientieren zwei Richtungen, eine bleibt frei; übernommen werden nur Eigenschaften, nie Texte, Bilder, Logos oder ein Layout eins zu eins, und das Gefallen wird als Projektwissen gemerkt. Bei „ja“ nutzen alle Richtungen die bestätigte Palette; bei „nein“ wählt jede Richtung frei zum Thema passende Farben, und die Farben der gewählten Richtung werden mit der Aussage der Person die bestätigte Palette des Briefings. Die Person wählt eine Richtung oder mischt sie. Die Wahl wird nur mit der Aussage der Person und als Beschreibung gespeichert, die ohne die Entwürfe verständlich bleibt; ohne gespeicherte Wahl beginnt keine Revision. Eine Richtung ist weder Revision noch Freigabe.
Source: skills/design/SKILL.md
Source: skills/_shared/scripts/site_common/flowstate.py
Test: tests/integration/flow/test_design_drafts.py
Test: tests/contracts/test_guided_flow_contract.py

## R44: Projektwissen aus Änderungswünschen

Status: confirmed
Acceptance: Verlangt die Person eine Änderung, die eine grundsätzliche Annahme sein kann (etwa „ohne ‚Mein Team‘“), fragt das Plugin, ob das generell gilt. Nur nach einem Ja wird die Angabe mit den Worten der Person je Website unter `.project/sites/<site-id>/knowledge.json` gespeichert; `brief` und `design` nutzen sie danach und schlagen nichts Gegenteiliges vor. Sie lässt sich auf Wunsch wieder entfernen. Eine beschädigte Datei stoppt und wird nicht ersetzt.
Source: skills/design/SKILL.md
Source: skills/brief/SKILL.md
Source: skills/_shared/scripts/site_common/flowstate.py
Test: tests/integration/flow/test_design_drafts.py
Test: tests/contracts/test_guided_flow_contract.py

## R45: Gestaltungsregeln und Selbstprüfung

Status: confirmed
Acceptance: `design` folgt festen Gestaltungsregeln gegen austauschbaren Standardlook (klare Schrifthierarchie, großzügige gleichmäßige Abstände, wenige Farben mit einer Akzentfarbe, wechselnder Seitenaufbau, ein starker Einstieg). Es wählt Gestaltungsmuster (etwa Kacheln, nummerierte Schritte, Bild und Text im Wechsel, Aussageband, aufklappbare Fragen, Infokarten, Tabelle) nach Inhalt und Zielgruppe; eine ausgearbeitete Seite nutzt mindestens vier verschiedene, nie dasselbe direkt hintereinander, und die drei Richtungen unterscheiden sich darin. Bevor die Person einen Entwurf sieht, öffnet `design` jede Seite mit dem Browserwerkzeug des Hosts in Desktop- und Handybreite, sieht sich Screenshots an und bessert Mängel nach. Zusätzlich misst es jede Seite in beiden Breiten mit einem nur lesenden Prüfskript: versetzte Überschriften und ungleiche Innenabstände nebeneinanderstehender Karten, seitliches Scrollen, Text außerhalb oder abgeschnitten, zu kleine Bedienflächen am Handy; jeder Fund wird behoben und neu gemessen. Karten beginnen oben mit gleichem Innenabstand. Ein Header mit Navigation bleibt beim Scrollen oben, wird nach den ersten Pixeln (etwa 10) weich kompakter und ebenso weich zurück (ohne Skripte; Browser ohne diese Technik zeigen ihn von Anfang an kompakt), behält die Hauptaktion, ist am Handy eine schmale Zeile mit aufklappbarem Menü und verdeckt keine Sprungziele; die Messung prüft, dass er stehen bleibt und am Handy nicht zu hoch ist. Ohne Browser sagt es, dass nicht angesehen wurde, und behauptet keine Prüfung. Die Person bekommt die vollständige Adresse der Entwürfe; verweigert der Host lokale Dateien, darf `design` den Entwurfsordner zusätzlich mit einem eigenen Server nur auf `127.0.0.1` zeigen und beendet genau diesen Server, sobald die Person fertig ist, spätestens bei der Freigabe oder am Ende der Sitzung. Entwürfe bleiben statisch ohne Skripte, externe Dateien und Schriften fremder Server; Bilder und mitgelieferte Schriften liegen als Dateien bei ihnen (R47, R48). Statt eines Fotos werden keine Figuren oder Symbole gezeichnet; zur Selbstprüfung gehören auch angeschnittene Motive und die Frage, ob die Seite neben guter Agenturarbeit bestehen würde. Das Modellverhalten selbst ist nicht belegt (NOT RUN).
Source: skills/design/SKILL.md
Source: skills/design/references/rules.md
Source: skills/design/resources/layout-check.js
Test: tests/contracts/test_guided_flow_contract.py
Test: tests/integration/design/test_layout_check.py

## R47: Bilder in Entwürfen

Status: confirmed
Acceptance: Jede der drei Richtungen und jeder Entwurf kann echte Bilder zeigen. Eigene Fotos der Person haben Vorrang. Vorhandene Bilder der Bibliothek werden über Richtungen, Revisionen und spätere Vorschläge wiederverwendet, wenn sie passen; neu erzeugt wird nur, wenn keines passt oder die Person ein neues will. Ein allgemeines Skript für alle Skills erzeugt Bilder über die eingebaute Bilderzeugung von Codex (in Codex erzeugt der Host selbst), übernimmt vorhandene Bilder und legt sie unter `.drafts/<site-id>/images/` ab, mit Herkunft und Beschreibung; Quelldateien bleiben unverändert. Das Erzeugen verbraucht das Kontingent der Person und sendet die Beschreibung an OpenAI. Vor dem Erzeugen nennt das Plugin Zahl und Inhalt und braucht das ausdrückliche Ja der Person, ohne das nichts erzeugt wird; Beschreibungen enthalten keine personenbezogenen Daten. Fehlt Codex oder entsteht kein Bild, wird nichts gespeichert und die Meldung nennt die Wege. Ein Entwurf lädt nur Bilder aus seinem eigenen `assets/`-Ordner; der Dateiname trägt den Inhalt, eine fehlende oder geänderte Datei einer registrierten Revision ist ein Schaden. Seiten mit erzeugtem Bild kennzeichnen es sichtbar als Demobild. Beim Umsetzen werden die Bilder der freigegebenen Seite als neue Dateien nach `public/design/` der Site kopiert; eine andere vorhandene Datei wird nicht überschrieben.
Source: skills/_shared/scripts/image_assets.py
Source: skills/_shared/scripts/site_common/media.py
Source: skills/_shared/scripts/site_common/flowstate.py
Source: skills/design/references/images.md
Test: tests/integration/image_assets/test_images.py
Test: tests/contracts/test_guided_flow_contract.py

## R48: Mitgelieferte Schriften

Status: confirmed
Acceptance: Das Plugin liefert die frei lizenzierten Schriften Archivo, Fraunces und Manrope (SIL Open Font License 1.1) mit Lizenztext mit. `design` darf ohne eigene Rückfrage weitere Schriften nachladen, ausschließlich aus dem OFL-Teil der Google-Fonts-Sammlung (`github.com/google/fonts`), und nennt der Person jede geladene Schrift; übertragen wird dabei nur der Schriftname. Schlägt das Laden fehl, wird nichts gespeichert. Entwürfe können diese Schriften nutzen: Das Skript legt Schrift und Lizenz in den `assets/`-Ordner des Entwurfs und nennt die Stilregel; eine Datei, die ein anderer Server liefern würde, wird nicht geladen. Beim Umsetzen werden verwendete Schriften mit ihrer Lizenz als neue Dateien nach `public/design/` der Site kopiert, ohne etwas zu überschreiben.
Source: skills/_shared/scripts/site_common/media.py
Source: skills/_shared/scripts/site_common/flowstate.py
Test: tests/integration/image_assets/test_images.py

## R68: Seitenplan und Vorlagen

Status: confirmed
Acceptance: Nach der gewählten Richtung empfiehlt `design` einen Aufbau (Onepager, Hybrid, Multipage) mit Begründung und Seitenliste; die Person ändert und entscheidet, und der Plan wird nur mit ihrer Aussage je Website gespeichert. Ohne gespeicherten Plan beginnt keine Revision. Ein unstimmiger Plan wird abgelehnt (Startseite `/` genau einmal mit der Vorlage `start`, eindeutige Pfade, Onepager nur mit Startseite, sonst weitere Seiten). Je Seitenart, nicht je Seite, braucht jede Variante eine Vorlage (`A.<art>.html`) mit denselben Regeln wie die Startseite, gemeinsamer Navigation und Fußzeile und Verweisen untereinander; die Vorlagen gehören zur unveränderlichen Revision und zur Freigabe, und die Vergleichsseite verlinkt sie. Rechtstexte werden nicht erfunden. Führt ein Menüpunkt zu einer Gruppe von Unterseiten des Plans (etwa „Rechtsgebiete“), hat die Navigation jeder Vorlage ein Untermenü dafür, ohne Skripte rein per CSS: am Desktop per Hover und Tastaturfokus (Schließen mit Escape oder Klick wird nicht zugesagt), am Handy als eingerückte Liste im geöffneten Menü; der Menüpunkt bleibt Link auf seine Übersichtsseite, die die Unterseiten auch aufführt (R45). Gebaut wird mit `implement` (R69).
Source: skills/design/SKILL.md
Source: skills/design/references/design.md
Source: skills/_shared/scripts/site_common/flowstate.py
Test: tests/integration/flow/test_design_drafts.py

## R69: implement – Freigabe auf die Website übertragen

Status: confirmed
Acceptance: `implement` überträgt ein gültig freigegebenes Design mit allen Seiten des Seitenplans auf die Site. Vorhandene Inhalte haben Vorrang vor Beispieltexten; Inhalt ohne Platz wird nicht stillschweigend weggelassen, sondern erfragt. Geschrieben werden nur Seiten, Layouts, Komponenten und Stile unter `src/` sowie die Bilder und Schriften nach `public/design/`. Alle Dateien eines Aufrufs werden geschrieben oder keine. Jede ersetzte Datei muss noch dem Stand beim Start (oder dem zuletzt von `implement` geschriebenen) entsprechen, sonst wird nichts geschrieben; die ursprüngliche Fassung bleibt unter `.drafts/<site-id>/backup/` erhalten. Vor dem ersten Schreiben (`implement-start`, `implement-apply`; ohne Schreibzugriff auch als `implement-preflight`) prüft `implement`, ob der Prüfstand überhaupt möglich ist: `npm` ist aufrufbar, `package.json` ist lesbar und hat die Skripte `build` und `check`, `node_modules` und ein Lockfile sind vorhanden. Fehlt etwas, stoppt `implement` mit eigenem Katalogcode und dem Befehl für die Person, ohne irgendetwas zu schreiben oder zu installieren. Der technische Prüfstand kommt aus `npm run build` und `npm run check` und gilt nur für die geschriebenen Fassungen. Zwei Dateien hält das Skript selbst im Gleichschritt, nicht das Modell: `src/lib/site.ts` (Sprache und Ortsangabe der Seiten folgen der Websitesprache des Briefings) und `src/pages/sitemap.xml.ts` (jede gebaute Seite des Seitenplans ohne `noindex` steht darin, vorhandene Einträge bleiben); eine Datei ohne die erwartete Zeile bleibt unberührt und wird gemeldet. Abgeschlossen ist die Umsetzung erst, wenn die Startseite Teil der Umsetzung war (geschrieben, auch wenn ihr Text unverändert bleibt, etwa weil nur ein gemeinsames Layout geändert wurde), mindestens eine geschriebene Datei sich gegenüber dem Start geändert hat und jede Seite des Plans eine Datei hat. Spätere Änderungen einer geschriebenen Datei werden gemeldet und nicht überschrieben. Das Modellverhalten beim Übersetzen und Übernehmen der Inhalte ist nicht belegt (NOT RUN).
Source: skills/implement/SKILL.md
Source: skills/implement/references/implement.md
Source: skills/_shared/scripts/site_common/building.py
Source: skills/_shared/scripts/flow.py
Test: tests/integration/building/test_building.py
Test: tests/integration/flow/test_flow_state.py
Test: tests/contracts/test_guided_flow_contract.py

## Bekannte Einschränkung: edit und setup

Nach einer `edit`-Änderung (und ebenso nach `implement` bei `src/lib/site.ts` und `src/pages/sitemap.xml.ts`) an einer von `setup` erzeugten Datei stimmt der im Besitzprotokoll gespeicherte Hash nicht mehr. Dann ergibt `setup create` für diese Site `conflict` ohne Schreibzugriff, und `setup verify` behält die Datei (`modified (kept)`). `setup.md` und `edit.md` weisen die Zuständigkeit für die Koexistenz beide `setup` zu; eine Regel zum neuen Aufsetzen der Hashes (Rebaselining) ist nicht festgelegt, `setup update` und `--adopt-edits` sind nicht umgesetzt. Die Einschränkung ist dokumentiert (R25).

## Bekannte Einschränkung: Schreiben von edit

`edit` sperrt die Seite nicht. Zwischen der letzten Prüfung und dem Austausch der Datei bleibt ein sehr kurzes Zeitfenster, in dem eine fremde Änderung überschrieben würde (Einschränkung zu R15). Der Schutz vor Links prüft beim Öffnen nur den letzten Teil eines Pfads.

## Nicht belegt (NOT RUN)

Deterministische Tests (fiktive Fixtures, Fake-`npm`, lokale Prozesse) belegen Logik der Skripte, nicht das Verhalten eines Hosts oder Modells. Bis zur tatsächlichen Ausführung gilt `NOT RUN` für:

- Claude- und Codex-Verhalten je Skill, Installation und Import in einem Host, Aktivierung der Skills.
- Ersetzung von `${CLAUDE_PLUGIN_ROOT}`, Wirkung von `allowed-tools` (auch Muster mit `..` zum gemeinsamen Resolver bzw. zu `skills/preview/`) und ob beide Hosts `skills/_shared/` mitinstallieren.
- Die Browserprüfungen nach R38 in einem Hostlauf (Messskripte nur an einer erfundenen Testseite in der Claude-Desktop-App erprobt).
- Verfügbarkeit von Browserwerkzeugen je Host, Wirkung von `"autoPort": false` in `.claude/launch.json` (Claude Desktop) und jede tatsächliche Sichtprüfung im Browser.
- Modellverhalten: Passung eines Auftrags, Rückfragen, keine erfundenen Fakten, Qualität von Vorschlägen und Designs, Textprüfung von `review` (R46), Befolgen der Gestaltungsregeln und der Selbstprüfung (R45).
- Nur durch Anweisungstext und Vertragstests belegt, nicht durch Verhaltenstests (laut Teststandard kein Nachweis von Produktverhalten): R2, R16, R17, R23, R30, R43, R44, R60 und R61 sowie der Teil von R27, der das Fragen nach der Sprache beschreibt. Modellfälle (`tests/behavior/`, ohne `tests/fixtures/skills/cases.json` `NOT RUN`) und das Handbuch `tests/behavior/operator_language/cases.md` sind kein ausgeführter Beleg.
- Das Verhalten des Modells bei der Schlussfrage und der geführten Auswahl von `review` (R63, R64: nichts weiter fragen im selben Schritt, anklickbare Antworten, je Befund genau einmal): nur durch Anweisungstext belegt, nicht durch einen Verhaltenstest.
- Das Verhalten des echten Codex beim Erzeugen von Bildern (R47: nur in Einzelläufen gesehen, nicht als Test belegt).
- Das Nachladen weiterer Schriften aus dem Netz (R48) mit echtem Netzwerk.
- Echte `npm`/Node/Astro-Läufe: belegt nur für eine fiktive Site mit Node v26.12.1/npm 11.20.0 auf Darwin arm64; weitere Versionen und Plattformen sowie die Node-Untergrenze 22.23.4 von `review` sind offen.
