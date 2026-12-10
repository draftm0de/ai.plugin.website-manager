<!--
Instructions that are specific to this plugin. AGENTS.md (managed by the plugin manager) and .plugins/plugin-manager/docs/standards/
always apply first; never repeat or weaken them here. Keep this file short.
-->

# Plugin-specific instructions

- The plugin is `website-manager` (display name "Website Manager"). The data formats of website projects (manifest
  `.project/specs/website.json`, schema copy `website.schema.json`, ownership record, work list `optimize.json`) are a separate
  interface and change only by an explicit requirement.
- `edit` stays limited as `SCOPE.md` says (R14) and `publish` stays a placeholder until it says otherwise; planned
  functions are not implemented as a side effect of other work.
- The shipped runtime has no built-in developer paths and does not depend on the checkouts `www.draftmode`,
  `ai.plugins` or Coach.
- In authorized product use the runtime reads and edits only the website project the person explicitly selected, within
  the contract of the skill. This is no general permission to read other private data.
