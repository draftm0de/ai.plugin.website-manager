# Document standards

Managed by the plugin manager and identical in every plugin. Do not edit it here.

A fact stands in exactly one place; every other place names it and does not repeat it. This standard says which
document holds which kind of fact. When a text does not fit its document, move it to the document named below.

## Which document holds what

| Document | Holds | Does not hold |
| --- | --- | --- |
| `SCOPE.md` | The goal of the plugin, non-goals and its requirements: what a person can observe, how acceptance is judged, `Source:` and `Test:` lines. | Tasks, to-dos, work orders, migration or rebuild steps. A solution (classes, functions, file lists, folder layout of the implementation). The text of a standard. Documentation text. The wording of messages. |
| `docs/architecture.md` | How this plugin is built: layout, mechanisms, decisions and why. The solution to the requirements. | A requirement or its acceptance. A rule that every plugin follows. |
| `docs/standards/*.md` | How every plugin is built. Managed, identical everywhere, no exceptions. | Anything specific to one plugin. A requirement of a plugin. |
| `AGENTS.md` (managed), `CUSTOM.AGENTS.md` (the plugin's own) | Working rules for the agent. `CUSTOM.AGENTS.md` only what is specific to this plugin. | Requirements, solutions, a copy of a standard, a rule that weakens a standard. |
| `SKILL.md`, flows, references | Instructions to the model for one action. | Requirements. The wording of a message. A repeat of a standard. |
| `README.md`, `docs/<language>/` | Documentation for people. Generated pages are made from the sources above; the start page and the skill pages are written by hand. | A requirement, a solution or a rule. In a generated page, a fact of its own that no other document holds. |
| `skills/_shared/messages/` | The wording a person reads, per language. | Logic, conditions, code. |

## SCOPE.md

- The goal is short and needs no solution to be understood.
- A requirement says what is observable and how acceptance is judged, not how it is achieved. It names a standard
  and never repeats its text.
- A requirement is never a task. Wrong (work order): "Build `run` into `messages_base.py` and remove `explain`."
  Right (requirement): "A failure is always printed as a finished message with its code."
- Tasks, open points and decisions in the making stand nowhere in the repository. Work is ordered by the person in the
  conversation. A requirement that is not confirmed yet stands in `SCOPE.md` with `Status: draft`, and only there.
- A solution belongs to `docs/architecture.md`. A very long paragraph in `SCOPE.md` usually shows that a solution or a
  second requirement is mixed in: split it, and move the solution. There is no fixed length limit.
- Text a person reads stands in the message files or in the documentation; a requirement names the case and the code
  of a message, not its words.

## Placing a fact

1. Is it something a person must be able to observe, or a boundary of the plugin? → `SCOPE.md`.
2. Is it how this plugin does it? → `docs/architecture.md`.
3. Is it a rule for every plugin? → a standard; only the plugin manager changes it.
4. Is it a rule for the agent in this plugin only? → `CUSTOM.AGENTS.md`.
5. Is it an instruction to the model for one action? → the skill, flow or reference of that action.
6. Is it a sentence a person reads? → a message file or the documentation.

If a fact fits two places, it belongs to the first that fits; the other place names it.
