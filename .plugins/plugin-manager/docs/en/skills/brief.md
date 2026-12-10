# :brief

[Deutsch](../../de/skills/brief.md) | **English**

[Home](../../../../../README.en.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Concepts](../concepts.md) · [Development](../development.md) · [Shared files](../files.md)

## Description

Works out the content direction of a website with you before anything is designed: purpose, audience, offer, tone and colours. Drafts then start from a confirmed basis. The skill designs nothing and changes no file of the website.

## Workflow

Call: `/website-manager:brief` (Codex: `$website-manager:brief`). It needs a fully set-up site ([`setup`](setup.md)); otherwise the skill stops and says what is missing.

1. It takes what is already known (your first request, an earlier brief) and does not ask again.
2. It asks at most four short questions at a time, each with a suggestion.
3. It proposes two or three colour palettes with one sentence of reasoning each.
4. It saves after every round and shows you what is confirmed, proposed and open.
5. Once all required facts are confirmed, it asks whether to make drafts from them. Only your explicit yes confirms the brief.

### What the brief holds

Required: purpose, audience, offer, message, wanted visitor action, tone, language of the website, design direction, colour palette. Optional: materials (texts, images, logos) and notes. Facts you did not state (prices, qualifications, results, years, counts) stay open. The language of the website differs from the language the assistant talks to you in.

### Later changes

If you save something new after the confirmation, the confirmation no longer holds, and drafts, approvals and implementation based on the old state count as outdated. Nothing is deleted, your page stays as it is.

## Example

Invented example, not a recorded run:

> **You:** `/website-manager:brief` for demo.example: bicycle repair in Sampletown.
>
> **Assistant:** Whom do you want to reach most? My suggestion: commuters from the neighbourhood. And what should visitors do: call or drop by?

## Reads and writes

- **Reads:** the manifest, the selected site, the saved brief and the remembered project knowledge (`knowledge.json`).
- **Writes:** `.project/sites/<site-id>/brief.json`, every saved version under `brief-history/` and the flow state `flow.json`. No file of the website.
- **On first use:** your operator language in `.plugins/operator.json`.
