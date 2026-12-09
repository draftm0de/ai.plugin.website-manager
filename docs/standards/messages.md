# Message standards

Managed by the plugin manager and identical in every plugin. Do not edit it here.

## Layout

Every failure or stop message is two short paragraphs of running text separated by one blank line. No labels, no list
letters, no headings, no line break inside a sentence.

```
The <action> action could not be completed, because <cause in plain words>. <What was already changed, or that nothing was.>

Please <the way to fix it>. Then call /<plugin>:<skill> (in Codex: $<plugin>:<skill>) again.
```

When the fix consists of shell commands, the request ends with a colon, the commands stand in one `bash` code block, one
per line, and the remaining sentences follow the block. Nothing else uses a block or a list.

- Wherever a message or an answer names a call form, it names both: `/<plugin>:<skill>` (Claude) and
  `$<plugin>:<skill>` (Codex).
- `<plugin>` is the name of this plugin exactly as in its `plugin.json` (for example `/word-counter:count`), without any prefix of its own.
- A deliberate stop says "was stopped" instead of "could not be completed".
- Two ways go in one sentence: "Please either ... or ...". At most two ways, with exact commands and where to run them
  (in an IDE such as VS Code, or in a terminal).
- The cause names the folder or file by its path. It has no exit codes, JSON field names, script, helper or generator
  names, no words such as schema, evidence, hash, lock, manifest or migration, and no raw error text.
- Say what was already changed in one sentence, or that nothing was. Never "partial changes".

## Language and address

- Write in the saved operator language, else the language of the person's text, else English. Of a language tag the
  primary language counts (de-AT is German). German uses "du" and the
  singular imperative ("Öffne", "Führe aus"), never "Sie" or "Ihr". Other languages use their informal form.

## Texts in files, layout in code

- The layout lives once, in the managed `skills/_shared/scripts/messages_base.py` (`render_failure`); a plugin never builds
  it again.
- The wording is data, never a constant in code. It stands in static files, one per supported language:
  `skills/_shared/messages/base/<language>.json` is managed and holds the layout sentences and the failures every plugin
  has; `skills/_shared/messages/plugin/<language>.json` belongs to the plugin. What is the same in every language (shell
  commands of a fix) stands in a neutral file: `skills/_shared/messages/base/neutral.json` (managed) holds the commands of
  the base failures, `skills/_shared/messages/plugin/neutral.json` those of the plugin; an own entry of the same code
  replaces the base entry.
- `failures` maps a code to `cause`, `fix` and optionally `after`, each a whole sentence or part of one with
  `{placeholders}`. Every code stands in every language with the same placeholders. An own entry replaces the base entry
  of the same code as a whole; the layout is never replaced. Other texts a person reads from a script (questions, lists)
  are further parts of the plugin's own files.
- Code reads the texts through one explicit context (`messages_base.Texts`).
- Scripts raise failures (`messages_base.Failure`) with a code and facts (path, address); the command frame
  `messages_base.run` prints the finished message, so that no script handles its own errors. The model
  writes that message unchanged and never composes, translates, shortens or extends it.
- A new cause is a new entry with a code in every language, never a sentence in a skill, flow or script.
- A failure without a code, an error of the host or a crash gets the same layout with "the cause is not known (an
  unexpected error)", a repeat and a read-only check as ways. The raw text stays technical detail, shown only when the
  person asks.
- The one wording in code is the English emergency message of `messages_base.py`, used only when the text files
  themselves are missing or damaged.
- When no script of the plugin reported the failure (a command fails, a tool is missing), the skill obtains that text with
  `python3 -B skills/_shared/scripts/messages_base.py --skill <skill> --message-language <operator language>` and writes it
  unchanged; it never words such a message itself.

## Evidence

Tests check that every entry has the layout in every language without technical words, that every code the scripts raise
is worded in every language and that no other place builds the layout. Model cases check that the model writes
the finished message unchanged; they show that the text steers a model, not how often.
