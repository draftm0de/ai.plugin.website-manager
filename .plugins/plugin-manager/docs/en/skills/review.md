# :review

[Deutsch](../../de/skills/review.md) | **English**

[Home](../../../../../README.en.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Concepts](../concepts.md) · [Development](../development.md) · [Shared files](../files.md)

## Description

Reviews one website: search visibility (SEO), accessibility, texts, missing details and what it stores or loads from other providers. You see every finding, and only what you approve changes your site. There is no ranking promise; GEO (optimisation for AI answers) is not available.

## Workflow

Call: `/website-manager:review` (Codex: `$website-manager:review`). It needs: a set-up site with `rules/seo.md` and `rules/accessibility.md`, installed dependencies, a lockfile and Node 22.23.4 or newer with npm. The skill never installs, not even when implementing.

1. **Audit:** build into the ignored `dist/`, then the SEO and accessibility checks independently of each other. A call that only says “review” audits, writes proposals and updates the work list, but repairs nothing. When a step breaks off, it repeats it once and tells you.
2. **Check in the browser:** with every audit it opens the local preview and checks colour contrast, keyboard use (both in light and in dark) and 200 % zoom. What it finds are normal findings. A check counts for a page only once it has seen both appearances; when one is missing, it names it and ends no finding of that check. When a step in the browser breaks off, it repeats it once and tells you; when it breaks off again, it names the check as broken off. Without a browser or preview it names these checks as open.
   The screen reader check runs only when you ask for it: `/website-manager:review <site> screenreader`. To listen yourself: open the page with [`preview`](preview.md), then start VoiceOver (macOS `Cmd+F5`) or Windows Narrator (`Ctrl+Windows+Enter`).
3. **Decide:** it shows new and still open findings, rejected ones only as a number. The report ends by asking whether to go through the open points (to click where the interface offers it; when only your web address is missing, it asks for it directly). After your yes it asks once per finding whether to implement it, keep it open or never implement it, as choices to click where the interface offers them. Without an answer the finding stays open. You can also say directly per finding ID what applies (for example “approve SEO-001”). If you want to leave something as it is in a proposal, it changes the proposal first and shows it to you.
4. **Implement:** approved proposals only, then it checks again itself.

| Decision | Meaning |
|---|---|
| `proposed` | open |
| `approved` | approved |
| `deferred` | later |
| `wont-do` | will not be implemented; it remembers that with your reason and does not ask again |

A decision changes only at your explicit request. An approval covers exactly the shown proposal and its starting text; if either changes, you are asked again. If you have not seen the proposal of an ID yet, it shows it with the affected file and waits for your yes.

### Results of an audit

| State | Meaning |
|---|---|
| `clean`, `clean-with-warnings` | no errors |
| `errors` | technical errors present |
| `incomplete` | a tool, dependency, lockfile, build or readable output is missing; never counts as clean. If dependencies are missing, run `npm ci` in the site folder |
| `readonly-violated` | a project file changed during the audit; it is named, not reverted |

### Findings

- Technical errors, warnings and editorial recommendations stay separate.
- Every run, the assistant reads your texts: tone, clarity, contradictions and spelling. What it notices is a suggestion you decide on. Whether a statement is true is not checked. It also suggests details visitors usually expect and do not find, such as opening hours; the details themselves come from you. It does not check the legal notice, privacy policy or legal questions. The report says whether the texts were read this time.
- The report names what your website loads from other providers and whether it stores something in the browser. It does not decide whether you need a cookie banner and creates none. It points out that this may need your visitors' consent and says it has not judged whether it does. What is added only when the page is used, it cannot see. If it finds nothing, it says so.
- The report holds the findings with proposal and state, what is done, the state of the browser checks and a list of what was not checked. The answer of a run is this report, complete and unchanged.
- If your website still shows placeholders, the report lists each as open and asks for the details.
- IDs stay stable, decisions are kept across runs.
- Done findings are removed entirely once a complete run after a successful build no longer reports them. If the problem returns, it is a new finding.
- With you remain: text on images and gradients, listening with a screen reader, how keyboard and zoom feel, and truthfulness. These points never count as passed. It calls a page easy to read only when it has measured every one of its texts; otherwise you should look yourself.
- Proposals invent no facts, ratings or structured data.
- Search engine registration, DNS and redirects are up to you.

### The work list

Each website has exactly one file, `.project/sites/<site-id>/optimize.json`. It holds only what is not done, each with its status and the date it was recorded. There are no run reports and no history, so the file does not grow with the number of runs. The plugin no longer reads files of earlier versions under `.project/reports/`; you can remove them.

### When the work list stops the run

The list is generated. A hand edit (even converted line endings) or damage stops all commands before building, without touching the file. Restore it from your backup.

### Not available

GEO, Lighthouse, link-graph checks, a separate dependency copy, live crawling, measuring rankings or visitors.

## Example

Invented example, not a recorded run:

> **You:** `/website-manager:review` demo.example
>
> **Assistant:** There are no errors, but warnings. On the home page the description for search results is too short; there is a proposal. Shall we go through the open point?

## Reads and writes

- **Reads:** the site, its rules, the brand rules under `.project/brand/`, the saved brief (for tone and language of the texts) and the work list.
- **Writes:** only the work list `.project/sites/<site-id>/optimize.json`; the build creates `dist/` and `.astro/`.
- **Changes your site only when implementing:** the one project file of the approved proposal, or by hand exactly within the described scope.
- **Starts for the browser checks:** the local preview (like [`preview`](preview.md)); `.claude/launch.json` may get an entry.
- **Never:** install, commit, push, changes to rules, `package.json`, lockfile or manifest.
- **On first use:** your operator language in `.plugins/operator.json`.

Secrets in the check output are redacted by pattern; this does not catch everything.
