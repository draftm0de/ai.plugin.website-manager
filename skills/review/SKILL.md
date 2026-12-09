---
name: review
description: Review one website: search visibility (SEO), accessibility, texts, missing details and what it stores or loads from others; only approved proposals change the site. Use for questions about checking a website, SEO, meta tags, sitemap, social cards or accessibility. GEO is not available.
allowed-tools:
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py" *)'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py")'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/which_site.py" *)'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/scripts/audit.py" *)'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../preview/scripts/control.py" *)'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/../preview/scripts/control.py")'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/which_site.py")'
  - 'Bash(test -f "${CLAUDE_SKILL_DIR}/scripts/audit.py")'
  - 'Bash(python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py" *)'
---

# review (Website plugin)

> **Status (local development).** Available: audit with one work list per site, accessibility checks in the host's browser (contrast, keyboard, 200 % zoom; the screen reader check on request), decisions, bounded `apply` of approved mechanical proposals with an automatic recheck, and the site resolver. **Not available (do not offer, do not work around):** GEO, Lighthouse, link-graph checks, an isolated dependency copy with `npm ci`. This skill never installs dependencies, not even for `apply`.

> **Script location (binding).** The scripts are `scripts/audit.py` next to the **actually loaded** `SKILL.md` and the shared resolver `../_shared/scripts/which_site.py` (relative to the folder of that `SKILL.md`). Run them with the **website project** as working directory (or `--root`). Site configuration (`.project/`, `sites/`) and content always come from that project; the plugin folder is read-only and holds no state. The manifest `.project/specs/website.json` is validated against the plugin's own schema before anything is built or written; an invalid manifest stops the skill with a diagnosis.
>
> - **Claude:** the host replaces `${CLAUDE_SKILL_DIR}` with the folder of this `SKILL.md`; the commands below use it in double quotes. The `allowed-tools` pre-approvals above are Claude-specific and exactly the call patterns of this text; they are a convenience, not a requirement.
> - **Codex:** use the path of the loaded `SKILL.md` that the host gave you and form the absolute script paths `<folder of that SKILL.md>/scripts/audit.py` and `<folder of that SKILL.md>/../_shared/scripts/which_site.py`. Do **not** run `${CLAUDE_SKILL_DIR}` as a shell variable; do not rely on a Claude placeholder or on `allowed-tools`.
> - **No path, no run:** if the path of the loaded `SKILL.md` is not available, stop and say so. Do not search caches or plugin folders, do not guess a replacement path, never copy scripts into the website project.
> - **Form of the call:** `python3 -B` with each script path as **one** quoted argument (the path may contain spaces), no `PYTHONPATH`. Before the first call check that both scripts exist (`test -f "<script path>"`); if one is missing or outdated, stop (see "Failures and stops").

## Operator language (first)

Before any question or action, read and follow `../_shared/references/operator-language.md`, then `../_shared/references/style.md`.

## Gate

Before any other step, read and follow `../_shared/flows/gate.md` (Codex: the same call with the absolute script path):

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py" [site] [--cwd <dir>] [--last <site-id>] [--root <dir>] --skill review --language <operator language>
```

Existence check: `test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/gate.py"`.

## Read first

Before the first call read, relative to the folder of this loaded `SKILL.md`:

1. `references/review.md`: the full behaviour (modes, result states, finding classes, decisions, apply, reports, work list, errors, limits). Report only what it and the command output say.
2. `../_shared/references/interfaces.md`: rules shared by all Website skills (site selection, exit codes, evidence, secrets, manifest contract, write inventory).

If one of these files cannot be read, say so and do not reconstruct its content from memory or search other folders; the command output stays authoritative.

