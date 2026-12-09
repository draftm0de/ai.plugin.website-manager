# review: behaviour reference (Website plugin)

Normative behaviour of the `review` skill. Product requirements: `SCOPE.md` R12, R13, R36, R37, R38, R46, R50 to R67 (and R4, R5, R6, R7, R21, R24). Shared rules: [`../../_shared/references/interfaces.md`](../../_shared/references/interfaces.md). Planned functions (GEO, Lighthouse, link-graph checks, an isolated copy with `npm ci`) are **not** part of this plugin and must not be offered. Statements about test results do not belong here.

## 1. Purpose

Make SEO and accessibility of one site checkable, keep one work list of what is not done, propose improvements, and implement only what the person approved. Typical requests: "audit the SEO of the site", "why does the check warn about descriptions?", "what would you improve?", "fix the meta descriptions of the new pages", "check before we publish".

## 2. Modes and the approval flow

Entry point: `scripts/audit.py <audit|propose|decide|apply|show|browser|report>`. Takes `--language <tag>` (the operator language). JSON on stdout. Exit `0` for `clean`, `clean-with-warnings` and the successful `propose|decide|show`; `1` for `errors`, `incomplete`, `readonly-violated` and every stop; `2` when the site must be chosen (`ask` with `options`). `incomplete` and `readonly-violated` carry the finished message (`code`, `message`); a stop writes it to stderr (a failed file operation included); stdout then holds nothing, or only `{"code", "detail"}` with what the message cannot say. Findings are data, not messages.

| Mode | Triggered by | Allowed | Forbidden |
|---|---|---|---|
| **audit** (default) | "check", "audit", "what is wrong", a bare "review" | read files, build into the git-ignored `dist/`, run the checks, update the work list (that one file only), store proposals | any change to `src/`, `public/`, content, metadata, design, rules, configuration, lockfiles; any commit; any install; any automatic repair |
| **decide** | "SEO-001 approve / defer / reject" | change the decision of named finding IDs in the work list | any site change; changing an earlier decision needs an explicit instruction (`--change`) |
| **apply** | "implement SEO-001", "implement the approved points" | only findings that are `approved` with an unchanged proposal and starting point, only the file of the documented edit, then the automatic recheck | anything outside the approved scope; unapproved or stale proposals; an install; a commit |
| **show** | "what is open?" | read and summarise the work list | every write |
| **browser** | part of every audit | judge what the host's browser showed and update the work list | a site change; counting a check without its data |
| **propose** | writing drafts | store proposals for existing findings (no new audit run) | every site change |

An order that only says "review" is audit + proposals + work-list reconciliation. **Audit and decide never authorise apply.** Approval is bound to the **documented proposal and its starting point**; it is not a blanket permission and is not asked for again while both are unchanged. If either changed, the next run shows the deviation, resets the finding to `proposed` with an attention note and the person decides again. A finding gets a decision status only through `decide`; a done finding is removed, there is no status for it.

Finding statuses are exactly `proposed`, `approved`, `deferred`, `wont-do`.

## 3. Inputs, prerequisites

- `audit.py audit|propose|decide|apply|show [IDs] [--site] [--cwd] [--last] [--root] [--status] [--reason] [--change] [--proposals FILE] [--editorial FILE] [--applied IDs]`. The working directory (or `--root`) is the website project; the project is never searched for elsewhere.
- Site: the shared resolver (named > working directory > only site > last used with confirmation > ask). The skill additionally runs `_shared/scripts/which_site.py` first with `--require-rules`: it stops with the finished message when `rules/seo.md` or `rules/accessibility.md` is missing. **The driver `audit.py` itself does not check them**, so the resolver call stays first.
- The manifest `.project/specs/website.json` is validated against the plugin's own schema before anything else: an invalid manifest or a removed type or field is a stop with the cause before a build, work list or lock exists.
- Prerequisites of an audit and of `apply`: `npm` and Node 22.23.4 or newer; in the site folder `package.json` with a `build` script, `node_modules/` and `package-lock.json`; `dist/`, `node_modules/` and `.astro/` are git-ignored. A gap is reported (`incomplete`, a stop for `apply`) with the step for the person (for example `npm ci` in the site folder). **Nothing is ever installed**, not in the project and not in a copy; this holds for `apply` too.
- Brand rules (`.project/brand/`) and the site's rules (`<site>/rules/seo.md`, `accessibility.md`) are read before writing any proposed text.

## 4. Side effects

