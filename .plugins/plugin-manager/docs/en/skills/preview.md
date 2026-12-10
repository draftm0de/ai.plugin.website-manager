# :preview

[Deutsch](../../de/skills/preview.md) | **English**

[Home](../../../../../README.en.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Concepts](../concepts.md) · [Development](../development.md) · [Shared files](../files.md)

## Description

Shows a website of your project locally in the browser. The skill starts the development server, checks that the page really answers and gives you the address. It never installs dependencies.

## Workflow

Call: `/website-manager:preview` (Codex: `$website-manager:preview`).

| What you want | Command | What happens |
|---|---|---|
| view the page | `start` | starts the server or reuses your running one |
| know the state | `status` | only asks, starts nothing |
| stop | `stop` | stops only a server that provably belongs to the skill |
| check the served page | `inspect` | checks that the right page with the expected text is served; starts and stops nothing |

1. The assistant picks the site. It never guesses: named by you (domain, folder, title, alias), else working directory inside a site, else the only site, else the one used last (it says so), else it asks.
2. Before `start` it checks that the project is set up; otherwise it stops.
3. It starts the server and reports it ready only after the page answered.
4. If your host has a browser tool, it opens exactly that address. Without actually opening it, it says “running, not looked at yet”.

### Results

| State | Meaning and what you can do |
|---|---|
| `running-new`, `running-reused` | running |
| `needs-install` | dependencies are missing: run `npm install` in the site folder and start again |
| `port-conflict` | something else holds the port: the skill does not stop or adopt it; `inspect` can check the page served there |
| `unknown-owner` | not provably our process: nothing done |
| `insufficient-evidence` | `ps` or `lsof` are missing or cannot see the process: nothing started or stopped |
| `unsafe-state` | the state folder is unsafe, for example a symbolic link: nothing done |
| `timeout`, `failed-early-exit`, `failed-after-start`, `failed` | the start did not work; the message says whether a process is still running |

A start waits at most 600 seconds (default 60).

### Limits

- When the site has no domain, `inspect` recognises it by the site name alone; the page must then name no address.
- `inspect` is a pre-check of the served HTML and no proof of how the page looks.
- Only the result “page confirmed” (`page-confirmed`) counts as proof. Another site, a stale page, only the name matching, an unknown name and not reachable are none.
- Which browser tool exists depends on the host; `.claude/launch.json` is a file for Claude Desktop, not a Codex integration. Effect in the host: NOT RUN.
- Ancestors of the state folder (the system temp folder) are not examined; a malicious process under your own user is outside the protection.
- The process tests cover macOS with Python, not other platforms.

## Example

Invented example, not a recorded run:

> **You:** `/website-manager:preview` demo.example
>
> **Assistant:** The preview of Demo Workshop is running (not looked at yet). The preview added its own entry to your project's settings for this.

## Reads and writes

- **Reads:** manifest, schema copy, the site folder, `src/lib/site.ts`, `.claude/launch.json`.
- **Writes on start:** its own entry `website-manager-<site-id>` in `.claude/launch.json` (other entries stay; the assistant says so afterwards; whether Git ignores the file is decided by your project).
- **Outside the project:** ownership record and log of the server under `<TMPDIR>/website-manager/` (can be changed with `WEBSITE_MANAGER_STATE_DIR`).
- **Starts:** the development server (`npm run dev`) and requests to `127.0.0.1`.
- **Never:** install, changes to the site, commit, stopping other processes.
- **On first use:** your operator language in `.plugins/operator.json`.
