<!--
This file comes from the plugin manager and is managed by it: do not edit it here, changes are overwritten or reported.
Write your plugin's own instructions in CUSTOM.AGENTS.md.
-->

# Development rules

Read SCOPE.md and .plugins/plugin-manager/docs/architecture.md before implementation. Clarify missing or
contradictory requirements; never infer product requirements from existing code.
Keep confirmed scope separate from implementation evidence. Preserve unrelated edits.

Implement plugin runtime under skills/<skill>/; shared runtime may live under
skills/_shared/ without a SKILL.md. Root scripts/ contains development tooling only.
Marketplace repositories own catalogs; plugin repositories never own catalogs.
Follow the layered tests described in tests/README.md. Add acceptance tests for
confirmed requirements. Generated structural tests do not establish product behavior.

Use verify for read-only checks. Do not execute target code as part of verify.
Tests, downloads, model access and desktop actions need the authorization that
`.plugins/plugin-manager/docs/standards/testing.md` describes (sections "Reporting" and "Tests today"). Do not change scope to hide
implementation gaps. Do not install tools, commit, push or publish without the corresponding authorization.

## Current formats only

The rule stands in `.plugins/plugin-manager/docs/standards/coding.md`, section "Data and formats". Changes to rules may make an
existing plugin fail verification. Update it only under an explicit implementation request; never weaken
scope to accept outdated content.

## Operator language

Every public skill must load `skills/_shared/references/operator-language.md` before
setup/domain interaction. Preserve this gate when replacing the skeleton or adding
skills. Persist the explicit preference per consuming project; never in the plugin.

## Standards

Before implementing, read `.plugins/plugin-manager/docs/standards/coding.md`, `messages.md`, `testing.md`, `skills.md` and `documents.md`. They are
managed by the plugin manager and identical in every plugin: never edit them here, never copy their text into
SCOPE.md and never deviate from them. SCOPE.md holds only the goal and requirements of this plugin; when it
contradicts a standard, the standard wins: `verify` reports what it can read mechanically (a missing, changed or copied
standard and the conventions); resolve every other contradiction with the person.

## Plugin-specific instructions

Also read `CUSTOM.AGENTS.md` when it exists. It holds only what is specific to this plugin and never repeats or
weakens a rule of this file or of the standards.

Imports for Claude Code (other hosts read the files named above as text):

@CUSTOM.AGENTS.md
@.plugins/plugin-manager/docs/standards/coding.md
@.plugins/plugin-manager/docs/standards/messages.md
@.plugins/plugin-manager/docs/standards/testing.md
@.plugins/plugin-manager/docs/standards/skills.md
@.plugins/plugin-manager/docs/standards/documents.md

<!-- plugin:plugin-manager -->
## Plugin Manager

- Add a skill to this plugin or change its description: `/plugin-manager:skill` (Codex: `$plugin-manager:skill`).
- Bring the files the Plugin Manager needs up to date: `/plugin-manager:setup` (Codex: `$plugin-manager:setup`).
<!-- /plugin:plugin-manager -->
