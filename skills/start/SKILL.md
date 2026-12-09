---
name: start
description: Guided start for a static website: says where the website project stands and leads to the next step. Use when the person wants a website made or asks where it stands, for example "create a website for demo-a.com for a physiotherapist in Vienna". Publishing is not available.
allowed-tools:
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" *)'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py")'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py" *)'
---

# start (Website plugin)

> **Status (local development).** This is the central entry. It decides nothing about the content and starts no step by itself that the order does not cover. **Not available (do not offer, do not work around):** blog, forms, publishing/deployment. Whether a host starts this skill from a plain word or sentence depends on the host and is not proven here; the explicit invocation by skill name is the reliable way (see `references/entry.md`).

> **Script location (binding).** The shared helper is `../_shared/scripts/flow.py` next to the **actually loaded** `SKILL.md` (one level up, folder `_shared/scripts`). Run it with the **website project** as working directory or `--root`. State lives only in that project (`.project/sites/<site-id>/`); the plugin folder is read-only.
>
> - **Claude:** the host replaces `${CLAUDE_SKILL_DIR}` with the folder of this `SKILL.md`; use it in double quotes.
> - **Codex:** use the path of the loaded `SKILL.md` that the host gave you and form the absolute path `<folder of that SKILL.md>/../_shared/scripts/flow.py`. Do **not** run `${CLAUDE_SKILL_DIR}` as a shell variable.
> - **No path, no run:** if the path of the loaded `SKILL.md` is not available, stop and say so. Do not search caches or plugin folders, never copy scripts into the website project.
> - **Form of the call:** `python3 -B` with the script path as **one** quoted argument, no `PYTHONPATH`. Check first that the script exists (`test -f "<script path>"`).

## Operator language (first)

Before any question or action, read and follow `../_shared/references/operator-language.md`, then `../_shared/references/style.md`. The language of the **website** is a different setting (brief field `site_language`) and is never derived from the operator language.

## Read first

1. `references/entry.md`: the exact order of the guided flow, the state values, how information from the first request is carried over, what each state means, and what the entry may and may not do.
2. `../_shared/references/interfaces.md`: rules shared by all Website skills.

## Call

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" status [--site <site>] [--root <project>] --skill start --language <operator language>
```

`status` writes nothing. Run it first, on every call, also for a bare "status" request. Never treat an existing, unknown or contradictory project as an empty one: only `setup.state` = `missing` means "nothing there yet".

A stop of the helper (`state: stop`, or a message on stderr) and a `status` result with a field `message` carry the finished message: write it unchanged; `code`, `detail` and `problems` are diagnosis (a rejected design names the points to fix in `detail`).

## Steps

1. Operator language (above). Then determine the **explicitly selected** website project (the working directory or the folder the person named) and, if there are several sites, which one (ask once).
2. Run `status`. Read `setup.state`, `brief.state`, `design.state`, `implementation.state`, `checks`, `stale`, `problems` and `next_step`.
3. Say in one or two sentences where the project stands and which step comes next. Then do that step yourself, following the skill named by `next_step`:
   - `setup` -> the `setup` skill (site ID from the order; `--domain` only if the person stated a real domain);
   - `resolve-setup` -> write the field `message` unchanged; change nothing;
   - `brief` -> the `brief` skill; `design`, `design-choose`, `design-revise` -> the `design` skill;
   - `implement` -> the `implement` skill (`references/entry.md`, "Implementing the approved design");
   - `checks` -> run/record the checks as described there; `done` -> report what was finished and what is open;
   - `resolve-implementation-conflict`, `resolve-user-change`, `report-damaged-state` -> write the field `message` unchanged and change nothing.
4. Carry over what the first request already said (site name or domain, business type, place, language). Do not ask for it again. A domain stated by the person goes to `setup --domain`; if none was stated, none is invented.
5. After each answer or completed step run `status` again and continue at the next step. A repeated call continues where the state says; it never recreates a project, forgets a decision or repeats a finished step.
6. Ask only for information or a decision that is really missing (one short question, with a concrete suggestion).

## Failures and stops

Read and follow `../_shared/flows/failure.md` (Codex: the same call with the absolute script path). Without a message from a script:

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py" --skill start --message-language <operator language>
```
