"""Wording of every failure and question of Website Manager, in each supported language (docs/standards/messages.md).

The scripts raise a Failure of messages_base with a code of this catalogue and its facts; the layout of a message lives only
in messages_base.py. A cause
is a clause after "because", a fix a sentence without its final dot that starts with "Please"/"Bitte".
Facts are paths, addresses and names taken from the person's project; no fact is called code, language, plugin, skill,
catalogue, changed or stopped. What was already changed is handed in as the fact `changed` (see `changed`).
A deliberate stop (a conflict that protects content, the repair limit, the read-only guard, a busy port) carries the fact
`stopped=True`, so that the message says "was stopped".
"""

import argparse
import json

import messages_base
from messages_base import BASE_CATALOGUE, LAYOUT, Failure, pick_language, render_failure


def _entry(cause_en, cause_de, fix_en, fix_de):
    return {"cause": {"en": cause_en, "de": cause_de}, "fix": {"en": fix_en, "de": fix_de}}


_SETUP_FIRST = (
    "Please call /{plugin}:setup (in Codex: ${plugin}:setup) first",
    "Bitte rufe zuerst /{plugin}:setup (in Codex: ${plugin}:setup) auf",
)
_REPAIR_FILE = ("Please repair that file by hand", "Bitte repariere diese Datei von Hand")
_REPAIR_LIST = (
    "Please correct that entry in the file yourself; nothing is converted automatically",
    "Bitte korrigiere diesen Eintrag selbst in der Datei; nichts wird automatisch umgewandelt",
)


def _call(operation):
    """A setup call named inside a request, in both call forms."""
    return "/{plugin}:setup " + operation + " (in Codex: ${plugin}:setup " + operation + ")"


_REPAIR_ADDRESS = (
    "Please make both places name the same address yourself; nothing is repaired automatically",
    "Bitte sorge selbst dafür, dass beide Stellen dieselbe Adresse nennen; nichts wird automatisch repariert",
)

