# 🛠 Skills

[Deutsch](../de/skills.md) | **English**

[Home](../../../../README.en.md) · [Installation](installation.md) · [Skills](skills.md) · [Concepts](concepts.md)

A skill is comparable to a work instruction for an employee.

It describes how the AI assistant is to carry out a certain task, which rules apply and which steps must be followed.

Website Manager comes with the following skills, one per task. In Claude Code you call them with `/` and their name, in Codex with `$`; both forms are given for every skill. In ChatGPT you describe the task or pick the skill.

## 📖 Skills

### brief

`/website-manager:brief` · Codex: `$website-manager:brief`

Works out the content direction of a website with you before anything is designed: purpose, audience, offer, tone and colours. Drafts then start from a confirmed basis. The skill designs nothing and changes no file of the website.

📖 [/website-manager:brief – More](skills/brief.md)

### design

`/website-manager:design` · Codex: `$website-manager:design`

Develops the design of your start page from the confirmed brief: first three directions to choose from, then one of them worked out and improved with your feedback until you approve it. Your website does not change.

📖 [/website-manager:design – More](skills/design.md)

### edit

`/website-manager:edit` · Codex: `$website-manager:edit`

Changes texts, sections and pictures on a concrete order: on the start page (`src/pages/index.astro`) and on all pages [`implement`](skills/implement.md) built, also for example “a new hero picture”. New pages, layout changes, blog, new sites and publishing are not available.

📖 [/website-manager:edit – More](skills/edit.md)

### implement

`/website-manager:implement` · Codex: `$website-manager:implement`

Transfers an approved design to your real website, with all pages of the page plan. What is already on your website is carried over. Nothing is published.

📖 [/website-manager:implement – More](skills/implement.md)

### preview

`/website-manager:preview` · Codex: `$website-manager:preview`

Shows a website of your project locally in the browser. The skill starts the development server, checks that the page really answers and gives you the address. It never installs dependencies.

📖 [/website-manager:preview – More](skills/preview.md)

### publish

`/website-manager:publish` · Codex: `$website-manager:publish`

Tells you honestly that publishing is **not available**. The skill publishes nothing and never claims that a publication is possible, prepared or done. `publish` is a placeholder.

📖 [/website-manager:publish – More](skills/publish.md)

### review

`/website-manager:review` · Codex: `$website-manager:review`

Reviews one website: search visibility (SEO), accessibility, texts, missing details and what it stores or loads from other providers. You see every finding, and only what you approve changes your site. There is no ranking promise; GEO (optimisation for AI answers) is not available.

📖 [/website-manager:review – More](skills/review.md)

### setup

`/website-manager:setup` · Codex: `$website-manager:setup`

Creates the folder of a static Astro website or adopts an existing one and checks the setup. You get a site under `sites/<site-id>/` that is registered in the project. The skill cannot update existing sites.

📖 [/website-manager:setup – More](skills/setup.md)

### start

`/website-manager:start` · Codex: `$website-manager:start`

The guided entry: it tells you where your website project stands and leads you to the next step. This gets you from “I need a website” to an implemented website without knowing the single skills. Publishing is not available.

📖 [/website-manager:start – More](skills/start.md)

<hr>

This page is created automatically by `/plugin-manager:docs` (in Codex: `$plugin-manager:docs`). Do not edit it by hand.
