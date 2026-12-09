---
name: design
description: Develop start page prototypes from a confirmed brief with the person until one is approved. The website itself is not changed.
allowed-tools:
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py" *)'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py")'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" *)'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py")'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/image_assets.py" *)'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/image_assets.py")'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py" *)'
---

# design (Website plugin)

> **Status (local development).** Prototypes only. This skill never writes into `sites/<id>/`; implementing the approved design is a separate step (see `start`, `references/entry.md`).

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
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py" [site] [--cwd <dir>] [--last <site-id>] [--root <dir>] --skill design --language <operator language>
```

Existence check: `test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py"`.

## Read first

`references/design.md`: prototype rules, where drafts live, open facts, the feedback loop, approval wording and staleness.
`references/rules.md`: the design rules every draft follows and how to look at it before the person does.
`references/images.md`: where pictures come from, asking before generating, putting them beside a draft.

## Call

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" directions-check --skill design --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" plan-set --file <plan.json> --statement "<the person's own words>" --skill design --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" colours-set --mode brief|free --statement "<the person's own words>" --skill design --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" direction-choose --choice "<the look in words>" --statement "<the person's own words>" [--palette <palette.json>] --skill design --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" knowledge-add | knowledge-remove --text "<the fact>" --statement "<the person's own words>" --skill design --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" status | design-new | design-register --revision <n> | design-feedback --text "<...>" --skill design --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/flow.py" design-approve --revision <n> --variant <V> --statement "<the person's own words>" --skill design --language <operator language>
```
(always with `--site <site>`; `--root <project>` when the working directory is not the project)

A stop of the helper (`state: stop`, or a message on stderr) carries the finished message: write it unchanged; `code` and `detail` are diagnosis (a rejected design names the points to fix in `detail`).

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/image_assets.py" generate --site <site> --name <label> --alt "<what it shows>" --description "<the picture>" --statement "<the person's own yes>" --skill design --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/image_assets.py" add --site <site> --file <path> --name <label> --alt "<what it shows>" [--origin ai] --skill design --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/image_assets.py" use --site <site> --image <file name> --into directions|<revision> --skill design --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/image_assets.py" list --site <site> --skill design --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/image_assets.py" font --site <site> --family "<font name>" --into directions|<revision> --skill design --language <operator language>
```

## Steps

1. `status`. It stops by itself without a confirmed brief or a complete website: write its message unchanged and stop. `page_changed` means the start page was changed after the approval or the building: no reason to stop, because this skill never writes the page; say it once, and before any new approval say that building also replaces those later changes. It reports `direction` and `knowledge`; whatever is in `knowledge` holds for every draft and is never asked again.
2. **Directions** (only while `direction` is empty, or when the person asks for new ones). Before drafting, ask these two things together and wait:
   - **Pages they like:** "Do you know pages you basically like?" Links or screenshots; no reason needed, and none is fine. Look at what they name (`references/design.md`, "Pages the person likes") and remember it with `knowledge-add`. Do not ask again when `knowledge` already names such pages.
   - **Colours,** when the brief has a palette: "Should the drafts keep the saved colours (<name them>), or choose freely what fits the topic?" Record the answer with `colours-set` (`brief` or `free`).
   Then `directions-check` creates the folder; write exactly three directions `A.html`, `B.html`, `C.html` into it, each the first screen and two further sections of the start page, clearly different in type, colour use, layout, patterns and image style, each with its own hero picture, from the library where one fits (`references/images.md`; ask once for all new ones before generating). With pages they like, two directions take their qualities and one stays free. With `free` colours each direction has its own fitting palette. Check again with `directions-check`, look at them (`references/rules.md`), show the comparison page and ask which one they want; mixing is fine ("layout of A, type of C"). Save the answer with `direction-choose`: describe type, colours, layout and image style, so that it is understood without the drafts. After `free` colours pass the chosen ones with `--palette` (a JSON file `{"name", "colors": {"primary", "background", ...}, "rationale"}`); they become the confirmed palette of the brief, which you say.
3. **Pages** (while `plan` is empty, or when the person wants other pages). Recommend one of the three structures with a short reason and the list of pages (`references/design.md`, "Structure and pages"), let the person change it, and save what they agree to with `plan-set` (a JSON file `{"structure": "onepage|hybrid|multipage", "pages": [{"path": "/", "title": "…", "template": "start"}, …]}`).
4. **Work it out.** `design-new` (creates or resumes the next revision folder and returns its path, the chosen direction and the knowledge, for a new one also the website language and the palette; on resuming take those from the brief). Write **one** strong variant `A.html` (the start page) in that direction and for every entry of `templates` the file `A.<template>.html`, showing one real example page of that kind; all share header, navigation, footer, colours and fonts and link to each other with relative links, built this way with the pictures it needs (`references/images.md`); more variants only when the person asks, then clearly different. Look at it and improve it as `references/rules.md` says, then `design-register --revision <n>`; fix what it reports and register again.
5. Show the comparison page (`index.html` of the revision folder; give the person an address they can really open, as the reference says: never only a relative path) and ask whether to build it or what to change.
6. Record the person's feedback with `design-feedback`. A preference such as "B is nicer" is feedback, not an approval. When a change may reflect something that is generally true ("without 'My team'"), ask whether that holds generally ("do you have no team?"); only after a yes `knowledge-add` with the fact and their words. `knowledge-remove` when they take it back. Make the next revision (`design-new`, new files, `design-register`) and show it again. Repeat.
7. When the person approves one concrete layout of the **shown revision** ("Yes, revision 2, variant A, build it"), `design-approve --revision --variant --statement` with their words. Name revision and variant in your question so the answer can refer to them, and say that building it rewrites the start page and every page of the page plan, and the layouts and styles they use, while existing content is carried over and the originals are kept. The approval covers all templates of that variant.
8. After the approval the `implement` skill builds the approved pages without asking the same question again.

## Failures and stops

Read and follow `../_shared/flows/failure.md` (Codex: the same call with the absolute script path). Without a message from a script:

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py" --skill design --message-language <operator language>
```