CATALOGUE = {
    **BASE_CATALOGUE,
    # ---- shared: project files, site list, site selection
    "PLUGIN_INCOMPLETE": _entry(
        "the plugin installation is incomplete: {path} is missing",
        "die Plugin-Installation unvollständig ist: {path} fehlt",
        "Please reinstall this plugin",
        "Bitte installiere dieses Plugin neu",
    ),
    "FILE_NOT_JSON": _entry(
        "the file {path} is damaged and cannot be read",
        "die Datei {path} beschädigt ist und nicht gelesen werden kann",
        *_REPAIR_FILE,
    ),
    "FILE_WRONG_CONTENT": _entry(
        "the file {path} does not have the expected content",
        "die Datei {path} nicht den erwarteten Inhalt hat",
        *_REPAIR_FILE,
    ),
    "SCHEMA_COPY_MISSING": _entry(
        "the file {path} is missing", "die Datei {path} fehlt", *_SETUP_FIRST
    ),
    "SITE_LIST_MISSING": _entry(
        "no website project is set up here ({path} does not exist)",
        "hier kein Website-Projekt eingerichtet ist ({path} existiert nicht)",
        *_SETUP_FIRST,
    ),
    "SITE_LIST_EMPTY": _entry(
        "the website list {path} names no website yet",
        "die Website-Liste {path} noch keine Website nennt",
        *_SETUP_FIRST,
    ),
    "SITE_LIST_KIND": _entry(
        "the website list {path} uses the website type {value}, which is not supported (only astro-static is)",
        "die Website-Liste {path} den Website-Typ {value} verwendet, der nicht unterstützt wird (nur astro-static)",
        *_REPAIR_LIST,
    ),
    "SITE_LIST_UNKNOWN_SETTING": _entry(
        "the website list {path} contains an entry that is not supported",
        "die Website-Liste {path} einen Eintrag enthält, der nicht unterstützt wird",
        "Please remove {name} from that file yourself; nothing is converted automatically",
        "Bitte entferne {name} selbst aus dieser Datei; nichts wird automatisch umgewandelt",
    ),
    "SITE_LIST_VERSION": _entry(
        "the website list {path} has a format this version does not read",
        "die Website-Liste {path} ein Format hat, das diese Version nicht liest",
        *_REPAIR_LIST,
    ),
    "SITE_LIST_MISSING_SETTING": _entry(
        "the website list {path} is incomplete",
        "die Website-Liste {path} unvollständig ist",
        "Please add {name} to that file yourself; nothing is converted automatically",
        "Bitte ergänze {name} selbst in dieser Datei; nichts wird automatisch umgewandelt",
    ),
    "SITE_LIST_TAKEN": _entry(
        "the website list {path} uses {value} for more than one website",
        "die Website-Liste {path} den Wert {value} für mehr als eine Website verwendet",
        *_REPAIR_LIST,
    ),
    "SITE_LIST_BAD_VALUE": _entry(
        "the website list {path} contains a value that is not allowed",
        "die Website-Liste {path} einen unzulässigen Wert enthält",
        "Please correct the value of {name} in that file yourself; nothing is converted automatically",
        "Bitte korrigiere den Wert von {name} selbst in dieser Datei; nichts wird automatisch umgewandelt",
    ),
    "SITE_ADDRESS_DIFFERS": _entry(
        "{path} contradicts the website list for the website {site}: it has the address {have} instead of {want}",
        "{path} der Website-Liste für die Website {site} widerspricht: dort steht die Adresse {have} statt {want}",
        *_REPAIR_ADDRESS,
    ),
    "SITE_ADDRESS_MISSING": _entry(
        "{path} contradicts the website list for the website {site}: it has no address, but {want} is required",
        "{path} der Website-Liste für die Website {site} widerspricht: dort steht keine Adresse, verlangt ist {want}",
        *_REPAIR_ADDRESS,
    ),
    "SITE_ADDRESS_UNEXPECTED": _entry(
        "{path} contradicts the website list for the website {site}: it has the address {have}, but no domain is recorded in the list",
        "{path} der Website-Liste für die Website {site} widerspricht: dort steht die Adresse {have}, in der Liste aber keine Domain",
        *_REPAIR_ADDRESS,
    ),
    "SITE_UNKNOWN": _entry(
        "no website matches {query}; this project has {sites}",
        "keine Website zu {query} passt; dieses Projekt hat {sites}",
        "Please name one of these websites",
        "Bitte nenne eine dieser Websites",
    ),
    "SITE_FOLDER_MISSING": _entry(
        "the website folder {path} does not exist",
        "der Website-Ordner {path} nicht existiert",
        "Please restore that folder or correct the website list by hand",
        "Bitte stelle diesen Ordner wieder her oder korrigiere die Website-Liste von Hand",
    ),
    "FILE_NOT_REGULAR": _entry(
        "{path} is not an ordinary file",
        "{path} keine normale Datei ist",
        "Please replace it by an ordinary file yourself",
        "Bitte ersetze es selbst durch eine normale Datei",
    ),
    "FILE_UNREADABLE": _entry(
        "the file {path} cannot be read safely",
        "die Datei {path} nicht sicher gelesen werden kann",
        "Please check that it is an ordinary file you may read, without links",
        "Bitte prüfe, dass es eine normale Datei ohne Links ist, die du lesen darfst",
    ),
    "IGNORE_UNSUPPORTED": _entry(
        "a .gitignore file of the project uses the pattern {pattern}, which is not supported",
        "eine .gitignore-Datei des Projekts das Muster {pattern} verwendet, das nicht unterstützt wird",
        "Please write that pattern in a simpler form",
        "Bitte schreibe dieses Muster einfacher",
    ),
    "IGNORE_LINK": _entry(
        "{path} is a symbolic link",
        "{path} ein symbolischer Link ist",
        "Please replace it by an ordinary file yourself",
        "Bitte ersetze ihn selbst durch eine normale Datei",
    ),
    "IGNORE_NOT_UTF8": _entry(
        "{path} is not a text file in UTF-8",
        "{path} keine Textdatei in UTF-8 ist",
        "Please save that file as UTF-8 text",
        "Bitte speichere diese Datei als UTF-8-Text",
    ),
    "PATH_NOT_IN_PROJECT": _entry(
        "{path} does not lie inside the project",
        "{path} nicht im Projekt liegt",
        "Please name a path inside the project folder",
        "Bitte nenne einen Pfad innerhalb des Projektordners",
    ),
    "SOURCE_TYPE_UNSUPPORTED": _entry(
        "the project contains {path}, which is neither a file, a folder nor a link",
        "das Projekt {path} enthält, das weder Datei noch Ordner noch Link ist",
        "Please move that entry out of the project",
        "Bitte verschiebe diesen Eintrag aus dem Projekt",
    ),
    "PROJECT_UNREADABLE": _entry(
        "the files of the project {path} cannot be read",
        "die Dateien des Projekts {path} nicht gelesen werden können",
        "Please check that you may read the whole project folder",
        "Bitte prüfe, dass du den ganzen Projektordner lesen darfst",
    ),
    # ---- gate before the writing skills
    "GATE_SITE_LIST_LOST": _entry(
        "{path} is missing although this project already holds website files",
        "{path} fehlt, obwohl dieses Projekt schon Website-Dateien enthält",
        "Please either restore that file or register an existing website folder with "
        + _call("adopt"),
        "Bitte stelle entweder diese Datei wieder her oder registriere einen vorhandenen Website-Ordner mit "
        + _call("adopt"),
    ),
    "GATE_SITE_UNKNOWN": _entry(
        "no website matches {query}; this project has {sites}",
        "keine Website zu {query} passt; dieses Projekt hat {sites}",
        "Please either name one of these websites or set up the new one with /{plugin}:setup (in Codex: ${plugin}:setup)",
        "Bitte nenne entweder eine dieser Websites oder richte die neue mit /{plugin}:setup (in Codex: ${plugin}:setup) ein",
    ),
    # ---- setup
    "SITE_ID_INVALID": _entry(
        "{value} is not a valid site ID (lowercase letters, digits, '-' and '.', starting and ending with a letter or digit)",
        "{value} keine gültige Site-ID ist (Kleinbuchstaben, Ziffern, '-' und '.', Anfang und Ende Buchstabe oder Ziffer)",
        "Please choose another site ID",
        "Bitte wähle eine andere Site-ID",
    ),
    "DOMAIN_INVALID": _entry(
        "{value} is not a valid domain",
        "{value} keine gültige Domain ist",
        "Please name the domain in lowercase with a dot, for example example.com",
        "Bitte nenne die Domain in Kleinbuchstaben mit Punkt, zum Beispiel example.com",
    ),
    "TYPE_UNSUPPORTED": _entry(
        "the type '{value}' is not supported: only {types} exists",
        "der Typ '{value}' nicht unterstützt wird: es gibt nur {types}",
        "Please use the type {types}",
        "Bitte verwende den Typ {types}",
    ),
    "PORT_RANGE": _entry(
        "the port {value} is not between 1024 and 65535",
        "der Port {value} nicht zwischen 1024 und 65535 liegt",
        "Please choose a port in that range",
        "Bitte wähle einen Port in diesem Bereich",
    ),
    "PORT_EXHAUSTED": _entry(
        "no automatic port is left above {value}",
        "oberhalb von {value} kein automatischer Port mehr frei ist",
        "Please choose a port yourself with --port",
        "Bitte wähle selbst einen Port mit --port",
    ),
    "VALUE_HAS_PLACEHOLDER": _entry(
        "a value such as the title contains the placeholder name {value} in double curly braces",
        "ein Wert wie der Titel den Platzhalternamen {value} in doppelten geschweiften Klammern enthält",
        "Please choose a value without double curly braces",
        "Bitte wähle einen Wert ohne doppelte geschweifte Klammern",
    ),
    "TITLE_EMPTY": _entry(
        "the title is empty",
        "der Titel leer ist",
        "Please name a title or leave it out",
        "Bitte nenne einen Titel oder lass ihn weg",
    ),
    "ALIAS_INVALID": _entry(
        "the alias '{value}' is empty or has surrounding spaces",
        "der Alias '{value}' leer ist oder Leerzeichen am Rand hat",
        "Please name the alias without surrounding spaces",
        "Bitte nenne den Alias ohne Leerzeichen am Rand",
    ),
    "ALIAS_DUPLICATE": _entry(
        "an alias is named more than once",
        "ein Alias mehrfach genannt ist",
        "Please name every alias only once",
        "Bitte nenne jeden Alias nur einmal",
    ),
    "ENVIRONMENT_INVALID": _entry(
        "the environment '{value}' contains characters other than letters, digits, '.', '_' and '-'",
        "die Umgebung '{value}' andere Zeichen als Buchstaben, Ziffern, '.', '_' und '-' enthält",
        "Please choose another name for the environment",
        "Bitte wähle einen anderen Namen für die Umgebung",
    ),
    "SITES_DIR_INVALID": _entry(
        "the sites folder '{value}' is not a plain folder path inside the project",
        "der Sites-Ordner '{value}' kein einfacher Ordnerpfad innerhalb des Projekts ist",
        "Please name a folder relative to the project, with letters, digits, '.', '_' and '-' only",
        "Bitte nenne einen Ordner relativ zum Projekt, nur mit Buchstaben, Ziffern, '.', '_' und '-'",
    ),
    "PATH_IS_LINK": _entry(
        "{path} is a symbolic link, and setup does not write through links",
        "{path} ein symbolischer Link ist und setup nicht durch Links schreibt",
        "Please replace that link by a real folder or file yourself",
        "Bitte ersetze diesen Link selbst durch einen echten Ordner oder eine echte Datei",
    ),
    "ROOT_NOT_FOLDER": _entry(
        "the project folder {path} does not exist",
        "der Projektordner {path} nicht existiert",
        "Please name an existing project folder",
        "Bitte nenne einen vorhandenen Projektordner",
    ),
    "RECORD_UNREADABLE": _entry(
        "the file {path}, which records what setup wrote, is damaged; it is not overwritten",
        "die Datei {path}, die festhält, was setup geschrieben hat, beschädigt ist; sie wird nicht überschrieben",
        "Please restore that file from your own copy",
        "Bitte stelle diese Datei aus deiner eigenen Kopie wieder her",
    ),
    "SCHEMA_COPY_MODIFIED": _entry(
        "{path} was changed after setup wrote it",
        "{path} nach dem Schreiben durch setup geändert wurde",
        "Please restore the version setup wrote or the one that belongs to the plugin",
        "Bitte stelle die Fassung wieder her, die setup geschrieben hat oder die zum Plugin gehört",
    ),
    "SCHEMA_COPY_OUTDATED": _entry(
        "{path} is from an earlier version of the plugin, and a file of your project is never written over",
        "{path} aus einer früheren Fassung des Plugins stammt und eine Datei deines Projekts nie überschrieben wird",
        "Please move that file away yourself; the current one is then created",
        "Bitte verschiebe diese Datei selbst; danach wird die aktuelle angelegt",
    ),
    "SCHEMA_COPY_FOREIGN": _entry(
        "{path} differs from the one of the plugin and setup did not write it; it is never replaced automatically",
        "{path} von der Fassung des Plugins abweicht und nicht von setup stammt; sie wird nie automatisch ersetzt",
        "Please move that file away yourself if you no longer need it",
        "Bitte verschiebe diese Datei selbst, wenn du sie nicht mehr brauchst",
    ),
    "ADOPT_FOLDER_MISSING": _entry(
        "the folder {path} does not exist, but taking a website over needs an existing folder",
        "der Ordner {path} nicht existiert, zum Übernehmen einer Website aber ein vorhandener Ordner nötig ist",
        "Please either name an existing website folder or create a new website",
        "Bitte nenne entweder einen vorhandenen Website-Ordner oder lege eine neue Website an",
    ),
    "PACKAGE_MISSING": _entry(
        "{path} is missing",
        "{path} fehlt",
        "Please add that file to the website folder",
        "Bitte lege diese Datei im Website-Ordner an",
    ),
    "PACKAGE_NO_BUILD": _entry(
        "{path} declares no build command",
        "{path} keinen Build-Befehl nennt",
        "Please add a build command to that file",
        "Bitte trage in dieser Datei einen Build-Befehl ein",
    ),
    "OUTPUT_NOT_IGNORED": _entry(
        "the build output {path} is not excluded by a .gitignore file",
        "die Build-Ausgabe {path} durch keine .gitignore-Datei ausgeschlossen ist",
        "Please add that folder to the .gitignore file of the website",
        "Bitte trage diesen Ordner in die .gitignore-Datei der Website ein",
    ),
    "FOLDER_OCCUPIED": _entry(
        "{path} already exists, is not registered, and a new website is never written into an existing folder",
        "{path} schon existiert, nicht eingetragen ist und eine neue Website nie in einen vorhandenen Ordner geschrieben wird",
        "Please either take that folder over with " + _call("adopt") + " or choose another site ID",
        "Bitte übernimm den Ordner entweder mit "
        + _call("adopt")
        + " oder wähle eine andere Site-ID",
    ),
    "REGISTERED_FOLDER_MISSING": _entry(
        "{path} is registered but the folder is missing",
        "{path} eingetragen ist, der Ordner aber fehlt",
        "Please restore the folder or correct the website list by hand; setup does not repair it",
        "Bitte stelle den Ordner wieder her oder korrigiere die Website-Liste von Hand; setup repariert das nicht",
    ),
    "REGISTERED_DIFFERENTLY": _entry(
        "{site} is already registered and differs from this call",
        "{site} schon eingetragen ist und von diesem Aufruf abweicht",
        "Please either repeat the call with the stored values for {options} or check the website with "
        + _call("verify")
        + "; changing stored values is not available",
        "Bitte wiederhole den Aufruf entweder mit den gespeicherten Werten für {options} oder prüfe die Website mit "
        + _call("verify")
        + "; gespeicherte Werte lassen sich nicht ändern",
    ),
    "REGISTERED_SCHEMA_DIFFERS": _entry(
        "{site} is already registered and this call would replace the file {path}",
        "{site} schon eingetragen ist und dieser Aufruf die Datei {path} ersetzen würde",
        "Please check the website with " + _call("verify"),
        "Bitte prüfe die Website mit " + _call("verify"),
    ),
    "REGISTERED_FILES_CHANGED": _entry(
        "{site} is already registered and generated files were changed or removed: {what}",
        "{site} schon eingetragen ist und erzeugte Dateien geändert oder entfernt wurden: {what}",
        "Please check the website with " + _call("verify") + "; setup never regenerates a file",
        "Bitte prüfe die Website mit " + _call("verify") + "; setup erzeugt keine Datei neu",
    ),
    "REGISTERED_WAS_CREATED": _entry(
        "{site} was registered as a new website, which this call does not repeat",
        "{site} als neue Website eingetragen ist, was dieser Aufruf nicht wiederholt",
        "Please either repeat the original call with "
        + _call("create")
        + " or check the website with "
        + _call("verify"),
        "Bitte wiederhole entweder den ursprünglichen Aufruf mit "
        + _call("create")
        + " oder prüfe die Website mit "
        + _call("verify"),
    ),
    "REGISTERED_WAS_ADOPTED": _entry(
        "{site} was registered as an existing website, which this call does not repeat",
        "{site} als vorhandene Website eingetragen ist, was dieser Aufruf nicht wiederholt",
        "Please either repeat the original call with "
        + _call("adopt")
        + " or check the website with "
        + _call("verify"),
        "Bitte wiederhole entweder den ursprünglichen Aufruf mit "
        + _call("adopt")
        + " oder prüfe die Website mit "
        + _call("verify"),
    ),
    "REGISTERED_NO_RECORD": _entry(
        "{site} is registered, but setup has no record of creating it",
        "{site} eingetragen ist, setup aber keinen Nachweis hat, sie angelegt zu haben",
        "Please take the existing folder over with "
        + _call("adopt")
        + " or choose another site ID",
        "Bitte übernimm den vorhandenen Ordner mit "
        + _call("adopt")
        + " oder wähle eine andere Site-ID",
    ),
    "NAME_TAKEN": _entry(
        "'{value}' is already a name or alias of the website {site}",
        "'{value}' schon Name oder Alias der Website {site} ist",
        "Please choose another name",
        "Bitte wähle einen anderen Namen",
    ),
    "PORT_TAKEN": _entry(
        "the port {value} is already used by the website {site}",
        "der Port {value} schon von der Website {site} verwendet wird",
        "Please choose another port or leave it out",
        "Bitte wähle einen anderen Port oder lass ihn weg",
    ),
    "NOT_REGISTERED": _entry(
        "the website {site} is not registered in {path}",
        "die Website {site} nicht in {path} eingetragen ist",
        "Please name a registered website or register it first",
        "Bitte nenne eine eingetragene Website oder trage sie zuerst ein",
    ),
    "DOMAIN_ALREADY_SET": _entry(
        "{site} already has the domain {value}, and changing a decided domain is not available",
        "{site} schon die Domain {value} hat und eine festgelegte Domain nicht geändert werden kann",
        "Please keep that domain",
        "Bitte behalte diese Domain",
    ),
    "DOMAIN_TAKEN": _entry(
        "the domain {value} already belongs to the website {site}",
        "die Domain {value} schon zur Website {site} gehört",
        "Please name another domain",
        "Bitte nenne eine andere Domain",
    ),
    "ADDRESS_UNCHECKABLE": _entry(
        "the address settings of the website {site} cannot be read reliably, so they cannot be changed safely",
        "die Adress-Einstellungen der Website {site} nicht zuverlässig gelesen und darum nicht sicher geändert werden können",
        "Please set the address in the website files yourself",
        "Bitte trage die Adresse selbst in den Website-Dateien ein",
    ),
    "ADDRESS_NOT_MANAGED": _entry(
        "setup did not create the website {site}, so it does not manage its address",
        "setup die Website {site} nicht angelegt hat und ihre Adresse deshalb nicht verwaltet",
        "Please set the address in {path}/astro.config.mjs and {path}/src/lib/site.ts yourself and add the domain to the website list",
        "Bitte trage die Adresse selbst in {path}/astro.config.mjs und {path}/src/lib/site.ts ein und ergänze die Domain in der Website-Liste",
    ),
    "ADDRESS_FILE_CHANGED": _entry(
        "the line for the web address cannot be found clearly in {path}, so nothing was guessed",
        "die Zeile f\u00fcr die Internetadresse in {path} nicht eindeutig zu finden ist und nichts geraten wird",
        "Please ask me to look at that file and to enter the address",
        "Bitte lass mich die Datei ansehen und die Adresse eintragen",
    ),
    "PLANNED_INCONSISTENT": _entry(
        "the files setup would write for {site} do not agree with each other",
        "die Dateien, die setup für {site} schreiben würde, nicht zueinander passen",
        "Please reinstall this plugin",
        "Bitte installiere dieses Plugin neu",
    ),
    "NOT_AVAILABLE": _entry(
        "{value} is not available (not implemented)",
        "{value} nicht verfügbar ist (nicht umgesetzt)",
        "Please use create, adopt, plan, set-domain or verify",
        "Bitte verwende create, adopt, plan, set-domain oder verify",
    ),
    "PLAN_NEEDS_OPERATION": _entry(
        "it is not said whether the preview of setup is for a new or an existing website",
        "nicht gesagt ist, ob die Vorschau von setup eine neue oder eine vorhandene Website betrifft",
        "Please name create or adopt after plan",
        "Bitte nenne create oder adopt nach plan",
    ),
    "WRITE_FAILED": _entry(
        "writing the files of the website {site} failed",
        "das Schreiben der Dateien der Website {site} fehlgeschlagen ist",
        "Please check that the project folder is writable and has free space",
        "Bitte prüfe, ob der Projektordner beschreibbar ist und genug Platz hat",
    ),
    "INSTALL_FAILED": _entry(
        "installing the packages of the website {site} failed",
        "das Installieren der Pakete der Website {site} fehlgeschlagen ist",
        "Please ask for the output of the failed step, repair the cause in {path} and then run "
        + _call("verify"),
        "Bitte lass dir die Ausgabe des fehlgeschlagenen Schritts zeigen, behebe die Ursache in {path} und prüfe dann mit "
        + _call("verify"),
    ),
    "BUILD_FAILED": _entry(
        "the build of the website {site} failed",
        "der Build der Website {site} fehlgeschlagen ist",
        "Please ask for the output of the failed step, repair the cause in {path} and then run "
        + _call("verify"),
        "Bitte lass dir die Ausgabe des fehlgeschlagenen Schritts zeigen, behebe die Ursache in {path} und prüfe dann mit "
        + _call("verify"),
    ),
    "CHECK_FAILED": _entry(
        "the checks of the website {site} failed",
        "die Prüfungen der Website {site} fehlgeschlagen sind",
        "Please ask for the output of the failed step, repair the cause in {path} and then run "
        + _call("verify"),
        "Bitte lass dir die Ausgabe des fehlgeschlagenen Schritts zeigen, behebe die Ursache in {path} und prüfe dann mit "
        + _call("verify"),
    ),
    "TOOL_NOT_STARTED": _entry(
        "the command '{command}' could not be started",
        "der Befehl '{command}' nicht gestartet werden konnte",
        "Please install Node.js and npm",
        "Bitte installiere Node.js und npm",
    ),
    "FILE_OPERATION_FAILED": _entry(
        "a file or process operation failed",
        "eine Datei- oder Prozessoperation fehlgeschlagen ist",
        "Please check that the project folder is readable and writable",
        "Bitte prüfe, ob der Projektordner lesbar und beschreibbar ist",
    ),
    # ---- preview
    "TIMEOUT_INVALID": _entry(
        "the waiting time {value} is not a number of seconds above 0 and at most {most}",
        "die Wartezeit {value} keine Sekundenzahl über 0 und höchstens {most} ist",
        "Please name a number of seconds in that range",
        "Bitte nenne eine Sekundenzahl in diesem Bereich",
    ),
    "LAUNCH_UNINSPECTABLE": _entry(
        "{path} cannot be inspected",
        "{path} nicht untersucht werden kann",
        "Please check that you may read that entry",
        "Bitte prüfe, dass du diesen Eintrag lesen darfst",
    ),
    "LAUNCH_LINK": _entry(
        "{path} is a symbolic link, and the preview settings are never read or written through links",
        "{path} ein symbolischer Link ist und die Vorschau-Einstellungen nie durch Links gelesen oder geschrieben werden",
        "Please replace it by a real file or folder yourself",
        "Bitte ersetze ihn selbst durch eine echte Datei oder einen echten Ordner",
    ),
    "LAUNCH_WRONG_KIND": _entry(
        "{path} is not a folder or file of the expected kind",
        "{path} kein Ordner und keine Datei der erwarteten Art ist",
        "Please move or repair that entry yourself",
        "Bitte verschiebe oder repariere diesen Eintrag selbst",
    ),
    "LAUNCH_DAMAGED": _entry(
        "the preview settings file {path} is damaged; it was left untouched",
        "die Vorschau-Einstellungsdatei {path} beschädigt ist; sie wurde nicht angefasst",
        "Please either repair or remove that file",
        "Bitte repariere oder entferne diese Datei",
    ),
    "LAUNCH_UNUSABLE": _entry(
        "{path} cannot be read or written safely; it was left untouched",
        "{path} nicht sicher gelesen oder geschrieben werden kann; die Datei wurde nicht angefasst",
        "Please check the access rights of that file",
        "Bitte prüfe die Zugriffsrechte dieser Datei",
    ),
    "PREVIEW_NEEDS_INSTALL": {
        "cause": {
            "en": "the packages of the website are not installed in {path}",
            "de": "die Pakete der Website in {path} nicht installiert sind",
        },
        "fix": {
            "en": "Please run this in the folder {path}, in a terminal",
            "de": "Bitte führe dies im Ordner {path} in einem Terminal aus",
        },
        "commands": ["npm install"],
    },
    "PREVIEW_PORT_BUSY": _entry(
        "the port {value} is already used by a program this plugin did not start; it was not stopped or taken over",
        "der Port {value} schon von einem Programm belegt ist, das dieses Plugin nicht gestartet hat; es wurde weder beendet noch übernommen",
        "Please either let the page that answers there be checked or stop that program yourself",
        "Bitte lass entweder die Seite prüfen, die dort antwortet, oder beende dieses Programm selbst",
    ),
    "PREVIEW_EXITED": _entry(
        "the development server of the website {site} ended before it answered",
        "der Entwicklungsserver der Website {site} endete, bevor er antwortete",
        "Please run the website once in {path} to see why it ends",
        "Bitte starte die Website einmal in {path}, um den Grund zu sehen",
    ),
    "PREVIEW_DETACHED": _entry(
        "the development server on port {value} detached itself and is neither taken over nor stopped",
        "der Entwicklungsserver auf Port {value} sich selbst abgekoppelt hat und weder übernommen noch beendet wird",
        "Please stop it with the tool that started it",
        "Bitte beende ihn mit dem Werkzeug, das ihn gestartet hat",
    ),
    "PREVIEW_TIMEOUT": _entry(
        "the development server of the website {site} did not answer within {value} seconds",
        "der Entwicklungsserver der Website {site} nicht innerhalb von {value} Sekunden geantwortet hat",
        "Please either ask for the preview state in a moment or stop the preview",
        "Bitte frage entweder gleich nach dem Stand der Vorschau oder beende die Vorschau",
    ),
    "PREVIEW_STARTING": _entry(
        "the development server of the website {site} runs but does not answer yet",
        "der Entwicklungsserver der Website {site} läuft, aber noch nicht antwortet",
        "Please wait a moment",
        "Bitte warte einen Moment",
    ),
    "PREVIEW_NOT_OURS": _entry(
        "it cannot be shown that the program on port {value} was started by this plugin for this project",
        "sich nicht zeigen lässt, dass das Programm auf Port {value} von diesem Plugin für dieses Projekt gestartet wurde",
        "Please stop that program yourself if you no longer need it",
        "Bitte beende dieses Programm selbst, wenn du es nicht mehr brauchst",
    ),
    "PREVIEW_TOOL_UNAVAILABLE": _entry(
        "the tool {tool} is missing or cannot answer, so it cannot be told which program uses the port",
        "das Werkzeug {tool} fehlt oder nicht antwortet und sich daher nicht sagen lässt, welches Programm den Port nutzt",
        "Please make {tool} available",
        "Bitte stelle {tool} bereit",
    ),
    "PREVIEW_NOT_ATTRIBUTED": _entry(
        "a server answers on port {value}, but it cannot be told whether it is the one of this preview",
        "auf Port {value} ein Server antwortet, sich aber nicht sagen lässt, ob es der dieser Vorschau ist",
        "Please make sure that no other program uses that port",
        "Bitte stelle sicher, dass kein anderes Programm diesen Port nutzt",
    ),
    "PREVIEW_STATE_UNSAFE": _entry(
        "{path}, which the preview uses to remember its server, is a link, a foreign entry or open to other users; it was left untouched",
        "{path}, womit sich die Vorschau ihren Server merkt, ein Link, ein fremder Eintrag oder für andere offen ist; es wurde nicht angefasst",
        "Please move that entry away yourself",
        "Bitte verschiebe diesen Eintrag selbst",
    ),
    "PREVIEW_STATE_INSIDE": _entry(
        "{path}, where the preview would remember its server, lies inside the website project or the installed plugin",
        "{path}, wo sich die Vorschau ihren Server merken würde, im Website-Projekt oder im installierten Plugin liegt",
        "Please set TMPDIR and WEBSITE_MANAGER_STATE_DIR to a folder outside of both",
        "Bitte setze TMPDIR und WEBSITE_MANAGER_STATE_DIR auf einen Ordner außerhalb davon",
    ),
    "PREVIEW_NOT_STARTED": _entry(
        "the command '{command}' could not be started",
        "der Befehl '{command}' nicht gestartet werden konnte",
        "Please install Node.js and npm",
        "Bitte installiere Node.js und npm",
    ),
    "PREVIEW_STOP_FAILED": _entry(
        "the development server or its port {value} is still active after the stop",
        "der Entwicklungsserver oder sein Port {value} nach dem Beenden noch aktiv ist",
        "Please check the running programs yourself",
        "Bitte prüfe selbst die laufenden Programme",
    ),
    "PREVIEW_START_FAILED": _entry(
        "the start of the preview of the website {site} did not complete",
        "der Start der Vorschau der Website {site} nicht abgeschlossen wurde",
        "Please check that ps and lsof work and that the website starts on its own",
        "Bitte prüfe, dass ps und lsof funktionieren und die Website für sich allein startet",
    ),
    "PAGE_NOT_REACHABLE": _entry(
        "no page answers at {path}",
        "unter {path} keine Seite antwortet",
        "Please start the preview first",
        "Bitte starte zuerst die Vorschau",
    ),
    "PAGE_OTHER_SITE": _entry(
        "the page at {path} belongs to a different website",
        "die Seite unter {path} zu einer anderen Website gehört",
        "Please stop the other website yourself",
        "Bitte beende selbst die andere Website",
    ),
    "PAGE_IDENTITY_UNKNOWN": _entry(
        "it cannot be read which website the page at {path} belongs to",
        "sich nicht lesen lässt, zu welcher Website die Seite unter {path} gehört",
        "Please check that the website names itself in src/lib/site.ts",
        "Bitte prüfe, dass sich die Website in src/lib/site.ts selbst benennt",
    ),
    "PAGE_IDENTITY_ONLY": _entry(
        "no expected text was given, so the current content of the page at {path} is not confirmed",
        "kein erwarteter Text genannt wurde und der aktuelle Inhalt der Seite unter {path} damit nicht bestätigt ist",
        "Please name a text the page must show now",
        "Bitte nenne einen Text, den die Seite jetzt zeigen muss",
    ),
    "PAGE_STALE": _entry(
        "the page at {path} does not show the current content",
        "die Seite unter {path} nicht den aktuellen Inhalt zeigt",
        "Please reload the website or restart its preview",
        "Bitte lade die Website neu oder starte ihre Vorschau neu",
    ),
    # ---- edit
    "EDIT_OUTSIDE_SCOPE": _entry(
        "{path} lies outside what edit may change ({value})",
        "{path} außerhalb dessen liegt, was edit ändern darf ({value})",
        "Please order a change of one of these pages",
        "Bitte beauftrage eine Änderung an einer dieser Seiten",
    ),
    "EDIT_SITE_PATH_INVALID": _entry(
        "the website folder {path} is not a folder path inside the project",
        "der Website-Ordner {path} kein Ordnerpfad innerhalb des Projekts ist",
        *_REPAIR_LIST,
    ),
    "EDIT_LINK": _entry(
        "{path} is a symbolic link, and edit never reads or writes through links",
        "{path} ein symbolischer Link ist und edit nie durch Links liest oder schreibt",
        "Please replace that link by a real file or folder yourself",
        "Bitte ersetze diesen Link selbst durch eine echte Datei oder einen Ordner",
    ),
    "EDIT_BACKUP_LINK": _entry(
        "the backup area contains a symbolic link: {path}",
        "der Sicherungsbereich einen symbolischen Link enthält: {path}",
        "Please move that link away yourself",
        "Bitte verschiebe diesen Link selbst",
    ),
    "EDIT_BACKUP_IN_PROJECT": _entry(
        "the backup area {path} lies inside the website project",
        "der Sicherungsbereich {path} im Website-Projekt liegt",
        "Please set TMPDIR to a folder outside of it",
        "Bitte setze TMPDIR auf einen Ordner außerhalb davon",
    ),
    "EDIT_BACKUP_IN_PLUGIN": _entry(
        "the backup area {path} lies inside the installed plugin",
        "der Sicherungsbereich {path} im installierten Plugin liegt",
        "Please set TMPDIR to a folder outside of it",
        "Bitte setze TMPDIR auf einen Ordner außerhalb davon",
    ),
    "EDIT_NO_BACKUP_FOLDER": _entry(
        "no new backup folder could be created in {path}",
        "in {path} kein neuer Sicherungsordner angelegt werden konnte",
        "Please check that folder",
        "Bitte prüfe diesen Ordner",
    ),
    "EDIT_STATE_NOT_OURS": _entry(
        "{path} is not a backup folder of this edit",
        "{path} kein Sicherungsordner dieser Bearbeitung ist",
        "Please begin the edit again",
        "Bitte beginne die Bearbeitung neu",
    ),
    "EDIT_STATE_UNUSABLE": _entry(
        "the backup folder {path} is missing, a link or damaged",
        "der Sicherungsordner {path} fehlt, ein Link oder beschädigt ist",
        "Please keep what is there and begin the edit again",
        "Bitte behalte, was dort liegt, und beginne die Bearbeitung neu",
    ),
    "EDIT_STATE_OLD": _entry(
        "the backup folder {path} comes from a format this version does not read",
        "der Sicherungsordner {path} aus einem Format stammt, das diese Version nicht liest",
        "Please keep that backup and begin the edit again",
        "Bitte behalte diese Sicherung und beginne die Bearbeitung neu",
    ),
    "EDIT_BACKUP_DAMAGED": _entry(
        "the backup of the original in {path} is damaged or was replaced",
        "die Sicherung des Originals in {path} beschädigt oder ersetzt ist",
        "Please compare the page with your own copy",
        "Bitte vergleiche die Seite mit deiner eigenen Kopie",
    ),
    "EDIT_CHANGED_OUTSIDE": _entry(
        "{path} was changed or removed by someone else after edit last saw it",
        "{path} von jemand anderem geändert oder entfernt wurde, nachdem edit die Datei zuletzt gesehen hat",
        "Please keep the newer content and order the change again on it",
        "Bitte behalte den neueren Inhalt und beauftrage die Änderung darauf neu",
    ),
    "EDIT_PAGE_MISSING": _entry(
        "the start page {path} does not exist",
        "die Startseite {path} nicht existiert",
        "Please either restore it from your version history or a backup, or create the file yourself",
        "Bitte stelle sie entweder aus deiner Versionsverwaltung oder einer Sicherung wieder her oder lege die Datei selbst an",
    ),
    "EDIT_TYPE_UNSUPPORTED": _entry(
        "the website type '{value}' is not supported; edit works on astro-static only and converts nothing",
        "der Website-Typ '{value}' nicht unterstützt wird; edit arbeitet nur mit astro-static und wandelt nichts um",
        "Please choose a website of the type astro-static",
        "Bitte wähle eine Website vom Typ astro-static",
    ),
    "SITE_RULES_MISSING": _entry(
        "binding rules of the website are missing: {path}",
        "verbindliche Regeln der Website fehlen: {path}",
        "Please either restore them from your version history or a backup, or create the files there with your rules for this website",
        "Bitte stelle sie entweder aus deiner Versionsverwaltung oder einer Sicherung wieder her oder lege die Dateien dort mit deinen Regeln für diese Website an",
    ),
    "EDIT_PACKAGE_UNUSABLE": _entry(
        "{path} is missing, not an ordinary file or damaged",
        "{path} fehlt, keine normale Datei oder beschädigt ist",
        "Please either restore that file from your version history or a backup, or correct it by hand",
        "Bitte stelle diese Datei entweder aus deiner Versionsverwaltung oder einer Sicherung wieder her oder repariere sie von Hand",
    ),
    "EDIT_NEEDS_PACKAGES": {
        "cause": {
            "en": "the packages of the website are not installed in {path}",
            "de": "die Pakete der Website in {path} nicht installiert sind",
        },
        "fix": {
            "en": "Please run this in the project folder, in a terminal",
            "de": "Bitte führe dies im Projektordner in einem Terminal aus",
        },
        "commands": ["cd {site} && npm ci"],
    },
    "EDIT_NEEDS_LOCKFILE": {
        "cause": {
            "en": "{path} has no package-lock.json",
            "de": "in {path} keine package-lock.json liegt",
        },
        "fix": {
            "en": "Please run this in the project folder, in a terminal, and review the new file",
            "de": "Bitte führe dies im Projektordner in einem Terminal aus und prüfe die neue Datei",
        },
        "commands": ["cd {site} && npm install"],
    },
    "EDIT_NEEDS_COMMAND": _entry(
        "{path} lacks a command that is needed to check the website",
        "in {path} ein Befehl fehlt, der zum Prüfen der Website nötig ist",
        "Please either check the website with "
        + _call("verify")
        + " or add the command {value} to that file",
        "Bitte prüfe die Website entweder mit "
        + _call("verify")
        + " oder ergänze den Befehl {value} in dieser Datei",
    ),
    "EDIT_NOT_EXACT_NAME": _entry(
        "'{value}' is not the exact name of the website {site}",
        "'{value}' nicht der genaue Name der Website {site} ist",
        "Please use the name {site}",
        "Bitte verwende den Namen {site}",
    ),
    "EDIT_SITE_CHANGED": _entry(
        "the website is no longer the one this edit began with",
        "die Website nicht mehr die ist, mit der diese Bearbeitung begann",
        "Please restore the website list or begin the edit again",
        "Bitte stelle die Website-Liste wieder her oder beginne die Bearbeitung neu",
    ),
    "EDIT_RESOLVER_UNREADABLE": _entry(
        "the website could not be determined",
        "die Website nicht bestimmt werden konnte",
        "Please repeat the call and name the website",
        "Bitte wiederhole den Aufruf und nenne die Website",
    ),
    "EDIT_REPAIR_LIMIT": _entry(
        "both repair rounds ({value}) are used up",
        "beide Reparaturrunden ({value}) verbraucht sind",
        "Please have the remaining findings reported instead of writing again",
        "Bitte lass dir die verbleibenden Befunde nennen, statt erneut zu schreiben",
    ),
    "EDIT_WRITE_FAILED": _entry(
        "{path} could not be written",
        "{path} nicht geschrieben werden konnte",
        "Please check that the file is writable and the disk has free space",
        "Bitte prüfe, ob die Datei beschreibbar ist und der Datenträger Platz hat",
    ),
    "EDIT_CONTENT_UNREADABLE": _entry(
        "the new content {path} cannot be read",
        "der neue Inhalt {path} nicht gelesen werden kann",
        "Please provide the content again",
        "Bitte stelle den Inhalt erneut bereit",
    ),
    "EDIT_TEXT_NOT_UTF8": _entry(
        "the search or replacement text is not valid UTF-8",
        "der Such- oder Ersatztext kein gültiges UTF-8 ist",
        "Please provide the text again",
        "Bitte gib den Text erneut an",
    ),
    "EDIT_FIND_EMPTY": _entry(
        "the text to search for is empty",
        "der Suchtext leer ist",
        "Please name the text to replace",
        "Bitte nenne den zu ersetzenden Text",
    ),
    "EDIT_FIND_COUNT": _entry(
        "the text to replace occurs {value} times in the page instead of exactly once",
        "der zu ersetzende Text {value}-mal statt genau einmal in der Seite vorkommt",
        "Please name a text that occurs exactly once",
        "Bitte nenne einen Text, der genau einmal vorkommt",
    ),
    "EDIT_CHECKS_FAILED": _entry(
        "the build or the check of the website {site} failed",
        "der Build oder die Prüfung der Website {site} fehlgeschlagen ist",
        "Please ask for the output of the build and the check and have the cause repaired",
        "Bitte lass dir die Ausgabe von Build und Prüfung zeigen und die Ursache beheben",
    ),
    "EDIT_END_CONFLICT": _entry(
        "{path} no longer is the result of this edit",
        "{path} nicht mehr das Ergebnis dieser Bearbeitung ist",
        "Please compare the file with the backup and order the change again",
        "Bitte vergleiche die Datei mit der Sicherung und beauftrage die Änderung neu",
    ),
    # ---- project layout
    "PROJECT_EARLIER_FOLDER": _entry(
        "{path} is the earlier place for the working files of your websites and is no longer read",
        "{path} der frühere Ablageort für die Arbeitsdateien deiner Websites ist und nicht mehr gelesen wird",
        "Please move its content to {new} yourself and remove the earlier folder",
        "Bitte verschiebe seinen Inhalt selbst nach {new} und entferne den früheren Ordner",
    ),
    "PROJECT_EARLIER_DESIGNS": _entry(
        "{path} is the earlier place for the drafts of a website and is no longer read",
        "{path} der frühere Ablageort für die Entwürfe einer Website ist und nicht mehr gelesen wird",
        "Please move its content to {new} yourself and remove the earlier folder",
        "Bitte verschiebe seinen Inhalt selbst nach {new} und entferne den früheren Ordner",
    ),
    # ---- pictures
    "FONT_UNKNOWN": _entry(
        "{value} cannot be the name of a font",
        "{value} kein Schriftname sein kann",
        "Please name the font as Google Fonts writes it",
        "Bitte nenne die Schrift so, wie Google Fonts sie schreibt",
    ),
    "FONT_NOT_LOADED": _entry(
        "the font {value} could not be loaded from the free font collection",
        "die Schrift {value} nicht aus der freien Schriftensammlung geladen werden konnte",
        "Please either check your internet connection and the name of the font, or use Archivo, Fraunces or Manrope",
        "Bitte prüfe entweder deine Internetverbindung und den Namen der Schrift, oder nimm Archivo, Fraunces oder Manrope",
    ),
    "IMAGE_TOOL_MISSING": _entry(
        "Codex, which creates the pictures, is not installed on this computer",
        "Codex, das die Bilder erzeugt, auf diesem Rechner nicht installiert ist",
        "Please either install Codex and sign in there, or give me your own photos",
        "Bitte installiere entweder Codex und melde dich dort an, oder gib mir eigene Fotos",
    ),
    "IMAGE_NOT_CREATED": _entry(
        "Codex did not deliver a picture",
        "Codex kein Bild geliefert hat",
        "Please either check in Codex that you are signed in and have usage left, or give me your own photos",
        "Bitte prüfe entweder in Codex, ob du angemeldet bist und noch Kontingent hast, oder gib mir eigene Fotos",
    ),
    "IMAGE_INVALID": _entry(
        "{path} is not a picture that can be used",
        "{path} kein verwendbares Bild ist",
        "Please use a PNG, JPEG or WebP file of at most 20 MB",
        "Bitte nimm eine PNG-, JPEG- oder WebP-Datei mit höchstens 20 MB",
    ),
    "IMAGE_NAME": _entry(
        "the picture name {value} cannot be used",
        "der Bildname {value} nicht verwendbar ist",
        "Please use lowercase letters, digits and hyphens",
        "Bitte nimm Kleinbuchstaben, Ziffern und Bindestriche",
    ),
    "IMAGE_ALT": _entry(
        "the description of what the picture shows is missing",
        "die Beschreibung fehlt, was auf dem Bild zu sehen ist",
        "Please say in one sentence what it shows",
        "Bitte sage in einem Satz, was es zeigt",
    ),
    "IMAGE_DESCRIPTION": _entry(
        "it is not said what the new picture should show",
        "nicht gesagt ist, was das neue Bild zeigen soll",
        "Please describe the picture you want",
        "Bitte beschreibe das gewünschte Bild",
    ),
    "IMAGE_UNKNOWN": _entry(
        "there is no saved picture {value} for this website",
        "es zu dieser Website kein gespeichertes Bild {value} gibt",
        "Please name one of the saved pictures",
        "Bitte nenne eines der gespeicherten Bilder",
    ),
    "IMAGE_TARGET": _entry(
        "{value} is no place for a draft picture",
        "{value} kein Ablageort für ein Entwurfsbild ist",
        "Please name the directions or a design revision",
        "Bitte nenne die Richtungen oder eine Entwurfsrunde",
    ),
    "IMAGE_TAKEN": _entry(
        "{path} already holds another file, which is not overwritten",
        "{path} bereits eine andere Datei enthält, die nicht überschrieben wird",
        "Please move that file away yourself",
        "Bitte verschiebe diese Datei selbst",
    ),
    # ---- review
    "REPORT_LINK": _entry(
        "{path} is a symbolic link, and the working files must stay inside the project",
        "{path} ein symbolischer Link ist und die Arbeitsdateien im Projekt bleiben müssen",
        "Please replace that link by a real folder yourself",
        "Bitte ersetze diesen Link selbst durch einen echten Ordner",
    ),
    "SITE_NAME_UNUSABLE": _entry(
        "the website name '{value}' cannot be used as a folder name",
        "der Website-Name '{value}' nicht als Ordnername taugt",
        *_REPAIR_LIST,
    ),
    "REPORT_NOT_FOLDER": _entry(
        "{path} exists but is not a folder",
        "{path} existiert, aber kein Ordner ist",
        "Please move that entry away yourself",
        "Bitte verschiebe diesen Eintrag selbst",
    ),
    "REPORT_OUTSIDE": _entry(
        "the folder {path} would lie outside the project",
        "der Ordner {path} außerhalb des Projekts läge",
        "Please remove the link that leads out of the project",
        "Bitte entferne den Link, der aus dem Projekt führt",
    ),
    "WORKLIST_UNREADABLE": _entry(
        "the work list {path} cannot be read",
        "die Arbeitsliste {path} nicht gelesen werden kann",
        "Please restore it from your own copy or move it aside to start a new list",
        "Bitte stelle sie aus deiner eigenen Kopie wieder her oder verschiebe sie, um eine neue Liste zu beginnen",
    ),
    "WORKLIST_DAMAGED": _entry(
        "the work list {path} is incomplete: it was damaged or edited",
        "die Arbeitsliste {path} unvollständig ist: sie wurde beschädigt oder bearbeitet",
        "Please restore it from your own copy or move it aside to start a new list",
        "Bitte stelle sie aus deiner eigenen Kopie wieder her oder verschiebe sie, um eine neue Liste zu beginnen",
    ),
    "WORKLIST_EDITED": _entry(
        "the work list {path} was edited by hand; no decision was overwritten",
        "die Arbeitsliste {path} von Hand bearbeitet wurde; keine Entscheidung wurde überschrieben",
        "Please restore the file and change decisions only through review",
        "Bitte stelle die Datei wieder her und ändere Entscheidungen nur über review",
    ),
    "WORKLIST_INVALID": _entry(
        "the content of the work list {path} is not valid",
        "der Inhalt der Arbeitsliste {path} ungültig ist",
        "Please restore it from your own copy or move it aside to start a new list",
        "Bitte stelle sie aus deiner eigenen Kopie wieder her oder verschiebe sie, um eine neue Liste zu beginnen",
    ),
    "WORKLIST_OTHER_SITE": _entry(
        "the work list {path} belongs to a different website",
        "die Arbeitsliste {path} zu einer anderen Website gehört",
        "Please restore it from your own copy or move it aside to start a new list",
        "Bitte stelle sie aus deiner eigenen Kopie wieder her oder verschiebe sie, um eine neue Liste zu beginnen",
    ),
    "WORKLIST_VERSION": _entry(
        "the work list {path} has a format this version does not read",
        "die Arbeitsliste {path} ein Format hat, das diese Version nicht liest",
        "Please move that file aside to start a new list; it is never converted",
        "Bitte verschiebe diese Datei, um eine neue Liste zu beginnen; sie wird nie umgewandelt",
    ),
    "WORKLIST_LOCKED": _entry(
        "another review run holds {path}",
        "ein anderer review-Lauf {path} belegt",
        "Please wait for that run; if none is active because it was ended, remove that file by hand",
        "Bitte warte auf diesen Lauf; läuft keiner mehr, weil er beendet wurde, entferne diese Datei von Hand",
    ),
    "WORKLIST_CHANGED": _entry(
        "{path} was changed while this run was working; nothing in it was overwritten",
        "{path} während dieses Laufs geändert wurde; nichts darin wurde überschrieben",
        "Please run the command again",
        "Bitte führe den Befehl noch einmal aus",
    ),
    "NO_WORKLIST": _entry(
        "there is no work list for the website {site} yet",
        "es für die Website {site} noch keine Arbeitsliste gibt",
        "Please let the website be checked first",
        "Bitte lass die Website zuerst prüfen",
    ),
    "PROPOSAL_NO_FINDING": _entry(
        "no open finding '{value}' exists for this proposal",
        "es für diesen Vorschlag keinen offenen Befund '{value}' gibt",
        "Please name an open finding",
        "Bitte nenne einen offenen Befund",
    ),
    "DECISION_UNKNOWN_STATUS": _entry(
        "'{value}' is not one of the possible decisions",
        "'{value}' keine der möglichen Entscheidungen ist",
        "Please say whether it should be done, stay open or never be proposed again",
        "Bitte sag, ob es umgesetzt werden, offen bleiben oder nie mehr vorgeschlagen werden soll",
    ),
    "FINDING_UNKNOWN": _entry(
        "there is no finding '{value}'",
        "es keinen Befund '{value}' gibt",
        "Please name a finding from the work list",
        "Bitte nenne einen Befund aus der Arbeitsliste",
    ),
    "DECISION_NEEDS_CHANGE": _entry(
        "{value} is already {status}, and changing an earlier decision needs an explicit instruction",
        "{value} schon {status} ist und das Ändern einer früheren Entscheidung einen ausdrücklichen Auftrag braucht",
        "Please say explicitly that the decision should change",
        "Bitte sage ausdrücklich, dass die Entscheidung geändert werden soll",
    ),
    "DECISION_REOPEN_FIRST": _entry(
        "{value} was rejected and its proposal was not kept",
        "{value} abgelehnt wurde und sein Vorschlag nicht aufbewahrt ist",
        "Please reopen it first and approve the new proposal after you have seen it",
        "Bitte öffne den Befund zuerst wieder und gib den neuen Vorschlag frei, nachdem du ihn gesehen hast",
    ),
    "EDITORIAL_TEXT_NOT_FOUND": _entry(
        "the text “{value}” of a suggestion does not stand in {path} like that",
        "der Text „{value}“ eines Vorschlags so nicht in {path} steht",
        "Please take the text exactly as it stands in the file",
        "Bitte übernimm den Text genau so, wie er in der Datei steht",
    ),
    "APPLIED_NOT_APPROVED": _entry(
        "{value} is not an approved finding",
        "{value} kein freigegebener Befund ist",
        "Please approve the proposal first",
        "Bitte gib zuerst den Vorschlag frei",
    ),
    "APPLY_NOT_APPROVED": _entry(
        "{value} is {status}, not approved",
        "{value} nicht freigegeben, sondern {status} ist",
        "Please approve the documented proposal first",
        "Bitte gib zuerst den dokumentierten Vorschlag frei",
    ),
    "APPLY_APPROVAL_VOID": _entry(
        "the proposal or the starting point of {value} changed since the approval",
        "sich Vorschlag oder Ausgangslage von {value} seit der Freigabe geändert haben",
        "Please decide about it again",
        "Bitte entscheide erneut darüber",
    ),
    "APPLY_NO_EDIT": _entry(
        "the proposal of {value} contains no change that can be applied automatically",
        "der Vorschlag zu {value} keine Änderung enthält, die automatisch umgesetzt werden kann",
        "Please have the agreed change made by hand and the website checked again",
        "Bitte lass die vereinbarte Änderung von Hand umsetzen und die Website danach erneut prüfen",
    ),
    "APPLY_EMPTY_TEXT": _entry(
        "{value}: the text to replace is empty",
        "bei {value} der zu ersetzende Text leer ist",
        "Please correct the proposal",
        "Bitte korrigiere den Vorschlag",
    ),
    "APPLY_NO_CHANGE": _entry(
        "{value}: the proposal does not change anything",
        "der Vorschlag zu {value} nichts ändert",
        "Please correct the proposal",
        "Bitte korrigiere den Vorschlag",
    ),
    "APPLY_TEXT_COUNT": _entry(
        "{value}: the text to replace occurs {count} times in {path} instead of exactly once",
        "bei {value} der zu ersetzende Text {count}-mal statt genau einmal in {path} vorkommt",
        "Please check whether it was applied already or the file changed, then renew the proposal",
        "Bitte prüfe, ob er schon umgesetzt wurde oder sich die Datei geändert hat, und erneuere dann den Vorschlag",
    ),
    "APPLY_OVERLAP": _entry(
        "{first} and {second} change overlapping text in {path}, which contradicts itself",
        "{first} und {second} überlappenden Text in {path} ändern und sich damit widersprechen",
        "Please approve only one of them or renew a proposal",
        "Bitte gib nur einen davon frei oder erneuere einen Vorschlag",
    ),
    "APPLY_OTHER_FILES_CHANGED": _entry(
        "files outside the approved scope changed while applying: {path}",
        "sich beim Umsetzen Dateien außerhalb des freigegebenen Umfangs geändert haben: {path}",
        "Please check these files",
        "Bitte prüfe diese Dateien",
    ),
    "APPLY_PATH_INVALID": _entry(
        "the file '{path}' of the proposal must be a relative path inside the website",
        "die Datei '{path}' des Vorschlags ein relativer Pfad innerhalb der Website sein muss",
        "Please correct the proposal",
        "Bitte korrigiere den Vorschlag",
    ),
    "APPLY_PATH_OUTSIDE": _entry(
        "the file '{path}' of the proposal is outside the site folder {site}",
        "die Datei '{path}' des Vorschlags außerhalb des Website-Ordners {site} liegt",
        "Please correct the proposal",
        "Bitte korrigiere den Vorschlag",
    ),
    "APPLY_PATH_LINK": _entry(
        "the file '{path}' of the proposal passes through a symbolic link",
        "der Pfad '{path}' des Vorschlags durch einen symbolischen Link führt",
        "Please name the real file in the proposal",
        "Bitte nenne im Vorschlag die echte Datei",
    ),
    "APPLY_FILE_MISSING": _entry(
        "the file '{path}' of the proposal does not exist",
        "die Datei '{path}' des Vorschlags nicht existiert",
        "Please renew the proposal",
        "Bitte erneuere den Vorschlag",
    ),
    "APPLY_FILE_PRIVATE": _entry(
        "the file '{path}' is private or ignored, and apply only changes source files of the project",
        "die Datei '{path}' privat oder ausgeschlossen ist und apply nur Quelldateien des Projekts ändert",
        "Please correct the proposal",
        "Bitte korrigiere den Vorschlag",
    ),
    "APPLY_FILE_NOT_TEXT": _entry(
        "the file '{path}' cannot be read as UTF-8 text",
        "die Datei '{path}' nicht als UTF-8-Text gelesen werden kann",
        "Please change that file by hand",
        "Bitte ändere diese Datei von Hand",
    ),
    "INPUT_UNREADABLE": _entry(
        "the input file {path} cannot be read",
        "die Eingabedatei {path} nicht gelesen werden kann",
        "Please provide it again",
        "Bitte stelle sie erneut bereit",
    ),
    "BROWSER_PAGE_UNKNOWN": _entry(
        "the browser results name {value}, which is not the path of a built page",
        "die Browserergebnisse {value} nennen, was kein Pfad einer gebauten Seite ist",
        "Please give each page as its path only, for example / or /404",
        "Bitte nenne jede Seite nur mit ihrem Pfad, zum Beispiel / oder /404",
    ),
    "TOOL_MISSING": _entry(
        "the tool {tool} was not found",
        "das Werkzeug {tool} nicht gefunden wurde",
        "Please install Node.js and npm",
        "Bitte installiere Node.js und npm",
    ),
    "SETUP_TOOLS_MAC": {
        "cause": {
            "en": "{tool} was not found on this computer, and the website needs Node.js {least} or newer with npm",
            "de": "{tool} auf diesem Computer nicht gefunden wurde und die Website Node.js {least} oder neuer mit npm braucht",
        },
        "fix": {
            "en": "Please run this in a terminal",
            "de": "Bitte führe dies in einem Terminal aus",
        },
        "commands": ["brew install node"],
        "after": {
            "en": "Without Homebrew, install Node.js from https://nodejs.org instead.",
            "de": "Ohne Homebrew installiere Node.js stattdessen von https://nodejs.org.",
        },
    },
    "SETUP_TOOLS_WINDOWS": {
        "cause": {
            "en": "{tool} was not found on this computer, and the website needs Node.js {least} or newer with npm",
            "de": "{tool} auf diesem Computer nicht gefunden wurde und die Website Node.js {least} oder neuer mit npm braucht",
        },
        "fix": {
            "en": "Please run this in a terminal",
            "de": "Bitte führe dies in einem Terminal aus",
        },
        "commands": ["winget install OpenJS.NodeJS.LTS"],
        "after": {
            "en": "Then open a new terminal and restart the app; without winget, install Node.js from https://nodejs.org instead.",
            "de": "Öffne danach ein neues Terminal und starte die App neu; ohne winget installiere Node.js stattdessen von https://nodejs.org.",
        },
    },
    "SETUP_TOOLS_OTHER": _entry(
        "{tool} was not found on this computer, and the website needs Node.js {least} or newer with npm",
        "{tool} auf diesem Computer nicht gefunden wurde und die Website Node.js {least} oder neuer mit npm braucht",
        "Please install Node.js {least} or newer from https://nodejs.org",
        "Bitte installiere Node.js {least} oder neuer von https://nodejs.org",
    ),
    "NODE_VERSION_UNKNOWN": _entry(
        "the version of Node cannot be read, so it is not known whether it is at least {least}",
        "sich die Version von Node nicht lesen lässt und daher offen ist, ob sie mindestens {least} ist",
        "Please install a newer Node.js",
        "Bitte installiere ein neueres Node.js",
    ),
    "NODE_TOO_OLD": _entry(
        "Node {value} is older than the required {least}",
        "Node {value} älter als die verlangte Version {least} ist",
        "Please install a newer Node.js",
        "Bitte installiere ein neueres Node.js",
    ),
    "AUDIT_NEEDS_PACKAGES": {
        "cause": {
            "en": "the packages of the website are not installed in {path}",
            "de": "die Pakete der Website in {path} nicht installiert sind",
        },
        "fix": {
            "en": "Please run this in the folder {path}, in a terminal",
            "de": "Bitte führe dies im Ordner {path} in einem Terminal aus",
        },
        "commands": ["npm ci"],
    },
    "AUDIT_NEEDS_LOCKFILE": {
        "cause": {
            "en": "{path} has no package-lock.json, so the installation cannot be repeated exactly",
            "de": "in {path} keine package-lock.json liegt und die Installation damit nicht genau wiederholbar ist",
        },
        "fix": {
            "en": "Please run this in the folder {path}, in a terminal, and review the new file",
            "de": "Bitte führe dies im Ordner {path} in einem Terminal aus und prüfe die neue Datei",
        },
        "commands": ["npm install"],
    },
    "AUDIT_BUILD_FAILED": {
        "cause": {
            "en": "the build of the website {site} failed or produced no output",
            "de": "der Build der Website {site} fehlgeschlagen ist oder nichts erzeugt hat",
        },
        "fix": {
            "en": "Please run this in the folder {path}, in a terminal, and repair the error it shows",
            "de": "Bitte führe dies im Ordner {path} in einem Terminal aus und behebe den angezeigten Fehler",
        },
        "commands": ["npm run build"],
    },
    "AUDIT_CHECK_INCOMPLETE": {
        "cause": {
            "en": "the {value} of the website {site} could not be carried out or read",
            "de": "die {value} der Website {site} nicht ausgeführt oder gelesen werden konnte",
        },
        "fix": {
            "en": "Please run this in the folder {path}, in a terminal, and repair the reason it shows",
            "de": "Bitte führe dies im Ordner {path} in einem Terminal aus und behebe den angezeigten Grund",
        },
        "commands": ["npm run {script}"],
    },
    "AUDIT_CHANGED_FILES": _entry(
        "the checks changed project files although they may only read: {path}",
        "die Prüfungen Projektdateien geändert haben, obwohl sie nur lesen dürfen: {path}",
        "Please check these files and repair the check that changed them",
        "Bitte prüfe diese Dateien und repariere die Prüfung, die sie geändert hat",
    ),
    # ---- guided flow
    "FLOW_LINK": _entry(
        "{path} is a symbolic link, and the project state is never read or written through links",
        "{path} ein symbolischer Link ist und der Projektstand nie durch Links gelesen oder geschrieben wird",
        "Please replace that link by a real file or folder yourself",
        "Bitte ersetze diesen Link selbst durch eine echte Datei oder einen Ordner",
    ),
    "FLOW_FILE_TOO_LARGE": _entry(
        "{path} is too large to be read",
        "{path} zu groß zum Lesen ist",
        "Please reduce that file",
        "Bitte verkleinere diese Datei",
    ),
    "FLOW_RECORD_UNREADABLE": _entry(
        "the saved project state {path} is damaged or has an unknown format; nothing is repaired or overwritten",
        "der gespeicherte Projektstand {path} beschädigt ist oder ein unbekanntes Format hat; nichts wird repariert oder überschrieben",
        "Please restore that file from your own copy",
        "Bitte stelle diese Datei aus deiner eigenen Kopie wieder her",
    ),
    "BRIEF_DAMAGED": _entry(
        "the brief {path} is damaged; it is not repaired or overwritten",
        "das Briefing {path} beschädigt ist; es wird nicht repariert oder überschrieben",
        "Please restore it from brief-history",
        "Bitte stelle es aus brief-history wieder her",
    ),
    "BRIEF_INVALID": _entry(
        "the brief is incomplete or has a wrong form",
        "das Briefing unvollständig ist oder die falsche Form hat",
        "Please have these points corrected and save the brief again: {points}",
        "Bitte lass diese Punkte korrigieren und speichere das Briefing erneut: {points}",
    ),
    "BRIEF_FILE_MISSING": _entry(
        "a brief was saved before, but {path} is missing; nothing is overwritten",
        "schon ein Briefing gespeichert war, {path} aber fehlt; nichts wird überschrieben",
        "Please restore it from brief-history first",
        "Bitte stelle es zuerst aus brief-history wieder her",
    ),
    "BRIEF_REVISION_MISMATCH": _entry(
        "{path} and the saved project state do not belong together; nothing is overwritten",
        "{path} und der gespeicherte Projektstand nicht zusammenpassen; nichts wird überschrieben",
        "Please compare the file with brief-history and resolve it by hand",
        "Bitte vergleiche die Datei mit brief-history und kläre es von Hand",
    ),
    "BRIEF_HISTORY_DIFFERS": _entry(
        "{path} already exists with different content; history is never overwritten",
        "{path} schon mit anderem Inhalt existiert; die Historie wird nie überschrieben",
        "Please compare the files and resolve it by hand",
        "Bitte vergleiche die Dateien und kläre es von Hand",
    ),
    "BRIEF_NONE": _entry(
        "there is no brief yet",
        "es noch kein Briefing gibt",
        "Please work out the brief first with /{plugin}:brief (in Codex: ${plugin}:brief)",
        "Bitte erarbeite zuerst das Briefing mit /{plugin}:brief (in Codex: ${plugin}:brief)",
    ),
    "BRIEF_OPEN_FIELDS": _entry(
        "these points of the brief are not confirmed yet: {value}",
        "diese Punkte des Briefings noch nicht bestätigt sind: {value}",
        "Please clarify and confirm them first",
        "Bitte kläre und bestätige sie zuerst",
    ),
    "BRIEF_NOT_CONFIRMED": _entry(
        "the brief is not confirmed, or it changed after its confirmation",
        "das Briefing nicht bestätigt ist oder sich nach der Bestätigung geändert hat",
        "Please confirm the current brief first with /{plugin}:brief (in Codex: ${plugin}:brief)",
        "Bitte bestätige zuerst das aktuelle Briefing mit /{plugin}:brief (in Codex: ${plugin}:brief)",
    ),
    "STATEMENT_NEEDED": _entry(
        "your own explicit statement is missing; a preference or silence is not a confirmation",
        "deine eigene ausdrückliche Aussage fehlt; eine Vorliebe oder Schweigen ist keine Bestätigung",
        "Please say explicitly what you confirm",
        "Bitte sage ausdrücklich, was du bestätigst",
    ),
    "SITE_NOT_LISTED": _entry(
        "the website list {path} does not name the website {site}, although files of it exist",
        "die Website-Liste {path} die Website {site} nicht nennt, obwohl Dateien von ihr vorhanden sind",
        "Please either restore its entry in that file or move those files away yourself",
        "Bitte stelle entweder ihren Eintrag in dieser Datei wieder her oder verschiebe diese Dateien selbst",
    ),
    "SITE_FILES_MISSING": _entry(
        "files the website needs for this step are missing: {path}",
        "Dateien fehlen, die die Website für diesen Schritt braucht: {path}",
        "Please either restore them from your version history or a backup, or create them yourself",
        "Bitte stelle sie entweder aus deiner Versionsverwaltung oder einer Sicherung wieder her oder lege sie selbst an",
    ),
    "SETUP_INCOMPLETE": _entry(
        "the website {site} is not completely set up",
        "die Website {site} nicht vollständig eingerichtet ist",
        *_SETUP_FIRST,
    ),
    "DESIGN_NEEDS_FEEDBACK": _entry(
        "the latest design revision {value} has no feedback yet",
        "zur letzten Entwurfsrunde {value} noch keine Rückmeldung vorliegt",
        "Please say first what should change",
        "Bitte sage zuerst, was sich ändern soll",
    ),
    "DESIGN_REVISION_MISSING": _entry(
        "the design folder {path} does not exist",
        "der Entwurfsordner {path} nicht existiert",
        "Please start that revision first",
        "Bitte beginne diese Entwurfsrunde zuerst",
    ),
    "DESIGN_REVISION_CHANGED": _entry(
        "design revision {value} was changed after it was registered, and revisions are never changed",
        "die Entwurfsrunde {value} nach der Erfassung geändert wurde und Runden nie geändert werden",
        "Please make a new revision",
        "Bitte mache eine neue Entwurfsrunde",
    ),
    "DESIGN_ORDER": _entry(
        "design revisions are registered in order, and revision {value} is not the next one",
        "Entwurfsrunden der Reihe nach erfasst werden und {value} nicht die nächste ist",
        "Please register the next revision",
        "Bitte erfasse die nächste Runde",
    ),
    "DESIGN_TOO_FEW": _entry(
        "a design revision needs at least one variant, but there are {value}",
        "eine Entwurfsrunde mindestens eine Variante braucht, es aber {value} sind",
        "Please add the missing variant",
        "Bitte ergänze die fehlende Variante",
    ),
    "DIRECTIONS_COUNT": _entry(
        "exactly three design directions are needed, but there are {value}",
        "genau drei Gestaltungsrichtungen nötig sind, es aber {value} sind",
        "Please have exactly three directions drafted",
        "Bitte lass genau drei Richtungen entwerfen",
    ),
    "PLAN_INVALID": _entry(
        "the page plan does not hold together",
        "der Seitenplan nicht stimmig ist",
        "Please say again which pages the website should have and how they belong together",
        "Bitte sage noch einmal, welche Seiten die Website haben soll und wie sie zusammengehören",
    ),
    "PLAN_NEEDED": _entry(
        "it is not decided yet which pages the website has",
        "noch nicht entschieden ist, welche Seiten die Website hat",
        "Please decide between one page, a start page with further pages, or several pages first",
        "Bitte entscheide zuerst zwischen einer einzigen Seite, einer Startseite mit Unterseiten oder mehreren Seiten",
    ),
    "NPM_MISSING": _entry(
        "npm, which builds the website, is not installed on this computer",
        "npm, womit die Website gebaut wird, auf diesem Rechner nicht installiert ist",
        "Please install Node with npm",
        "Bitte installiere Node mit npm",
    ),
    "STAGE_INVALID": _entry(
        "{path} holds no files that could be written",
        "{path} keine Dateien enthält, die geschrieben werden könnten",
        "Please have the pages prepared again",
        "Bitte lass die Seiten erneut vorbereiten",
    ),
    "STAGE_OUTSIDE": _entry(
        "{path} lies outside the pages, layouts and styles of the website",
        "{path} außerhalb der Seiten, Vorlagen und Stile der Website liegt",
        "Please change that file yourself if you really want that",
        "Bitte ändere diese Datei selbst, falls du das wirklich willst",
    ),
    "PAGES_MISSING": _entry(
        "these pages of the page plan do not exist yet: {value}",
        "diese Seiten aus dem Seitenplan noch fehlen: {value}",
        "Please have them written as well",
        "Bitte lass auch sie schreiben",
    ),
    "PALETTE_NEEDED": _entry(
        "the colours of the chosen look are not named",
        "die Farben des gewählten Entwurfs nicht genannt sind",
        "Please say which colours should apply",
        "Bitte sage, welche Farben gelten sollen",
    ),
    "DIRECTION_NEEDED": _entry(
        "no design direction has been chosen yet",
        "noch keine Gestaltungsrichtung gewählt ist",
        "Please choose a direction first or name a page you like as a model",
        "Bitte wähle zuerst eine Richtung oder nenne eine Seite als Vorbild, die dir gefällt",
    ),
    "KNOWLEDGE_UNREADABLE": _entry(
        "the saved notes about this website in {path} cannot be read",
        "die gemerkten Angaben zu dieser Website in {path} nicht lesbar sind",
        *_REPAIR_FILE,
    ),
    "KNOWLEDGE_EMPTY": _entry(
        "there is nothing to remember",
        "es nichts zu merken gibt",
        "Please say what should be remembered",
        "Bitte sage, was gemerkt werden soll",
    ),
    "KNOWLEDGE_UNKNOWN": _entry(
        "nothing is remembered that reads: {value}",
        "nichts gemerkt ist, das lautet: {value}",
        "Please name one of the saved notes exactly",
        "Bitte nenne eine der gemerkten Angaben genau",
    ),
    "DESIGN_REJECTED": _entry(
        "the design variants do not meet the rules for prototypes",
        "die Entwurfsvarianten die Regeln für Prototypen nicht erfüllen",
        "Please correct these points and have the variants checked again: {points}",
        "Bitte korrigiere diese Punkte und lass die Varianten erneut prüfen: {points}",
    ),
    "DESIGN_LEFTOVER": _entry(
        "{path} exists although the revision is not registered; it is not overwritten",
        "{path} existiert, obwohl die Runde nicht erfasst ist; die Datei wird nicht überschrieben",
        "Please resolve it by hand",
        "Bitte kläre das von Hand",
    ),
    "DESIGN_NONE": _entry(
        "there is no design revision yet",
        "es noch keine Entwurfsrunde gibt",
        "Please make the design variants first",
        "Bitte erstelle zuerst die Entwurfsvarianten",
    ),
    "FEEDBACK_EMPTY": _entry(
        "the feedback is empty",
        "die Rückmeldung leer ist",
        "Please say what should change",
        "Bitte sage, was sich ändern soll",
    ),
    "APPROVAL_NOT_LATEST": _entry(
        "revision {value} is not the latest one shown ({latest}), and an approval belongs to the revision you saw",
        "die Runde {value} nicht die zuletzt gezeigte ist ({latest}) und eine Freigabe zur gesehenen Runde gehört",
        "Please approve a variant of the latest revision",
        "Bitte gib eine Variante der letzten Runde frei",
    ),
    "VARIANT_MISSING": _entry(
        "variant {value} does not exist in revision {revision}",
        "die Variante {value} in der Runde {revision} nicht existiert",
        "Please name an existing variant",
        "Bitte nenne eine vorhandene Variante",
    ),
    "DESIGN_VARIANTS_DIFFER": _entry(
        "the variants differ from what was registered",
        "die Varianten von dem abweichen, was erfasst wurde",
        "Please make a new revision",
        "Bitte mache eine neue Entwurfsrunde",
    ),
    "BRIEF_NEWER_THAN_DESIGN": _entry(
        "the brief changed since these variants were made",
        "sich das Briefing seit diesen Varianten geändert hat",
        "Please make a new revision first",
        "Bitte mache zuerst eine neue Entwurfsrunde",
    ),
    "APPROVAL_INVALID": _entry(
        "there is no valid design approval: none was given or it is out of date",
        "keine gültige Design-Freigabe vorliegt: es gab keine oder sie ist veraltet",
        "Please approve one variant of the latest revision",
        "Bitte gib eine Variante der letzten Runde frei",
    ),
    "PAGE_CHANGED": _entry(
        "{path} was changed by someone else and is not overwritten",
        "{path} von jemand anderem geändert wurde und nicht überschrieben wird",
        "Please compare the page and decide whether your current page or the approved design wins",
        "Bitte vergleiche die Seite und entscheide, ob deine aktuelle Seite oder der freigegebene Entwurf gilt",
    ),
    "PAGE_UNCHANGED": _entry(
        "{path} is unchanged since the start, so nothing is recorded as implemented",
        "{path} seit dem Start unverändert ist und deshalb nichts als umgesetzt erfasst wird",
        "Please implement the approved design first",
        "Bitte setze zuerst den freigegebenen Entwurf um",
    ),
    "IMPLEMENTATION_NOT_STARTED": _entry(
        "no implementation was started for the current approval",
        "für die aktuelle Freigabe keine Umsetzung begonnen wurde",
        "Please start the implementation first",
        "Bitte beginne zuerst die Umsetzung",
    ),
    "IMPLEMENTATION_NOT_DONE": _entry(
        "the implementation is not recorded as done, so no checks are recorded",
        "die Umsetzung noch nicht als erledigt erfasst ist und deshalb keine Prüfungen erfasst werden",
        "Please finish the implementation first",
        "Bitte schließe zuerst die Umsetzung ab",
    ),
    "VISUAL_VALUE": _entry(
        "'{value}' is not a result of the visual check",
        "'{value}' kein Ergebnis der Sichtprüfung ist",
        "Please name one of these: open, passed or failed",
        "Bitte nenne eines davon: open, passed oder failed",
    ),
    "VISUAL_NEEDS_NOTE": _entry(
        "a passed visual check needs a note of what was looked at",
        "eine bestandene Sichtprüfung eine Notiz braucht, was angesehen wurde",
        "Please say what was looked at",
        "Bitte sage, was angesehen wurde",
    ),
}

