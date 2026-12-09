#!/usr/bin/env python3
"""Website plugin, skill `review`: audit, decisions, bounded apply. Driver; prints JSON.

  audit.py audit  [--site S] [--proposals FILE] [--editorial FILE] [--applied ID ...]
  audit.py propose --proposals FILE      (store drafts for existing findings; no audit run)
  audit.py decide ID [ID ...] --status proposed|approved|deferred|wont-do [--reason TEXT] [--change]
  audit.py apply  ID [ID ...]            (only approved findings whose proposal carries a mechanical edit)
  audit.py browser --results FILE [--screenreader]  (judge what the browser showed; browser.py; no build)
  audit.py show                          (validate and summarise the work list; changes nothing)

`--language` sets the language of messages and questions.
Exit codes: 0 clean / clean-with-warnings / done, 1 errors / incomplete / readonly-violated / stopped, 2 a question (site).
An incomplete or readonly-violated result carries the finished message (`code`, `message`); a stop writes it to stderr.

An audit builds into the git-ignored dist/, runs the site's `seo:check` and `a11y:check` independently,
reads their real exit codes and reconciles the one optimize file of the site; no run report is stored. It never
edits site content, never installs dependencies and never runs git write commands.
"""

import sys
from pathlib import Path


def main(argv=None, out=None, err=None, context=None) -> int:
    # the entry file locates the scripts it imports from and the plugin it belongs to
    here = Path(__file__).resolve()
    sys.dont_write_bytecode = True
    for folder in (here.parents[2] / "_shared" / "scripts", here.parent):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    import audit_commands
    from site_common.context import context_from

    context = context or context_from(__file__)
    return audit_commands.main(argv, out, err, context=context)


if __name__ == "__main__":
    sys.exit(main())
