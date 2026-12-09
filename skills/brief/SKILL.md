---
name: brief
description: Work out the content direction (brief) of a static website with the person, before any design is made.
allowed-tools:
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py" *)'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py")'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" *)'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py")'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py" *)'
---

# brief (Website plugin)

> **Status (local development).** Works on the brief of an already set-up site only. Makes no design, writes no site file.

> **Script location (binding).** The shared helper is `../_shared/scripts/flow.py` next to the **actually loaded** `SKILL.md` (one level up, folder `_shared/scripts`). Run it with the **website project** as working directory or `--root`. State lives only in that project (`.project/sites/<site-id>/`); the plugin folder is read-only.
>
> - **Claude:** the host replaces `${CLAUDE_SKILL_DIR}` with the folder of this `SKILL.md`; use it in double quotes.
> - **Codex:** use the path of the loaded `SKILL.md` that the host gave you and form the absolute path `<folder of that SKILL.md>/../_shared/scripts/flow.py`. Do **not** run `${CLAUDE_SKILL_DIR}` as a shell variable.
> - **No path, no run:** if the path of the loaded `SKILL.md` is not available, stop and say so. Do not search caches or plugin folders, never copy scripts into the website project.
> - **Form of the call:** `python3 -B` with the script path as **one** quoted argument, no `PYTHONPATH`. Check first that the script exists (`test -f "<script path>"`).

## Operator language (first)

Before any question or action, read and follow `../_shared/references/operator-language.md`, then `../_shared/references/style.md`. The language of the **website** is a different setting (brief field `site_language`) and is never derived from the operator language.

## Gate

Before any other step, read and follow `../_shared/flows/gate.md` (Codex: the same call with the absolute script path):

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py" [site] [--cwd <dir>] [--last <site-id>] [--root <dir>] --skill brief --language <operator language>
```

Existence check: `test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py"`.

## Read first

`references/brief.md`: the brief format, field statuses, how to ask, palette proposals, confirmation and what a change does to later results.

## Call

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" status [--site <site>] [--root <project>] --skill brief --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" brief-save    --site <site> --file <brief.json> [--root <project>] --skill brief --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" brief-confirm --site <site> --statement "<the person's own words>" [--root <project>] --skill brief --language <operator language>
```

A stop of the helper (`state: stop`, or a message on stderr) carries the finished message: write it unchanged; `code` and `detail` are diagnosis (a rejected design names the points to fix in `detail`).

## Steps

1. Run `status`. It stops by itself when the website cannot be briefed yet: write its message unchanged and stop.
2. Collect what is already known (the first request, an earlier brief revision in `.project/sites/<site>/brief.json`). Never ask again for it.
3. Ask short, bundled questions with a concrete proposal for each open topic; at most four questions at a time. Mark each field `confirmed` (the person said or accepted it), `proposed` (your suggestion, not yet accepted) or `open`.
4. Propose two or three colour palettes with a one-sentence reason each (`palette_proposals`); the chosen palette goes into `fields.palette`.
5. Write the brief to a scratch file (not into the site) and `brief-save` it after every round. Show the person a short summary that separates confirmed, proposed and open items.
6. When all required fields are `confirmed`, ask the person to confirm the whole brief ("Shall I make design variants from this?"). Only their explicit yes counts; then `brief-confirm --statement` with their words. A later `brief-save` makes the confirmation obsolete and marks dependent design results stale (nothing is deleted).

## Failures and stops

Read and follow `../_shared/flows/failure.md` (Codex: the same call with the absolute script path). Without a message from a script:

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py" --skill brief --message-language <operator language>
```