| Step | Local writes | Mode |
|---|---|---|
| `npm run build` | `dist/`, `.astro/`, tool caches (git-ignored) in the site; `package-lock.json` is versioned and is not touched | audit, apply |
| `npm run seo:check`, `npm run a11y:check` | none | audit, apply |
| work list | `.project/sites/<site>/optimize.json` only (replaced atomically under the lock file `.optimize.lock` beside it); no run report | audit, propose, decide, apply, browser |
| preview server for the browser checks | the launch entry `.claude/launch.json` (written by `preview`'s controller) | audit |
| source edit | the one non-ignored project source file of the approved, non-stale mechanical edit (see section 7) | apply only |

**Audit, decide, propose and show leave all project source files unchanged**, including `package-lock.json` and `.gitignore`. The driver compares the paths and SHA-256 hashes of non-ignored, non-private files before and after (the work list and its lock excluded); a difference ends in `readonly-violated` with the list of changed files. Symlinks are recorded as link objects, never followed. Replacing a directory by a link is visible as removed source paths plus the new link; the target is never opened. Existing changes are audited as they were and kept. The skill never reverts a changed file (another cause is possible).

## 5. Results

From the **process exit codes**, read directly, never from words in the output:

- `clean` (no errors, no warnings), `clean-with-warnings`, `errors` (technical errors present);
- `incomplete`: build failed or produced no `dist/`, prerequisite missing, a check script missing, did not start, timed out, exited with an undefined code, or printed output without the known shape or contradicting its exit code. **Never reported as clean.** After a failed build the checks are skipped and reported as not run (a stale `dist/` must not count). `seo:check` and `a11y:check` run separately, so an error in one does not hide the other's result;
- `readonly-violated`: a project source file was added, removed or changed during the run (listed, not reverted); nothing is closed by such a run.

Driver exit `0` only for `clean` and `clean-with-warnings`. "Passed", "built" or "clean" is reported only for a step that ran in this invocation and ended with `0`.

## 6. Findings, classes, evidence, limits

A finding carries `id` (`SEO-001`, `A11Y-001`, `ED-001`; counters per site, never reused), `key` = criterion + location + detail (the identity: **site + criterion + location**, never message text or line number), class, criterion, location, title, status and `recorded` (when it was first recorded). While it is not rejected it also carries its source files, evidence (the latest check message, occurrence count), proposal (kind `draft`, `rule` or `opinion`; current text, proposed text, `edits`), priority, `approved_basis` and `attention`; the reason of a decision when one was given. A rejected (`wont-do`) finding drops all of the latter and keeps only the current text of its proposal, for recognition. The why and the rule reference of a criterion are not stored; `show` and the run result add them.

Classes are never mixed:

1. **technical error**: a script error that makes the check exit `1`. Fixed only as an approved proposal.
2. **warning**: a script warning (lengths, missing size attributes, page not in the sitemap); the exit code stays `0`.
3. **editorial recommendation**: a judgement (wording, topic coverage, internal links) supplied by the reviewer with `audit --editorial FILE`. Never produced or closed by a script; never closed by the absence of a check. Only a named `verify` property of the source text (`present` or `absent`, in a file inside the project) can be confirmed locally, and that confirms the text change, not any effect on rankings or readers. Missing details (R46, `SKILL.md`): editorial entries `editorial.missing|(site)|<fixed name>`, so a decision holds whatever the wording; no value is proposed. Storing and other providers (R49, `scripts/thirdparty.py`): the result's `external` holds `loads` (`kind`, `provider`) and `stores` (`cookies`, `storage`) of the built HTML, CSS and JavaScript; links to other sites do not count, the site's own domain neither. It is not stored and not judged. Placeholders: the run result's `placeholders` (`page`, `text`) holds every element marked `data-open-fact` of the built pages; the report lists the missing facts per page under what is open and asks for them. They are read afresh every run and are not stored in the work list. The text check (R46, `SKILL.md`) is the part of them that every audit does; a run whose audit got `--editorial` (also an empty list) carries `texts_read`, and only then does the report say the texts were read. A recommendation without `verify` is removed when review implemented it after approval (`apply` or `audit --applied`) and the recheck of that run is valid; this records that it was implemented, not that the result is good.

The adapter (`findings.py`) adds no criteria: it reads the output of the site's own check scripts, verifies shape and agreement with the real exit code, and maps each message to a stable criterion. An unknown shape is `unparsed` (the check is incomplete), an unknown message stays visible as `<family>.unclassified`. The site's check scripts are never edited, wrapped or filtered. A changed script format needs an adapter update.

**Browser checks** (R38), judged by `scripts/browser.py` from what `resources/collect.js` and `focus.js` read (each passed whole once, then run from the tab's session storage), each per page and only with its data:

| Check | Data | Findings (`browser.<check>.*`, IDs `A11Y-…`) |
|---|---|---|
| contrast | `views` in light and dark | text below WCAG 4.5:1 (3:1 from 24 px, or 18.66 px bold); text on images or gradients and unknown colour notations are `unmeasured`, never passed (rgb, `color(srgb …)`, oklab and oklch are read). A page counts as easy to read in the summary only when every text on it was measured. A page with no measurable text is not checked, and a contrast finding on an unmeasured text does not end |
| screenreader (**only on request**, `--screenreader`) | one `view` | control without a name; focusable but `aria-hidden` (headings, link texts and labels are checked by `a11y:check` in every run) |
| zoom | `zoomed` at 640 px or less | sideways scrolling; clipped text |
| keyboard | `view` and a complete Tab walk, each in light and dark | invisible focus; not reachable; positive `tabindex` |

Without the request the screen reader check is neither judged nor ended, and the result (and the report) carries `hint` (wording in `skills/_shared/messages/plugin/`): how to ask for it and how to listen oneself.

Contrast and keyboard count as done for a page only when it was seen in light and in dark (`view.scheme`, read from the page itself); with one of them, findings are added, none ends, and the result names the missing one (`half`). A finding's message says in which scheme it was seen. Every website is checked in both, also one with a fixed theme.

A browser finding ends only when the same check of the same page was done again and no longer finds it, or the page is gone; an audit without the browser leaves it. The URL is the path of a page of the last build, never a full address. The `astro-dev-toolbar` that the preview's development server adds is not part of the website and is ignored in every check. Narrowing the window to 640 px stands for 200 % zoom (reflow); it is not a test of text-only zoom.


**Manual check points** are part of every run result and are **never** marked as passed by a script: contrast on images and gradients, how keyboard use and zoom feel, a screen reader reading aloud, truthfulness of every claim on the page, hero-image alt decisions, redirects/HTTPS/headers/404 status at the live server, Search Console / Bing Webmaster registration and DNS.

**No invention.** Proposals use only facts already on the page and the rule files: no invented claims, sources, reviews, ratings, awards, dates, authors, statistics or quotes; no structured data (`Organization`, `Review`, `FAQPage`, `Product`, ...) for content the page does not visibly contain; no padding to reach a length; no promise or estimate of ranking, traffic, snippets or AI citations. A proposal without a source from a rule file or official documentation is labelled `opinion`. The checks are static checks of the built HTML/CSS; the run result says so and that no ranking is measured.

## 7. Decisions and apply

- `decide ID... --status proposed|approved|deferred|wont-do [--reason TEXT] [--change]`: stores the decision (and the reason) only. A finding that already has a decision other than `proposed` is changed only with `--change`. `wont-do` drops proposal and evidence; such a finding is reopened as `proposed` (with `--change`) and cannot be approved directly. A call with several IDs is atomic: one unknown ID changes nothing.
- `apply ID...`: all IDs must be listed, `approved`, with an unchanged `approved_basis` and a proposal that carries a mechanical `edit` (`file`, `find`, `replace`). Otherwise a stop, nothing changed. The edit file must be a **non-ignored source file of the selected site** (repo-relative, inside the site folder, no `..`, not absolute, no symbolic link in the path); the search text must occur **exactly once** in the original content and must not be empty; the replacement must differ; every replacement span is located in that original content (never in text produced by another edit of the same request), spans that overlap or contradict each other are refused with a stop before the first write (no partial application), and an ID named twice is applied once; the file must be UTF-8 text and its line endings stay byte-exact. The prerequisites of section 3 are checked before the first write. Several files are written one by one and restored if a later file fails; the driver stops if any other file changed during the apply. The recheck is run by `apply` itself: the same audit (build, `seo:check`, `a11y:check`, guard). No install, no commit, no push.
- A proposal without a mechanical edit is implemented by hand within the documented scope (one file at a time, nothing else), then rechecked with `audit --applied ID...`; `--applied` accepts only approved findings.
- **A finding is removed only when a complete run (build ok, exit and output of the check of its own kind, SEO or accessibility, valid, guard passed) after a successful build no longer reports it**; a check of the other kind that broke off does not hinder that, whatever its status. Nothing about it is kept. On a failed build, an incomplete check of its own kind or a violated guard, it stays with its status; an applied one carries the reason and the next step in its attention note. Improving within the same approved scope needs no new approval. An editorial recommendation is removed by its `verify` property or, without one, by the valid recheck of the approved change review made (`apply`, `--applied`); a rejected one stays.
- A problem that returns after removal is a new finding with a new ID and waits for a decision.
- Approval, proposal and evidence changes: an approved finding whose proposal or evidence changed is voided (`proposed`, attention note) unless it was just applied by review.

## 8. The work list and the run result

Location: `.project/sites/<site>/optimize.json`, the only stored data of `review`. `<site>` is the canonical manifest name and must match `[a-z0-9]+([.-][a-z0-9]+)*`. Every path component below the project root must be a real directory, not a symbolic link. `setup` creates the file empty; for a site set up earlier the first run creates it. Other files are left alone; `.project/reports/` of earlier versions is not read. While `.project/website/` exists, every command stops.

**Format** (the project data format, R21): JSON, `format` `website-manager-optimize-worklist`, `version` 2, `site`, `counters`, `last_run` (time, result, checks), `findings`, `checksum`, and only while there are some `claims` and `confirmed_claims`. The checksum must match, the file must validate for the selected site and equal its own rendering; otherwise it counts as edited by hand and is refused. Decisions change only with `audit.py decide`. Its size grows only with the number of findings that are not done, never with the number of runs.

**Run result** (JSON on stdout, not stored): status, checks with **process exit codes** and reasons, `new`, `open`, `deferred`, `done`, `counts`, `changes`, `prerequisites`, `output` (tail of failed steps, secrets redacted), `applied` (files and diff, apply only), `pages`, `browser_checks`, `on_request`, `manual_checks`, `limits`. `browser` returns `checked`, `not_checked`, `unmeasured`, `half`, `found`, `summary` and `unchecked` (finished texts, wording in `skills/_shared/messages/plugin/`; the report puts `unchecked` under what was not checked), `new`, `open`, `done`. `show` returns `open`, `deferred` and `rejected`. `report` (R37) prints plain text, not JSON: the finished report from the work list and the given outputs (`scripts/run_report.py`, German or English, plain language without IDs, file names or technical values (R41); every criterion has its plain wording there, drafted texts are shown as stored). It writes nothing.

**Presentation and guided choice** (R37): see `SKILL.md`: new and still open findings first, rejected ones only as a number, then the report ends the answer with one closing question (for a missing fact alone: the question for that fact; else, with answer buttons where the host has them); only after a yes one question per finding (implement, keep open, never); an unanswered finding stays open.

**Errors and abort.**

| Case | Behaviour |
|---|---|
| site not resolved | stop or question, nothing run |
| damaged, hand-edited, unreadable (not UTF-8), foreign-site or other-version work list | stop before anything is built; the file is not changed |
| work list locked or changed by someone else | `Conflict` stop naming the file; a decision made during an audit is merged, never overwritten; a leftover `.optimize.lock` (killed run) is reported with its path and removed by hand after checking |
| work list path is a symbolic link, site name unsafe | stop, nothing written |
| `build` fails or prerequisites are missing | `incomplete`, exit code and output tail (secrets redacted) in the result, checks skipped, nothing removed |
| file-system error while writing | stop; whether anything was written is reported as not known; check the site folder under `.project/sites/` |
| interruption | `dist/` may be partial (the next run rebuilds); a leftover `.optimize-*.tmp` file beside the work list is harmless |

## 9. Permission boundaries

Audit, propose, decide and show need no confirmation (a decision is itself the person's instruction). Apply: only approved proposals within their documented scope. Needs a separate yes: touching more than the named file, changing `rules/`, design/CSS foundation, serving configuration, `package.json`, the lockfile, deleting content, any commit. Never in scope: Search Console / Bing Webmaster registration, DNS and server redirects, legal pages, publishing, form sending, claims about rankings. Secrets and full environment variables never go into a file or the chat.

## 10. Not available

GEO criteria, Lighthouse, link-graph checks and orphan-page detection, an own browser or headless runner (only the host's browser is used), an isolated dependency preparation (copy plus `npm ci`), live crawling, ranking or traffic measurement. They are not offered and not worked around; a request for them is answered with this limit.
