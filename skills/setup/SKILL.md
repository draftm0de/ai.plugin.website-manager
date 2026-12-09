---
name: setup
description: Set up the folder of a static Astro website in the website project (new or existing, one folder per site under sites) and keep that setup checked. Updating existing sites is not available.
allowed-tools:
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/scripts/site_setup.py" *)'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/scripts/site_setup.py")'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py" *)'
---

# setup (Website plugin)

> **Status (local development).** Implemented: `complete`, `create` (type `astro-static`), `adopt`, `plan create|adopt`, `set-domain`, `verify`, with ownership hashes, rollback and real install/build/check exit codes. **Not available (do not offer, do not work around):** `update`, `--add-missing`, `--regenerate`, `--adopt-edits`, `plan` without naming the operation, workflow-call generation, deployment, publishing. `astro-static` is the only supported site type: the Docker/Caddy type `astro` and its options (`--serve`, `--network`, `--host`, `--email`, `--legacy-docker`) are refused, never translated.

> **Script location (binding).** The script is `scripts/site_setup.py` next to the **actually loaded** `SKILL.md`. Run it with the **website project** as working directory (or `--root`). Site configuration (`.project/`, `sites/`) always comes from that project; the skill's templates and the shared schema stay inside the plugin and are never written to.
>
> - **Claude:** the host replaces `${CLAUDE_SKILL_DIR}` with the folder of this `SKILL.md`; the commands below use it in double quotes.
> - **Codex:** use the path of the loaded `SKILL.md` that the host gave you and form the absolute script path `<folder of that SKILL.md>/scripts/site_setup.py`. Do **not** run `${CLAUDE_SKILL_DIR}` as a shell variable; do not rely on a Claude placeholder.
> - **No path, no run:** if the path of the loaded `SKILL.md` is not available, stop and say so. Do not search caches or plugin folders, do not guess a replacement path, never copy scripts into the website project.
> - **Form of the call:** `python3 -B` with the script path as **one** quoted argument (the path may contain spaces), no `PYTHONPATH`. Before the first call check that the script exists (`test -f "<script path>"`); if it is missing or outdated, stop (see "Failures and stops").

## Operator language (first)

Before any question or action, read and follow `../_shared/references/operator-language.md`, then `../_shared/references/style.md`.

## Read first

Before the first call read, relative to the folder of this loaded `SKILL.md`:

1. `references/setup.md`: the full behaviour of the commands (states, exit codes, manifest fields, port rule, schema copy, ownership record). Report only what it and the command output say.
2. `../_shared/references/interfaces.md`: rules shared by all Website skills (exit codes, evidence, secrets, protected files, write inventory).

If one of these files cannot be read, say so and do not reconstruct its content from memory or search other folders; the command output stays authoritative for the result.

## Call

```
python3 -B "${CLAUDE_SKILL_DIR}/scripts/site_setup.py" complete [--root R] [--json] --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/scripts/site_setup.py" create <site-id> --type astro-static [--domain D] [--path sites] [--title T] [--alias A]... [--port N] [--environment E] [--root R] [--json] [--build] --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/scripts/site_setup.py" adopt <site-id> [same options]
python3 -B "${CLAUDE_SKILL_DIR}/scripts/site_setup.py" plan create|adopt <site-id> [same options]
python3 -B "${CLAUDE_SKILL_DIR}/scripts/site_setup.py" set-domain <site-id> <domain> [--plan] [--root R] [--json] --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/scripts/site_setup.py" verify <site-id> [--root R] [--json] --language <operator language>
```

Existence check before the first call: `test -f "${CLAUDE_SKILL_DIR}/scripts/site_setup.py"` (Codex: the same check with the absolute script path).

## Site ID and domain (manifest version 2)

The positional argument is the **site ID**: a short internal lowercase name (letters, digits, `-`, `.`), also the folder name; it need not be a domain. Pass `--domain` **only** when the person stated a real domain; never invent or guess one, never use a placeholder domain and never derive it from the site ID. Without a domain the site is built for local work with no public addresses. A domain decided later: `set-domain <site-id> <domain>` (`--plan` first if unsure); it keeps ID, folder, port and assignments and fills in only the address line of the two address files, also when the site was adapted since; it refuses (conflict, nothing written) when that line cannot be found unambiguously. Only manifest version 2 is accepted. A contradiction between the manifest `domain` and the site configuration stops the run and is reported, never repaired.

## Installation (ask first)

`verify` and `--build` run the install the site declares (`npm install`): packages are downloaded, `node_modules/` is written and `package-lock.json` may be created or changed. Run them without a further question only when the order names the installation (for example "install", "installiere", "with its dependencies" or `--build` typed by the person). "Check the site", "prüf die Site" or `verify` alone does not name it: say that packages would be installed and `package-lock.json` may change, and wait for an explicit yes. Never add `--build` on your own. A yes covers the repeat of the same check after a repair.

## Steps

