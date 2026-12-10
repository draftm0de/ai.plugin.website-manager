# :design

[Deutsch](../../de/skills/design.md) | **English**

[Home](../../../../../README.en.md) · [Installation](../installation.md) · [Skills](../skills.md) · [Concepts](../concepts.md) · [Development](../development.md) · [Shared files](../files.md)

## Description

Develops the design of your start page from the confirmed brief: first three directions to choose from, then one of them worked out and improved with your feedback until you approve it. Your website does not change.

## Workflow

Call: `/website-manager:design` (Codex: `$website-manager:design`). It needs a fully set-up site and a confirmed brief ([`brief`](brief.md)).

1. The assistant shows three directions side by side, each the first screen and two further sections, with different patterns such as tiles or steps. Pictures you already have are reused. You pick one or mix them. Before that it asks whether you know pages you like (link or screenshot, no reason needed) and whether it should keep your saved colours. Two directions take their cue from named pages, one stays free; nothing is copied. With free colours, those of the chosen direction become your new palette.
2. It works the chosen direction out into one design. More variants come on request.
Pictures: your own photos come first. Otherwise the assistant creates fitting demo pictures through Codex, only after your yes; they are labelled as demo pictures. This needs Codex installed and signed in, the picture description goes to OpenAI and counts against your quota.

After you choose a direction it recommends a structure (one page, start page with further pages, several pages) with a page list; you decide. One template per kind of page is designed.

3. Before you see anything, it opens the pages at desktop and phone width, measures alignment and spacing and improves them. Without a browser it says so.
4. Your feedback leads to a new revision. If a change sounds general (“without ‘My team’”), it asks whether that holds in general and remembers it only after your yes.
5. When you approve one concrete layout of the shown revision (“Yes, revision 2, variant A, build it”), it saves the approval. It says beforehand that building rewrites the start page and all pages of the page plan with their layouts and styles; existing content is carried over and the originals are kept.
6. [`implement`](implement.md) builds it without asking again.

### What a variant must be

- A complete start page in one HTML file in the language of the website, with the confirmed primary colour and exactly one main heading.
- Several variants differ clearly in structure. A colour change is not a second variant.
- Full sample texts, which may be invented, visibly marked as samples; no invented customer reviews.
- No invented facts. Prices, numbers, years or awards appear only as marked open items. This check looks for patterns and does not prove that nothing was invented.

“I like variant A” is feedback, not an approval. A newer revision makes an older approval outdated.

### Viewing

Open `index.html` in the revision folder. If your host does not open local files, the assistant can serve the folder locally on `127.0.0.1`. Prototypes contain no scripts and load nothing from other servers; pictures and fonts lie beside them. The freely licensed fonts Archivo, Fraunces and Manrope are shipped. When needed, the assistant downloads further freely licensed Google Fonts as files into your project and tells you which; only the font name is sent.

## Example

Invented example, not a recorded run:

> **You:** `/website-manager:design` Show me drafts for the start page of demo.example.
>
> **Assistant:** I have three directions: A with a large opening image, B with a list of services, C calm and text-led. Which one do you like, or should I mix?

## Reads and writes

- **Reads:** the confirmed brief, the remembered project knowledge and the flow state.
- **Writes:** `.drafts/<site-id>/images/` (pictures), `.drafts/<site-id>/designs/` (directions, variants, comparison page, checksums, feedback; not in Git, for which the flow creates `.drafts/.gitignore` on the first write), `.project/sites/<site-id>/knowledge.json` (remembered facts and chosen direction), `flow.json` and, when you let the colours be chosen freely, the brief with its history. Registered revisions stay unchanged. Nothing is written under `sites/`.
- **On first use:** your operator language in `.plugins/operator.json`.
