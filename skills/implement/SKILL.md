---
name: implement
description: Transfer an approved design into the real website, with all pages of the page plan, keeping the content that is already there. Needs an approval from design. Nothing is published.
allowed-tools:
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py" *)'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py")'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" *)'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py")'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py" *)'
---

# implement (Website plugin)

> **Status (local development).** Builds the approved design into one site. **Not available:** blog, forms, publishing, a design that was not approved.

> **Script location (binding).** The shared helper is `../_shared/scripts/flow.py` next to the **actually loaded** `SKILL.md`. Run it with the **website project** as working directory or `--root`; the plugin folder is read-only.
>
> - **Claude:** the host replaces `${CLAUDE_SKILL_DIR}` with the folder of this `SKILL.md`; use it in double quotes.
> - **Codex:** use the path of the loaded `SKILL.md` that the host gave you and form the absolute path `<folder of that SKILL.md>/../_shared/scripts/flow.py`. Do **not** run `${CLAUDE_SKILL_DIR}` as a shell variable.
> - **No path, no run:** if the path of the loaded `SKILL.md` is not available, stop and say so.
> - **Form of the call:** `python3 -B` with the script path as **one** quoted argument. Check first that the script exists (`test -f "<script path>"`).

## Operator language (first)

Before any question or action, read and follow `../_shared/references/operator-language.md`, then `../_shared/references/style.md`. The language of the **website** is a different setting (brief field `site_language`) and is never derived from the operator language.

## Gate

Before any other step, read and follow `../_shared/flows/gate.md` (Codex: the same call with the absolute script path):

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py" [site] [--cwd <dir>] [--last <site-id>] [--root <dir>] --skill implement --language <operator language>
```

Existence check: `test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py"`.

## Read first

`references/implement.md`: what may be written, how existing content is carried over and how the prototype becomes the website.

## Call

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" status | implement-preflight | implement-start [--accept-current-page] | implement-check | implement-finish --skill implement --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" implement-apply --staged <folder> --skill implement --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" record-checks --visual passed|failed|open --visual-note "<what was looked at>" --skill implement --language <operator language>
```
(always with `--site <site>`; `--root <project>` when the working directory is not the project)

A stop of the helper carries the finished message: write it unchanged; `code` and `detail` are diagnosis.

## Steps

1. `status`. Without a valid approval say that a design has to be approved first (`design`) and stop. `done` -> say so.
2. The approval is the order to build; do not ask for it again. `implement-start` first checks, without writing, that `npm`, the `build` and `check` commands, the installed packages and the lockfile exist (`implement-apply` does the same): if something is missing the helper stops with the finished message; write it unchanged, nothing was changed and nothing is installed. Then it copies the pictures and fonts, and returns the approved pages (`variant_file`, `templates`), the page plan, and the files that exist (`existing`). A stop because something changed: show the person what differs and continue with `--accept-current-page` only after they say the approved design may replace it.
3. Read **all** existing pages, layouts and styles first. Prepare the new files in an empty folder outside the website, under their paths in the site, as `references/implement.md` says.
4. Where existing content has no place in the new design, ask before leaving it out.
5. `implement-apply --staged <folder>`: writes all or nothing and keeps the originals. Always stage the start page too, even when its own text stays as it is (for example when only a shared layout changes); without it `implement-finish` does not record the build.
6. `implement-check`. Fix what fails, apply again and check again; after two failed repairs stop and report.
7. `implement-finish`, then look at every page of the plan with the `preview` skill and a browser at desktop and phone width, using `../design/resources/layout-check.js` as `design` does. `record-checks` with `passed` only for what was really looked at.
8. Report `not_kept_in_step` if `implement-apply` listed files (the language or sitemap could not be adjusted). Report the pages written, where the originals are kept, which open facts and sample texts are still on the pages.

## Failures and stops

Read and follow `../_shared/flows/failure.md` (Codex: the same call with the absolute script path). Without a message from a script:

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py" --skill implement --message-language <operator language>
```
