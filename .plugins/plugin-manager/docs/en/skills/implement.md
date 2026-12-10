# :implement

[Deutsch](../../de/skills/implement.md) | **English**

[Home](../../../../../README.en.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Concepts](../concepts.md) · [Development](../development.md) · [Shared files](../files.md)

## Description

Transfers an approved design to your real website, with all pages of the page plan. What is already on your website is carried over. Nothing is published.

## Workflow

Call: `/website-manager:implement` (Codex: `$website-manager:implement`). It needs an approval from [`design`](design.md); that approval is your order.

1. The assistant reads your existing pages and prepares the new ones. Real content comes before sample text.
2. If something existing has no place in the new design, it asks.
3. Before writing anything it checks that the website can be built (Node with npm, installed packages, lockfile). If something is missing it stops, tells you the command and changes nothing. It never installs anything itself.
4. It writes all pages at once. Replaced files are kept as backup. If you changed something in the meantime, also after an earlier build, nothing is written until you have decided.
5. It builds and checks the website and looks at the pages at desktop and phone width.

## Example

Invented example, not a recorded run:

> **You:** `/website-manager:implement` demo.example
>
> **Assistant:** I wrote the start page and two further pages; your text about how to get there is carried over. The email address is still open.

## Reads and writes

- **Reads:** the approved design, the page plan and your existing pages.
- **Writes:** pages, layouts and styles under `sites/<site-id>/src/`, pictures and fonts under `sites/<site-id>/public/design/`, backups under `.drafts/<site-id>/backup/` and the flow state. Never `package.json`, the configuration or the site's rules.
- **On first use:** your operator language in `.plugins/operator.json`.
