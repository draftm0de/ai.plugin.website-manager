# Compatibility fixture / Kompatibilitäts-Fixture

`website-project/` is a fictional website project written by the plugin code at commit
`45964a48caa049b40f330587de1fc89d947a42f2` (generated 2026-11-27, Python 3.15). Later code must read it unchanged:
`tests/integration/project_layout/test_stored_project.py`. **Do not regenerate or edit it** to make later code pass;
`website-project.sha256` records every file.

`website-project/` ist ein fiktives Websiteprojekt, erzeugt mit dem Code des genannten Commits. Späterer Code muss es
unverändert lesen. Nicht neu erzeugen oder anpassen, damit neuer Code besteht.

## Changed with the format (R36, optimize format version 2)

The confirmed change of the project data format made two parts of the stored project unreadable on purpose. The folder
`.project/website/` was renamed to `.project/sites/` (its files are byte-identical), and the work list and run report
under `.project/reports/` were replaced by `.project/sites/atelier-beispiel/optimize.json`, converted once from the
stored work list with the same findings and decisions. That one file was therefore not written by the commit above.

With R42 the design revisions moved on purpose from `.project/sites/atelier-beispiel/design/` to
`.drafts/atelier-beispiel/designs/`; the files are byte-identical.

The operator language moved on purpose from `.project/operator.json` to `.plugins/operator.json`; the file is
byte-identical. The old place is not read any more.

## How it was produced

Only the plugin's own command lines, in an isolated temporary folder with its own `HOME`, `TMPDIR` and
`WEBSITE_MANAGER_STATE_DIR`. `npm` was a fake shell script (no real npm, no network): `install` wrote a stub
`package-lock.json` and `node_modules/`, `run build` a stub `dist/`, `run seo:check` printed two warnings
(short description, short title) and `run a11y:check` one error (vague link text). The two design variants were
written by hand into the revision folder created by `design-new`, as the `design` skill does.

Site ID `atelier-beispiel`, domain `atelier-beispiel.example`; operator language `de`.

1. `operator_language.py --set de`
2. `site_setup.py create atelier-beispiel --type astro-static --domain atelier-beispiel.example --title "Atelier Beispiel" --alias atelier`
3. `site_setup.py verify atelier-beispiel`
4. `flow.py brief-save`, `brief-confirm`, `design-new`, `design-register` (revision 1, variants A and B),
   `design-feedback`, `design-approve` (variant B)
5. `audit.py audit --editorial …` (findings SEO-001, SEO-002, A11Y-001, ED-001; result `errors`), `propose` (SEO-001),
   `decide`: SEO-001 `approved`, SEO-002 `wont-do`, ED-001 `deferred`; A11Y-001 stays `proposed`

Left out of the copy: `node_modules/`, `dist/` and the empty `.tmp/` (ignored local output).
`sites/atelier-beispiel/CLAUDE.md` is part of the generated site, not an instruction for this repository.

## Not covered by this fixture

An implemented design (`implementation` and `checks` in `flow.json` are `null`), an `edit` session, a site without a
domain, an adopted site, several sites, several brief or design revisions, and
`.claude/launch.json` from `preview`.