QUESTIONS = {
    "ASK_SITE_ID": {
        "en": "Which site ID should the project use (lowercase letters, digits, '-' and '.', for example physio-wien)?",
        "de": "Welche Site-ID soll das Projekt verwenden (Kleinbuchstaben, Ziffern, '-' und '.', zum Beispiel physio-wien)?",
    },
    "ASK_DOMAIN": {
        "en": "Which domain should the site have (for example example.com)?",
        "de": "Welche Domain soll die Website haben (zum Beispiel example.com)?",
    },
    "ASK_TYPE": {
        "en": "Which --type? Supported: {types}.",
        "de": "Welcher --type? Unterstützt: {types}.",
    },
    "SITE_WHICH": {"en": "Which website do you mean?", "de": "Welche Website meinst du?"},
    "SITE_CONFIRM_LAST_STATUS": {
        "en": "{site} was used last in this conversation. Is that the website whose preview you want to see the state of?",
        "de": "{site} wurde in diesem Gespräch zuletzt verwendet. Willst du den Stand der Vorschau dieser Website sehen?",
    },
    "SITE_CONFIRM_LAST_STOP": {
        "en": "{site} was used last in this conversation. Is that the website whose preview should be stopped?",
        "de": "{site} wurde in diesem Gespräch zuletzt verwendet. Soll die Vorschau dieser Website beendet werden?",
    },
    "SITE_AMBIGUOUS": {
        "en": "{query} matches several websites. Which one do you mean?",
        "de": "{query} passt auf mehrere Websites. Welche meinst du?",
    },
}