0. **Every call except a plan starts with `complete`**, also a bare one and before any other operation. A call that only plans (`plan create|adopt`, `set-domain ... --plan`) runs no `complete`, because a plan writes nothing; run it before a real command that follows. It creates what is missing of the plugin's own files in a set-up project (the schema copy, each website's empty `.project/sites/<site-id>/optimize.json`), never overwrites, touches no website file and installs nothing, so it needs no question. `completed`: say in plain words that missing project records were added. `unchanged`: nothing was missing. A refusal: write its message unchanged and stop. A bare call then says which websites there are and asks what to do next.
1. Name the operation and the site. If the person is unsure what would change, run `plan create|adopt <site-id> ...` first: it writes, installs and builds nothing and lists the operation, changes, findings and conflicts (it does not promise that a later write or build succeeds).
2. Run the real command. Exit codes: `0` ok (`completed`, `created`, `adopted`, `verified`, `updated`, `unchanged`, `planned`), `2` input missing (`needs-input`: ask exactly the question in `ask`, then run again), `1` refused or failed (states `conflict`, `invalid`, `failed-rolled-back`, `failed-partial`, `failed-build`, `failed-check`, `not-available`). A refusal carries the finished message (field `message` with `--json`, else on stderr): write it unchanged; the other lines are the report and a diagnosis. Never work around a refusal.
3. Say what changed in plain words, including that the project's own records outside the website folder changed too; file names only when the person asks. Report the state and, with `--build`, the three real exit codes (install, build, check; `not run` means not run, never passed). A new or changed list of installed packages belongs to the project: tell the person to look at it; no commit required for local work.
4. After `failed-build`/`failed-check` the files and the registration stay. The person (or a separately ordered edit) repairs the file; then run `verify <site-id>` (see "Installation"). Do **not** repeat `create` (it reports a conflict for a repaired generated file) and never regenerate or revert a repaired file. `verify` keeps modified generated files (`modified (kept)`).
5. Do not commit or push; that needs the owner's go-ahead.

## What the commands do

- **complete**: for a project that is set up; creates only missing plugin files, see step 0.
- **create**: needs an absent or empty `sites/<site-id>/`; writes the static template (no Dockerfile, compose, Caddy or workflow file), registers the component, writes the project's schema copy when absent, `.tmp/` with its `.gitignore` entry and the ownership record `.project/specs/website.managed.json` (hashes of the written files). No Git program, repository, commit or remote needed. The selected project folder is the root; never require or suggest `git init` for local work. Everything is written through temporary names; a failure before the build restores every file and the registration (`failed-rolled-back`, or `failed-partial` with the exact remainder).
- **manifest of a new site** (`.project/specs/website.json`, created when absent, otherwise only extended by the new entry; existing entries are never rewritten): `$schema` `./website.schema.json`, `version` 2, and one component with `name` = the site ID, `domain` only when `--domain` is given, `path` = `<sites folder>/<site-id>` (`--path` names the sites folder, default `sites`; it is not the site path itself), `type` `astro-static`, `title` = `--title` or the site ID, `aliases` = the given `--alias` values or `[]`, `port` = `--port` or automatic, `environment` only when given. Automatic port: 4321 in an empty project, otherwise the highest effective port in use plus one (a site without explicit port counts with its derived port, 4321 + position); a collision is refused and an automatic port that would leave 1024-65535 stops with the request to pass `--port`.
- **adopt**: registers an existing static folder and changes no file inside it. Blocking findings stop before any change (no/invalid `package.json`, no `build` script, build output not git-ignored, folder missing or behind a symlink); warnings are listed and not repaired (no lockfile, no `check` script, missing rules/audit scripts, adapter/server output, Docker/Caddy files of an old architecture that are kept as they are and not carried over). With `--build` the declared install/build/check run.
- **identical repetition** (same effective options, unmodified generated files): `unchanged`, nothing written. Differences on a registered site or a modified/missing generated file are a `conflict`; `update` is not available.
- **verify**: install, build and check of a registered static site's current content; regenerates and overwrites no site source file; its npm side effects are `node_modules/`, `dist/`, `.astro/` and possibly `package-lock.json`.
- **Schema copy** `.project/specs/website.schema.json`: created when absent, kept when equal to the plugin schema, replaced only when setup recorded it and nobody modified it. Every other existing copy (foreign, older without a record, modified) is a `conflict` with the hash comparison; nothing is overwritten as a shortcut. A manifest that still holds the removed type `astro` (or the removed `serve`, `registry`, `retention` fields) is invalid.
## What a new static site contains

The quality block of the reference template: binding rules (`rules/accessibility.md`, `rules/seo.md`), audit scripts (`scripts/seo-check.mjs`, `scripts/a11y-check.mjs`, run by `npm run check`), the CSS foundation with `STYLEGUIDE.md`, `theme.css`, `site.css`, a generic `BaseLayout`, sitemap, `robots.txt`, a 404 page, favicon and a placeholder share image (`public/assets/og-default.png`, replace it). The static type has no serving files.

## Scratch folder

`.tmp/` in the repository root is created by `setup` and git-ignored on demand; it is the project's scratch folder and is never committed. It does not hold the process state of `preview` or the backups of `edit`: those live outside the website repository (see `references/setup.md`).

## Rules

- Scripts contain logic only; all file content lives in the skill's `templates/` folder. The only type in `templates/types.json` is `astro-static` (one complete template folder `templates/astro-static/`).
- Do not create or edit generated files by hand to get around a refusal. Do not add form functions.

## Failures and stops

Read and follow `../_shared/flows/failure.md` (Codex: the same call with the absolute script path). Without a message from a script:

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py" --skill setup --message-language <operator language>
```