## Call

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/which_site.py" [site] [--cwd <dir>] [--last <site-id>] [--root <dir>] --require-rules --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/scripts/audit.py" <audit|show> [--site <name>] [--editorial <file>] [--applied <ID> ...] [--cwd <dir>] [--last <site-id>] [--root <dir>] --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/scripts/audit.py" propose --proposals <file> [--site <name>] [--root <dir>] --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/scripts/audit.py" decide <ID> [<ID> ...] --status <proposed|approved|deferred|wont-do> [--reason "<text>"] [--change] [--site <name>] [--root <dir>] --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/scripts/audit.py" apply <ID> [<ID> ...] [--site <name>] [--root <dir>] --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/scripts/audit.py" browser --results <file> [--site <name>] [--root <dir>] --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/scripts/audit.py" report --run <file> [--run <file> ...] [--browser-run <file>] [--site <name>] [--root <dir>] --language <operator language>
python3 -B "${CLAUDE_SKILL_DIR}/../preview/scripts/control.py" <start|status> [site] [--page /] [--root <dir>] --language <operator language>
```

Existence check before the first call: `test -f "${CLAUDE_SKILL_DIR}/../_shared/scripts/which_site.py"` and `test -f "${CLAUDE_SKILL_DIR}/scripts/audit.py"` (Codex: the same checks with the absolute script paths).

Works on one site of `.project/specs/website.json`. Brand rules (tone, colors, images) are in `.project/brand/`: read them before you write any proposed text. The web rules belong to the site: `<site>/rules/seo.md` and `<site>/rules/accessibility.md` (both binding).

## What the default call does

A bare "review" is **audit, write proposals, reconcile the work list. No repair.** An audit never edits site content, never installs dependencies, never commits. It writes only one file:

- `.project/sites/<site>/optimize.json`: the **one work list** of the site. It holds only what is not done, each finding with its status and the date it was first recorded. It is replaced on every run and must not be edited by hand (a hand edit makes the next run stop). No run report and no history are stored.

Finding statuses are exactly `proposed`, `approved`, `deferred`, `wont-do`. A finding that a complete check no longer reports is removed from the file; if the problem returns it is a new finding. Audit and decision never authorise `apply`.

**Speaking with the person (R41):** every step list entry and command description the host shows is in the operator language and everyday words. IDs, file names, commands and technical values are for you. Say where something is by the page a visitor sees and what changes by the words that change. Write the `title`, `summary` and `proposed` of a proposal or editorial suggestion in plain words, because the report shows them as they are.

## Steps

Every stop of a script (stderr) and every `incomplete` or `readonly-violated` result (`message`) carries the finished message: write it unchanged; `detail`, reasons and codes are diagnosis.

1. **Site:** `which_site.py [site] ... --require-rules`. Exit `0`: JSON with `site`, `path`, `rule_files`, ... (if `confirm` is true, say which site you use). Exit `2`: ask the `ask` question with the `options`, then run again. Exit `1`: write the finished message from stderr unchanged and stop (also when the site lacks its binding rule files).
2. **Texts, then audit:** first do "Text check" below. Then `audit.py audit --site <name> --editorial <file>`. It builds into the git-ignored `dist/`, then runs `seo:check` and `a11y:check` **independently** (an SEO error does not hide the accessibility result), reads the process exit codes and compares project source paths and hashes before and after. The JSON `status` is `clean`, `clean-with-warnings`, `errors`, `incomplete` (a tool, dependency, lockfile, build or unreadable output is missing: **never** reported as clean) or `readonly-violated` (a project source file changed during the run: listed, not reverted). Exit `0` only for `clean*`. Report the status honestly; for `incomplete` and `readonly-violated` the finished message names the reason and the way (see above); this skill does not install. Report the result as passed only for a check that ran in this call and ended with exit `0`. The result of this call is the only record of the run: `output` holds the end of the output of a failed step and `applied` the applied change; tell them when asked, store them nowhere.
3. **Proposals:** for each new or open finding that needs concrete text, read the source file named in the result and write a draft that follows the rules and the brand voice. Use only facts already on the page; no invented claims, ratings, dates or structured data; no ranking promise; do not pad text to reach a length. Write a proposals file **outside the repository** (scratchpad) as JSON `{"<finding ID or criterion|location|detail>": {"summary", "kind": "draft", "current", "proposed", "edit": {"file", "find", "replace"}, "source", "limits"}}` and store it with `audit.py propose --proposals <file>` (no new run). `edit` makes the proposal mechanically applicable: `file` repo-relative inside the site, `find` text occurring exactly once.
4. **Browser:** do "Browser checks" below before you present the run.
5. **Report:** save the output of `audit` (and of every `apply`) and of `browser` to files **outside the repository** as you run them. Then run `audit.py report --run <audit output> [--run <apply output>] [--browser-run <browser output>]`. It prints the finished report in plain language: what is open and what the person can do, what was done, what the browser showed, what was not checked, the screen reader hint and, when something is undecided, one closing question: whether to go through the open points, or, while only missing facts are undecided, the question for them. Placeholders the pages still show (elements marked `data-open-fact`) are found by the script and listed per page under what is open. **That whole text, unchanged, is your answer of this run: write it as your final answer and end your turn there.** In the same turn ask nothing with a question control, never replace the report with a summary of your own, leave no part out and add nothing after its closing question. After implementing something, answer with the report of the `apply` (or `--applied`) output the same way. Do not ask for approval of things that are already `approved`. **Answer buttons:** when the report ends by asking to go through the open points and the host can show answer buttons under your final answer (a next-step box), give it that question with the two answers "Yes, go through them" and "Later" in the operator language, so that nothing has to be typed; set them before you write the report. A question for a fact gets no buttons.
6. **Only after the person says yes** to the closing question (typed or clicked, or orders it): "Guided choice" below. A concrete order that names what to implement or reject is followed directly. A fact given in answer is the order to record it: a web address with the `setup` skill (`set-domain`), the content of a placeholder with the `edit` skill (that placeholder only); then audit again and report. Never fill a placeholder with anything the person did not say. After a yes to go through the open points, also ask for the facts of the placeholders.

## Text check (part of every audit)

Read all texts a visitor or a search result shows, on every page, from the site's source files. Measure them against `tone` and `site_language` in `.project/sites/<site>/brief.json` and the brand rules; without these, against the other pages. Look for exactly four things: a break in tone (also "du" mixed with "Sie"), a sentence that makes no sense, a contradiction, a spelling or grammar mistake. Suggest only what is clearly wrong, never a rewording for taste. Do not judge whether a statement is true, and do not check legal pages (imprint, privacy) or legal questions.

Run `audit.py show` first and do not suggest anything again that is already listed, above all nothing in `rejected`. Write a JSON list **outside the repository**, `[]` when you noticed nothing, one entry per problem: `criterion` (`editorial.tone`, `editorial.unclear`, `editorial.contradiction` or `editorial.spelling`), `location` (the page, as `/` or `/404`), `title`, `evidence`, and `proposal` with `summary`, the exact `current` text (how a rejected one is recognised), `proposed` and `verify` `{file, "absent": <the current text>}` (`file` from the project root). A contradiction or a missing fact is asked of the person, never decided or invented. Pass the list with `--editorial` to the audit of step 2; without it the report says that the texts were not read, so never pass a list for texts you did not read. These are suggestions (judgement), never test results. Placeholders marked `data-open-fact` are reported by the script: do not list them again.

**Missing details.** While reading, also consider what visitors of a website like this one (see the brief) usually expect and find nowhere. Suggest only what really helps a visitor decide or get in touch, each as one entry with `criterion` `editorial.missing`, `location` `(site)`, `detail` one of `opening-hours`, `phone`, `email`, `address`, `directions`, `prices`, `booking`, `languages`, `accessibility-on-site` (exactly these words, so that a rejected one is recognised whatever you call it), a `title` such as "Öffnungszeiten fehlen", `evidence` and `proposal` `{summary}` that says why a visitor would want it. No `current`, `proposed` or `verify`, and no value of your own: the detail itself comes from the person. Not for a detail the pages already give or mark with `data-open-fact`, and never imprint or privacy.

## Storing and other providers (part of every audit)

The script reads the built pages for what they load from other providers and where they write cookies or browser storage; the report names it. review neither judges whether consent is needed nor creates a banner, and you add no judgement of your own.

## Browser checks (part of every audit)

Contrast, keyboard use and 200 % zoom are accessibility and belong to every audit. The screen reader check runs only when the person asks for it (see below). They need the shown page, so use the host's own authorised browser tool. The scripts `resources/collect.js` and `resources/focus.js` only read the page. Pass the content of each unchanged to the browser's script tool **once**; it keeps itself in the tab. Every later time, also after a reload or on another page of the same site, run only `eval(sessionStorage.getItem('wm-collect'))` or `eval(sessionStorage.getItem('wm-focus'))`, never the whole text again; if that returns nothing or fails, pass the whole content again. Put several Tab presses with their script runs into one batched call where the tool can. `audit.py` judges the result; never judge or reword a measurement yourself.

1. Only after a build that ran (`build_exit` 0). Start the site with `control.py start` (it alone starts or reuses a server; never a host preview tool, another server or a port change; it installs nothing). When it returns `launch_written: true`, say in plain words, without a file name, that the preview added its own entry to the project's settings. Open only the URL it returned.
2. For each entry of `pages`, at a window 1280 px wide, twice: once with the browser's colour scheme set to `light`, once set to `dark` (the host browser tool's colour scheme emulation). Each time, reload, run `collect.js` (this is `view`; its `scheme` says what was really shown), then press the Tab key from the start of the page, running `focus.js` after each press (`tab.steps`), until it returns no selector or an element it returned before; only then set `tab.complete` to `true`. Then set the window to 640 px width (200 % of 1280), reload, run `collect.js` again (`zoomed`) and set the window back. After the last page set the colour scheme back to the one the first `view` reported.
3. Write `{"pages": [{"url", "views": [{"view", "tab": {"complete", "steps"}}, {"view", "tab"}], "zoomed"}]}`, where `url` is the entry of `pages` exactly (`/`, `/404`), never a full address, with the returned values unchanged to a file **outside the repository** and run `audit.py browser --results <file>` (add `--screenreader` only when the person asked for the screen reader check). Leave out what you did not do: a missing part is never filled in or assumed. Take the values only from the tool results in front of you and write them into that file yourself: never read a session transcript, a host log or any file of the host to get them, also not your own. A host that cannot switch the colour scheme gives one view per page; never report the other one as seen.
4. Its findings, its `summary` (which checks ran on which pages and what they found) and its `unchecked` (what could not be measured and what was not checked) reach the person through the report (step 5). A check counts as done only for the pages in `checked`; what `summary` names as checked is never listed as left to the person.

A browser step that breaks off (a tool error, a page that does not answer) is repeated once, and you say so; when it breaks off again, leave that check open and say that it broke off. Without a browser tool, a script tool or a Tab key, or when the page cannot be started or opened (`port-conflict`, `needs-install`, any failure), try once, do not work around it, and say plainly which of these checks are open. The feel of keyboard and zoom stays with the person.

### Screen reader (only on request)

Never run or judge it on your own, and never report it as passed or as a failed part of the run. The report of a run without it ends with how to ask review for it and how to listen oneself with the computer's screen reader.

When the person asks (an order that names the screen reader): do the browser checks above for each page (a `view` is enough for it) and pass `--screenreader`.

## Guided choice

Starts only in the answer after the report, when the person wants to go through the open points. Then, for the findings with status `proposed`, ask **once per finding**: one question each, with exactly these three answers (one of them): "Implement", "Keep open", "Never". No finding is shown in a second question.

**Report first:** never ask in the turn that produced the report. Questions and their answers name the finding in the plain words of the report, never by its ID, file or a technical term, and use no foreign words for the host's own buttons or fields (say "Du nennst sie mir", not where to type it).

Use the host's question control with single selection where it has one; when it limits the number of questions, ask in groups until every finding was asked. Without such a control, ask in one sentence which of the named points to implement and which never. Collect all answers before you act. "Implement" is the order to approve and implement that finding (see below; a missing fact, for example an image or a domain, is asked for as a fact). "Never" is `decide ... --status wont-do`. "Keep open" changes nothing, and so does no answer: not answered is never rejected. "Yes, but leave this as it is" about one finding changes its proposal first: store the changed draft with `propose`, show it and wait for the yes.

## Decisions (by finding ID)

| The person says | You run | Effect |
|---|---|---|
| approve SEO-001 | `audit.py decide SEO-001 --status approved [--reason "..."]` | stores the decision for the documented proposal only; changes nothing else |
| defer SEO-001 | `... --status deferred` | kept across runs |
| reject SEO-001 | `... --status wont-do` | kept short (with `--reason`) so that it is recognised; not proposed or asked again |
| an explicit change of an earlier decision | add `--change` | without it a decided finding is refused; a rejected one is reopened as `proposed` before it can be approved |
| implement SEO-001 | decide `approved` if it is still open (the scope must already be concrete), then apply | see below |
| implement the approved points | apply exactly the findings that are already `approved` | no other finding |

An approval is bound to the documented proposal **and** its starting point. If either changed since (a new draft, a changed current text), the next run shows the deviation, resets the finding to `proposed` with an attention note, and the person decides again. Unchanged approvals are never asked for again.

## Implementing approved proposals

An order to implement a finding makes the file of its documented proposal evident: present each proposal as what changes on which page (the file only when the person asks). If the person has not seen the proposal of a finding yet, show the change and wait for a yes before `decide` and `apply`.

1. Check each ID is `approved`. Do not touch anything else: no neighbouring wording, design, rules, `package.json`, lockfile.
2. If the proposal has an `edit`: `audit.py apply SEO-001 [SEO-003 ...]`. It refuses unapproved or stale proposals, requires the find text exactly once in a non-ignored project source file inside the selected site (no path outside the site, no traversal, no symbolic link, no unversioned file), edits only that file, then runs the recheck itself. It installs nothing and commits nothing.
3. If the proposal has no mechanical `edit`: make the change by hand **within the documented scope only** (one file at a time), then run `audit.py audit --applied SEO-001`. Pass an ID with `--applied` only after its change is really made: an editorial suggestion without `verify` is removed by that recheck. A change that could not be made (for example a file the person still has to supply) is never passed.
4. The recheck is the same audit (build, `seo:check`, `a11y:check` independently, guard) and is **not** left to the person. A finding is removed only when a complete run after a successful build no longer reports it (an editorial suggestion: see its `verify`, else the implemented change with a valid recheck). If it persists, the check is incomplete or the build fails, it stays open and approved, with the reason and the next step in its attention note. Improving within the same approved scope needs no new approval.
5. Report what changed, the check results and what could not be checked. Do not commit.

## Repeated audits

Findings are matched by site + criterion + location (never by message text or line number); an editorial suggestion also by its current text at the same location. IDs and decisions are preserved, nothing is duplicated, `wont-do` stays, `deferred` stays, and an ID is never used twice. Nothing about a done finding is kept: a problem that returns is a new finding and is decided again. A fix made outside review is accepted only when a complete run proves it. Confirmed means only what a check can confirm locally: never better rankings, traffic or snippets. Technical errors, warnings and editorial recommendations stay separate classes; what the browser did not check and the manual check points (screen reader reading aloud, whether the texts are correct) are never reported as passed.

Things only the person can do (never attempt them, and add nothing about them to the report; name them only when the person asks what is left for them): Search Console and Bing Webmaster registration, DNS and server redirects, contrast on images and gradients, listening with a screen reader, reading the texts once to see that they are correct.

## Rules

- Scripts contain logic only. `scripts/` holds the driver `audit.py` and its helpers `findings.py` (adapter for the output of the site's checks), `browser.py` (rules for the browser checks), `thirdparty.py` (what the pages store and load from others), `worklist.py` and `store.py`; `resources/` the two reading scripts for the browser; the site resolver and the manifest validator are shared (`../_shared/`). Dev tests are not part of this skill; do not run any.
- Do not weaken a check, do not edit the site's check scripts to make a finding disappear.
- Never put secrets or full environment variables in a file or the chat.
- The work-list format (`website-manager-optimize-worklist`) is project data and stays as it is. Files under `.project/reports/` of earlier versions are not read, converted or deleted.

## Failures and stops

Read and follow `../_shared/flows/failure.md` (Codex: the same call with the absolute script path). Without a message from a script:

```
python3 -B "${CLAUDE_SKILL_DIR}/../_shared/scripts/messages_base.py" --skill review --message-language <operator language>
```