# What was already changed, for failures where the answer is not "nothing". `unsure` comes from the managed layout.
CHANGED = {
    "unsure": {language: LAYOUT[language]["unsure"] for language in LAYOUT},
    "restored": {
        "en": "Every file was restored, so nothing was changed.",
        "de": "Alle Dateien wurden wiederhergestellt, es wurde also nichts geändert.",
    },
    "not_restored": {
        "en": "These could not be restored: {paths}.",
        "de": "Folgendes konnte nicht wiederhergestellt werden: {paths}.",
    },
    "registration_kept": {
        "en": "The written files and the entry in the website list stay.",
        "de": "Die geschriebenen Dateien und der Eintrag in der Website-Liste bleiben erhalten.",
    },
    "list_written": {
        "en": "The list of findings was updated; no website file was changed.",
        "de": "Die Liste der Befunde wurde aktualisiert; keine Website-Datei wurde geändert.",
    },
    "approved_written": {
        "en": "The approved changes were written to the website.",
        "de": "Die freigegebenen Änderungen wurden in die Website geschrieben.",
    },
    "newer_kept": {
        "en": "Nothing was written over it; the newer content and the backup in {path} are kept.",
        "de": "Es wurde nichts überschrieben; der neuere Inhalt und die Sicherung in {path} bleiben erhalten.",
    },
    "page_written": {
        "en": "The changes already written to {path} are kept.",
        "de": "Die schon in {path} geschriebenen Änderungen bleiben erhalten.",
    },
    "file_unchanged": {"en": "The file is unchanged.", "de": "Die Datei ist unverändert."},
    "not_started": {"en": "No server was started.", "de": "Es wurde kein Server gestartet."},
    "launch_written": {
        "en": "No server was started; only the preview entry in .claude/launch.json was written.",
        "de": "Es wurde kein Server gestartet; nur der Vorschau-Eintrag in .claude/launch.json wurde geschrieben.",
    },
    "still_running": {
        "en": "The server was started and is still running.",
        "de": "Der Server wurde gestartet und läuft noch.",
    },
    "started_ended": {
        "en": "A server was started and has been ended again; no process of this start remains.",
        "de": "Ein Server wurde gestartet und wieder beendet; von diesem Start läuft kein Prozess mehr.",
    },
    "started_open": {
        "en": "A server was started (process {pid}) and may still be running; what is needed to find it again was kept.",
        "de": "Ein Server wurde gestartet (Prozess {pid}) und läuft vielleicht noch; was zum Wiederfinden nötig ist, wurde aufbewahrt.",
    },
    "stop_sent": {
        "en": "A stop signal was sent; the server may still be running.",
        "de": "Ein Beenden-Signal wurde gesendet; der Server läuft vielleicht noch.",
    },
    "lockfile_written": {
        "en": "npm wrote package-lock.json; installed packages and build output may have been created.",
        "de": "npm hat package-lock.json geschrieben; installierte Pakete und Build-Ausgaben können entstanden sein.",
    },
    "files_changed_list": {
        "en": "The list of findings was updated; the changed files stay as they are.",
        "de": "Die Liste der Befunde wurde aktualisiert; die geänderten Dateien bleiben, wie sie sind.",
    },
    "approved_files_changed": {
        "en": "The approved changes were written to the website; the other changed files stay as they are.",
        "de": "Die freigegebenen Änderungen wurden in die Website geschrieben; die anderen geänderten Dateien bleiben, wie sie sind.",
    },
    "earlier_unknown": {
        "en": "This call changed nothing; whether the edit changed the page before is not known.",
        "de": "Dieser Aufruf hat nichts geändert; ob die Bearbeitung die Seite vorher geändert hat, ist nicht bekannt.",
    },
    "written": {
        "en": "These were already written: {paths}.",
        "de": "Folgendes wurde bereits geschrieben: {paths}.",
    },
    "site_files_kept": {
        "en": "No website file was changed; installed packages and build output may have been created.",
        "de": "Keine Website-Datei wurde geändert; installierte Pakete und Build-Ausgaben können entstanden sein.",
    },
}


