#!/usr/bin/env python3
"""Resolve which site of the repository is meant and print its paths as JSON.

    which_site.py [site] [--cwd DIR] [--last ID] [--root DIR] [--skill NAME] [--language TAG] [--written FILE]
                  [--require-rules]

Exit codes: 0 resolved, 1 stopped (the finished message on stderr), 2 a question (`ask` and `options` in the JSON).
`--skill` names the skill a message speaks about, `--language` the language of messages and questions, `--written` a file
the caller has already changed, which a stop then says is kept. `--require-rules` stops when a binding rule file of the site
is missing.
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
    import which_site_commands
    from site_common.context import context_from

    context = context or context_from(__file__)
    return which_site_commands.main(argv, out, err, context=context)


if __name__ == "__main__":
    sys.exit(main())
