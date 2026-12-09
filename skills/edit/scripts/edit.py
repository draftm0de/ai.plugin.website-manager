#!/usr/bin/env python3
"""Guard rails for the `edit` skill of the Website plugin (reference: references/edit.md). Standard library only.

It does NOT decide what to write; the model does. It provides what the contract found missing:

  preflight  site (existing resolver, called as a process), type, rules, target, prerequisites; writes nothing
  begin      resolves the site itself (existing resolver), checks the prerequisites, records the starting state
             (project source hashes and hash of the target) and stores the immutable original backup
  write      replace the target with new content, guarded by the expected hash (conflict = nothing written)
  replace    same, for one text that occurs exactly once
  check      npm run build, then npm run check, real exit codes; stale dist/ is never evidence. The file must
             equal the expected hash before and after the checks; the result is bound to that content
  diff       total diff: original against the current file (only while the file is the one this run wrote)
  finish     report; `complete` only if the last check belongs to the current content; removes only the backup
             folder this run created, and only after a clean, fully checked, visually inspected end

The site is never taken from the caller: the folder comes from the manifest through the resolver, on every command.
There is no command that creates files: `edit` only changes files that exist.

Every command takes `--language <tag>`, the language of messages and questions.
Exit codes as in the other skills: 0 ok, 1 stopped (JSON with `state`, `code` and the finished `message`; a bad call has its
message on stderr), 2 a question (resolver ambiguity).
Writable are the start page src/pages/index.astro and the pages, layouts and components that `implement` wrote into the
site (R14); one session changes one of them. Everything else is refused.
"""

import sys
from pathlib import Path


def main(argv=None, context=None) -> int:
    # the entry file locates the scripts it imports from and the plugin it belongs to
    here = Path(__file__).resolve()
    sys.dont_write_bytecode = True
    for folder in (here.parents[2] / "_shared" / "scripts", here.parent):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    import edit_commands
    from site_common.context import context_from

    context = context or context_from(__file__)
    return edit_commands.main(argv, context=context)


if __name__ == "__main__":
    sys.exit(main())