# Words of the plugin itself (decisions, check names, points of the brief) that a message mentions: never the stored
# value or field name, always the wording of the language of the message. Raise sites pass `term(key)` or `terms(keys)`.
def _words(**entries):
    return {key.replace("__", "-"): {"en": en, "de": de} for key, (en, de) in entries.items()}


TERMS = _words(
    proposed=("only proposed", "nur vorgeschlagen"),
    approved=("approved", "freigegeben"),
    deferred=("deferred", "zurückgestellt"),
    wont__do=("rejected", "abgelehnt"),
    none=("none", "keine"),
    seo=("SEO check", "SEO-Prüfung"),
    a11y=("accessibility check", "Prüfung der Barrierefreiheit"),
    purpose=("purpose", "Zweck"),
    audience=("target audience", "Zielgruppe"),
    offer=("offer", "Angebot"),
    message=("core message", "Kernbotschaft"),
    visitor_action=("what visitors should do", "gewünschte Aktion der Besucher"),
    tone=("tone", "Tonfall"),
    site_language=("language of the website", "Sprache der Website"),
    design_direction=("design direction", "Gestaltungsrichtung"),
    palette=("the colour palette", "die Farbpalette"),
    materials=("materials", "Materialien"),
    notes=("notes", "Notizen"),
    price=("a price", "ein Preis"),
    percentage=("a percentage", "ein Prozentwert"),
    year=("a founding year", "ein Gründungsjahr"),
    count=("a count or duration", "eine Anzahl oder Dauer"),
    claim=("a qualification, award or guarantee", "eine Qualifikation, Auszeichnung oder Garantie"),
    phone=("a phone number", "eine Telefonnummer"),
)


