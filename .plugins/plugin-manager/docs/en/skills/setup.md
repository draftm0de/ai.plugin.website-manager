# :setup

[Deutsch](../../de/skills/setup.md) | **English**

[Home](../../../../../README.en.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Concepts](../concepts.md) · [Development](../development.md) · [Shared files](../files.md)

## Description

Creates the folder of a static Astro website or adopts an existing one and checks the setup. You get a site under `sites/<site-id>/` that is registered in the project. The skill cannot update existing sites.

## Workflow

Call: `/website-manager:setup` (Codex: `$website-manager:setup`).

| What you want | Command | What happens |
|---|---|---|
| create a new site | `create` | writes the template into a missing or empty folder and registers the site |
| adopt an existing static folder | `adopt` | only registers it and changes no file in it |
| see beforehand what would change | `plan create` or `plan adopt` | writes, installs and builds nothing; does not promise that a later run succeeds |
| build and check | `verify` (or `--build`) | install, build and check with real results |
| add a domain later | `set-domain` | adds the domain; ID, folder, port and assignments stay, and so do your changes to the website; not possible for an adopted website, where you enter the domain yourself; with `--plan` it only shows what would change and writes nothing |

1. The assistant names command and site. If a fact is missing, it asks exactly for that.
2. It runs the command and tells you what changed, also outside the site folder.

### Site ID and domain

The site ID is a short internal name (lowercase letters, digits, `-`, `.`), for example `physio-vienna`, and also the folder name. A domain is stored only if you name one. Without a domain the site works locally with no public addresses (no canonical, sitemap or social addresses). The skill does not change a domain that is already set. If manifest and site configuration contradict each other, it stops and reports it without repairing.

### Installation: only with your yes

`verify` and `--build` run `npm install`: packages are downloaded (npm registry, network), `node_modules/` appears and `package-lock.json` may be created or changed. If your order names the installation (“install”, “with its dependencies” or `--build`), it runs without a question. “Check the site” does not name it: then the assistant says what would happen and waits for your yes. Review the changed `package-lock.json`; local work needs no commit.

Before that, `setup` checks that Node and npm are present. If one is missing, it writes and installs nothing and names the command for your system ([prerequisites](../../architecture.md)).

### Results

| State | Meaning |
|---|---|
| `created`, `adopted`, `verified`, `updated`, `completed`, `planned` | done |
| `not-available` | there is no such command; nothing written |
| `unchanged` | everything was already like that; nothing written |
| `needs-input` | a fact is missing, the assistant asks |
| `conflict`, `invalid` | refused, nothing written |
| `failed-rolled-back` | writing failed, everything is restored |
| `failed-partial` | restoring failed; the assistant names what remains |
| `failed-build`, `failed-check` | files and registration stay; repair the file and run `verify` |

A step that did not run is called “not run”, never “passed”.

### When `conflict` appears

Either what you stated differs from the registered site, or a generated file is missing or was changed. Nothing is overwritten. Use `verify`: it keeps changed files (`modified (kept)`).

**Known limitation with [`edit`](edit.md):** if `edit` changes a file that `setup` generated, the stored checksum no longer matches. A repeated `create` then reports `conflict`, `verify` keeps the file (`modified (kept)`). The checksums cannot be reset. That is a limit of today's scope, not a repair instruction.

### Not available

`update`, `--add-missing`, `--regenerate`, `--adopt-edits`, the type `astro` (Docker, Caddy) and its options, forms, publishing. They are refused, never reinterpreted.

## Example

Invented example, not a recorded run:

> **You:** `/website-manager:setup` Create a new static website demo.example, title “Demo Workshop”.
>
> **Assistant:** The site is created and registered in the project. Nothing was installed, built or checked. Should I install the packages and check it? This creates `package-lock.json`.

## Reads and writes

- **Reads:** the templates and schema of the plugin, the manifest, the ownership record and the site folder.
- **Writes on every call except planning (`complete`):** in a set-up project only what is missing: the schema copy and each website's empty `.project/sites/<site-id>/optimize.json`. Nothing is overwritten; only the ownership record gains the entry of a restored schema copy.
- **Writes on `create`:** the site folder; the entry in the manifest `.project/specs/website.json`; the schema copy `.project/specs/website.schema.json` (only when absent; a differing copy is never overwritten, `setup` reports `conflict` and you move it away yourself); the ownership record `.project/specs/website.managed.json` with checksums of the generated files; the working folder `.tmp/` and its line in `.gitignore`; the folder `.project/sites/<site-id>/` with the empty work list `optimize.json`. While the earlier folder `.project/website/` exists, the plugin stops: move its content to `.project/sites/` yourself. `adopt` writes the same but no file in the site folder.
- **Writes on `verify` and `--build`:** `node_modules/`, `dist/`, `.astro/` and possibly `package-lock.json`.
- **Never:** commit, push, server access, Docker, global installs, changes outside the project.
- **On first use:** your operator language in `.plugins/operator.json`.

### What the manifest holds

`$schema` = `./website.schema.json`, `version` = 2, per site `name` (site ID), `domain` only if named, `path` (`sites/<site-id>`), `type` (`astro-static`), `title` (as stated, else the site ID), `aliases`, `port` (as stated, else automatic from 4321) and `environment` only on request. Existing entries are never rewritten. Checks always use the plugin's schema, not a looser project copy.

### What a new site contains

Rules for accessibility and SEO (`rules/`), the check scripts (`npm run check`), the CSS foundation with style guide, a basic layout, sitemap, `robots.txt`, a 404 page, favicon and a placeholder share image (`public/assets/og-default.png`, please replace it).
