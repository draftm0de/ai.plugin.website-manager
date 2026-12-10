# :publish

[Deutsch](../../de/skills/publish.md) | **English**

[Home](../../../../../README.en.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Concepts](../concepts.md) · [Development](../development.md) · [Shared files](../files.md)

## Description

Tells you honestly that publishing is **not available**. The skill publishes nothing and never claims that a publication is possible, prepared or done. `publish` is a placeholder.

## Workflow

Call: `/website-manager:publish` (Codex: `$website-manager:publish`).

1. The assistant says that publishing is not available.
2. It names in general what is missing: a central workflow, a log on the server and the call per site.
3. For a local quality check it points to [`review`](review.md). That is not a publishing check.

## Example

Invented example, not a recorded run:

> **You:** `/website-manager:publish` demo.example
>
> **Assistant:** Publishing is not available. If you want to check the site locally for SEO and accessibility: `/website-manager:review` (Codex: `$website-manager:review`).

## Reads and writes

- **Reads:** only your operator language in `.plugins/operator.json`. No manifest, no website files, no network.
- **Writes:** at most that language on first use. No workflow file, no commit, no push, no deployment.