class Term(str):
    """One word of TERMS, named by its key."""


class Terms(tuple):
    """Several words of TERMS, listed with commas."""


def term(key) -> Term:
    return Term(key)


def terms(keys) -> Terms:
    return Terms(keys)


# One point a person has to correct (brief, design variants), said in plain words. The text of a Point is the technical
# line kept as detail; the message takes the wording of `point` and its facts.
def _both(en, de):
    return {"en": en, "de": de}


POINTS = {
    "FORM": _both("the brief needs the expected form", "das Briefing braucht die erwartete Form"),
    "EXTRA": _both(
        "entries that do not belong in a brief need to be removed",
        "Einträge, die nicht ins Briefing gehören, müssen entfernt werden",
    ),
    "ENTRY": _both(
        "{label} needs a value and a state", "{label} braucht einen Wert und einen Stand"
    ),
    "STATE": _both(
        "{label} needs to be marked as confirmed, proposed or still open",
        "{label} muss als bestätigt, vorgeschlagen oder noch offen gekennzeichnet sein",
    ),
    "VALUE": _both("{label} needs a value", "{label} braucht einen Wert"),
    "LANGUAGE_CODE": _both(
        "the language of the website needs a short code such as de, en or pt-BR",
        "die Sprache der Website braucht ein Kürzel wie de, en oder pt-BR",
    ),
    "PALETTE_FORM": _both(
        "{where} needs a name, colours and a reason",
        "{where} braucht einen Namen, Farben und eine Begründung",
    ),
    "PALETTE_NAME": _both("{where} needs a name", "{where} braucht einen Namen"),
    "PALETTE_BASE": _both(
        "{where} needs at least a main and a background colour",
        "{where} braucht mindestens eine Haupt- und eine Hintergrundfarbe",
    ),
    "PALETTE_HEX": _both(
        "the colours of {where} need the form #rrggbb",
        "die Farben ({where}) brauchen die Form #rrggbb",
    ),
    "PALETTE_REASON": _both(
        "{where} needs a short reason", "{where} braucht eine kurze Begründung"
    ),
    "PROPOSAL": _both("colour proposal {number}", "Farbvorschlag {number}"),
    "VARIANT_SIZE": _both(
        "variant {variant} needs to be smaller", "Variante {variant} muss kleiner werden"
    ),
    "VARIANT_START": _both(
        "variant {variant} needs the declaration of an HTML page at its start",
        "Variante {variant} braucht am Anfang die Kennzeichnung als HTML-Seite",
    ),
    "VARIANT_FILLER": _both(
        "variant {variant} needs a real text instead of filler text",
        "Variante {variant} braucht echten Text statt Blindtext",
    ),
    "VARIANT_PROGRAM": _both(
        "variant {variant} must do without program code",
        "Variante {variant} muss ohne Programmcode auskommen",
    ),
    "VARIANT_EXTERNAL": _both(
        "variant {variant} must not load anything from outside",
        "Variante {variant} darf nichts von außen laden",
    ),
    "VARIANT_LANGUAGE": _both(
        "variant {variant} needs {language} as the language of its page",
        "Variante {variant} braucht {language} als Seitensprache",
    ),
    "VARIANT_COLOUR": _both(
        "variant {variant} needs to use the confirmed main colour {colour}",
        "Variante {variant} braucht die bestätigte Hauptfarbe {colour}",
    ),
    "VARIANT_UNMARKED": _both(
        "in variant {variant} {what} needs to be marked as an open fact ('{quote}')",
        "in Variante {variant} muss {what} als offene Angabe markiert sein ('{quote}')",
    ),
    "VARIANT_EMPTY_FACT": _both(
        "variant {variant} needs visible text in every place marked as an open fact",
        "Variante {variant} braucht an jeder als offene Angabe markierten Stelle sichtbaren Text",
    ),
    "VARIANT_HEADING": _both(
        "variant {variant} needs exactly one main heading",
        "Variante {variant} braucht genau eine Hauptüberschrift",
    ),
    "VARIANT_TEMPLATE": _both(
        "variant {variant} needs the template for pages of the kind {kind}",
        "die Variante {variant} braucht die Vorlage für Seiten der Art {kind}",
    ),
    "VARIANT_SAMPLE": _both(
        "variant {variant} needs a visible note that its texts are samples",
        "die Variante {variant} braucht einen sichtbaren Hinweis, dass ihre Texte Beispiele sind",
    ),
    "VARIANT_IMAGE": _both(
        "variant {variant} loads a picture that is not stored with it ({quote})",
        "die Variante {variant} lädt ein Bild, das nicht bei ihr liegt ({quote})",
    ),
    "VARIANT_DEMO": _both(
        "variant {variant} shows a generated picture without saying that it is a demo picture",
        "die Variante {variant} zeigt ein erzeugtes Bild, ohne zu sagen, dass es ein Demobild ist",
    ),
    "VARIANT_SAME": _both(
        "variants {first} and {second} need clearly different page structures",
        "die Varianten {first} und {second} brauchen deutlich verschiedene Seitenaufbauten",
    ),
}
SHOWN_POINTS = 3
MORE_POINTS = (
    _both("and 1 more point", "dazu 1 weiterer Punkt"),
    _both("and {n} more points", "dazu {n} weitere Punkte"),
)


class Point(str):
    def __new__(cls, text, point, **facts):
        self = super().__new__(cls, text)
        self.point, self.facts = point, facts
        return self


class Points(tuple):
    """Several points, listed in one sentence; only the first few are named, the others are counted."""


def _worded_point(point, language) -> str:
    return POINTS[point.point][language].format_map(_Facts(_worded(point.facts, language)))


def _worded_value(value, language):
    def word(key):
        return TERMS[key][language] if key in TERMS else key

    if isinstance(value, Term):
        return word(value)
    if isinstance(value, Terms):
        return ", ".join(map(word, value))
    if isinstance(value, Point):
        return _worded_point(value, language)
    if isinstance(value, Points):
        said = list(dict.fromkeys(_worded_point(point, language) for point in value))
        rest = len(said) - SHOWN_POINTS
        if rest > 0:
            said = said[:SHOWN_POINTS] + [MORE_POINTS[rest > 1][language].format(n=rest)]
        return "; ".join(said)
    return value


def _worded(facts, language) -> dict:
    language = pick_language(language)
    return {name: _worded_value(value, language) for name, value in facts.items()}


SUPPRESS = (
    argparse.SUPPRESS
)  # default of a subcommand's --language: it must not override the one given before the command


class _Facts(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def message(failure, language, plugin, skill) -> str:
    """The finished two-paragraph message of a failure, for a result field or a stream."""
    return render_failure(
        CATALOGUE, failure.code, language, plugin, skill, **_worded(failure.facts, language)
    )


def cause(failure, language, plugin=None) -> str:
    """Only the cause clause of a failure, for a result that lists several problems beside its message."""
    entry = CATALOGUE.get(failure.code, CATALOGUE["UNKNOWN"])
    return entry["cause"][pick_language(language)].format_map(
        _Facts(_worded(failure.facts, language), plugin=plugin or "")
    )


def question(code, language, facts) -> str:
    return QUESTIONS[code][pick_language(language)].format_map(_Facts(facts))


# The screen reader check runs only on request (R38): the hint every run without it carries.
SCREENREADER_HINT = {
    "en": "If you want me to check the screen reader, write /{plugin}:review {site} screenreader (in Codex: ${plugin}:review {site} screenreader). To listen yourself, open the page and press Cmd+F5 on a Mac or Ctrl+Windows+Enter on Windows; the same keys switch it off.",
    "de": "Soll ich das Vorleseprogramm pr\u00fcfen, schreib /{plugin}:review {site} screenreader (in Codex: ${plugin}:review {site} screenreader). Zum Selbstanh\u00f6ren \u00f6ffne die Seite und dr\u00fccke am Mac Cmd+F5, unter Windows Strg+Windows+Eingabe; dieselben Tasten schalten es wieder aus.",
}


def screenreader_hint(language, plugin, site) -> str:
    return SCREENREADER_HINT[pick_language(language)].format(plugin=plugin, site=site)


# What the browser checks of a run covered (R38), in the words of someone who is no technician (R41): written unchanged,
# so that nothing done is reported as left open and nothing unseen as fine.
BROWSER_SUMMARY = {
    "en": {
        "head": "**Looked at in the browser, in light and in dark**",
        "head_plain": "**Looked at in the browser**",
        "left": "you left this as it is",
        "none": "I could not look at your pages in the browser.",
        "home": "home page",
        "lost": "page \u201cNot found\u201d",
        "page": "page {url}",
        "light": "light",
        "dark": "dark",
        "good": {
            "contrast": "The text is easy to read",
            "keyboard": "The pages can be used without a mouse",
            "zoom": "The pages stay usable when enlarged a lot",
            "screenreader": "Buttons and links have names a reading program can say",
        },
        "bad": {
            "contrast": "Some text is hard to read",
            "keyboard": "Not everything works well without a mouse",
            "zoom": "Something breaks when the page is enlarged a lot",
            "screenreader": "A reading program cannot name everything",
        },
        "see": "see above",
        "unmeasured": "whether all text is easy to read (could not be measured on: {pages})",
        "what": {
            "contrast": "readability",
            "keyboard": "use without a mouse",
            "zoom": "enlarging",
            "screenreader": "reading program",
        },
        "only": "only {scheme} seen",
    },
    "de": {
        "head": "**Im Browser angesehen, hell und dunkel**",
        "head_plain": "**Im Browser angesehen**",
        "left": "das hast du so gelassen",
        "none": "Ich konnte deine Seiten nicht im Browser ansehen.",
        "home": "Startseite",
        "lost": "Seite \u201eNicht gefunden\u201c",
        "page": "Seite {url}",
        "light": "hell",
        "dark": "dunkel",
        "good": {
            "contrast": "Die Schrift ist gut lesbar",
            "keyboard": "Die Seiten lassen sich ohne Maus bedienen",
            "zoom": "Die Seiten bleiben auch stark vergr\u00f6\u00dfert benutzbar",
            "screenreader": "Kn\u00f6pfe und Links haben Namen, die ein Vorleseprogramm sagen kann",
        },
        "bad": {
            "contrast": "Manche Schrift ist schwer lesbar",
            "keyboard": "Ohne Maus klappt nicht alles",
            "zoom": "Stark vergr\u00f6\u00dfert passt etwas nicht",
            "screenreader": "Ein Vorleseprogramm kann nicht alles benennen",
        },
        "see": "siehe oben",
        "unmeasured": "ob jede Schrift gut lesbar ist (nicht messbar auf: {pages})",
        "what": {
            "contrast": "Lesbarkeit",
            "keyboard": "Bedienung ohne Maus",
            "zoom": "Vergr\u00f6\u00dfern",
            "screenreader": "Vorleseprogramm",
        },
        "only": "nur {scheme} gesehen",
    },
}


# The words of the page on which drafts are compared: (German, English).
COMPARISON = {
    "title": ("Entwurfsvergleich", "Comparing drafts"),
    "directions": ("Richtungen", "Directions"),
    "revision": ("Revision {n}", "Revision {n}"),
    "variant": ("Variante", "Variant"),
    "alone": ("Variante {n} einzeln", "Variant {n} alone"),
    "template": ("Vorlage", "Template"),
}


def page_name(language, url) -> str:
    t = BROWSER_SUMMARY[pick_language(language)]
    url = (
        url[: -len("index.html")] if url.endswith("/index.html") else url.removesuffix(".html")
    )  # the check scripts name files
    url = url.rstrip("/") or "/"
    return t["home"] if url == "/" else t["lost"] if url == "/404" else t["page"].format(url=url)


def browser_summary(language, checked, found, unmeasured, left=None, half=None) -> str:
    """What was looked at and how it went; "" when there is nothing to say but what stayed open (browser_unchecked)."""
    t = BROWSER_SUMMARY[pick_language(language)]

    def names(pages):
        return ", ".join(page_name(language, p) for p in pages)

    blind = list(dict.fromkeys(item.split(" ", 1)[0] for item in unmeasured))
    lines = []
    for check, pages in checked.items():
        if check == "contrast" and not found.get(
            check
        ):  # "easy to read" only where every text was measured
            pages = [page for page in pages if page not in blind]
        if pages:
            word = (
                f"{t['bad'][check]}, {t['see']}"
                if found.get(check)
                else f"{t['bad'][check]}, {t['left']}"
                if (left or {}).get(check)
                else t["good"][check]
            )
            lines.append(f"- {word} ({names(pages)}).")
    if not any(checked.values()):
        return (
            "" if any((half or {}).values()) else t["none"]
        )  # seen in one colour scheme only: named as unchecked
    head = t["head"] if checked.get("contrast") or checked.get("keyboard") else t["head_plain"]
    return "\n".join([head, *lines]) if lines else ""


def browser_unchecked(language, not_checked, half, unmeasured) -> list:
    """The points the report adds to what was not checked."""
    t = BROWSER_SUMMARY[pick_language(language)]
    points = []
    blind = list(dict.fromkeys(item.split(" ", 1)[0] for item in unmeasured))
    if blind:
        points.append(
            t["unmeasured"].format(pages=", ".join(page_name(language, p) for p in blind))
        )
    for check, pages in not_checked.items():
        if not pages:
            continue
        seen = half.get(check, {})
        where = ", ".join(
            page_name(language, p)
            + (f" ({t['only'].format(scheme=t[seen[p]])})" if p in seen else "")
            for p in pages
        )
        points.append(f"{t['what'][check]}: {where}")
    return points


def changed(key, language, **facts) -> str:
    """The sentence about what was already changed (fact `changed` of a failure)."""
    return CHANGED[key][pick_language(language)].format_map(_Facts(facts))


def run_command(skill, argv, plugin, configure, body, out, err, ask_type=None) -> int:
    """The command frame of every script: messages_base.run with this catalogue. `body(args, language, out)` returns the
    exit status (None = 0), so that a refusal result keeps its status. A question (`ask_type`) is printed as the `ask` JSON
    and ends with status 2. The fact `more` of a failure holds what the message cannot say (all further problems, the raw
    error text): it is put on `out` as `{"code", "detail"}` beside the message on `err`, and shown only when the person asks."""
    status = []

    def framed(args, language, stream):
        try:
            status.append(body(args, language, stream) or 0)
        except Exception as error:
            if ask_type is None or not isinstance(error, ask_type):
                if isinstance(error, Failure):
                    if error.facts.get("more"):
                        stream.write(
                            json.dumps(
                                {"code": error.code, "detail": error.facts["more"]},
                                indent=2,
                                ensure_ascii=False,
                            )
                            + "\n"
                        )
                    error.facts = _worded(
                        error.facts, language
                    )  # the managed frame renders these facts as they are
                raise
            stream.write(
                json.dumps(
                    {"ask": question(error.code, language, error.facts), "options": error.options},
                    indent=2,
                    ensure_ascii=False,
                )
                + "\n"
            )
            status.append(2)

    failed = messages_base.run(skill, argv, plugin, out, err, configure, framed, CATALOGUE)
    return failed or (status[0] if status else 0)
