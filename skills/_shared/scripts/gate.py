#!/usr/bin/env python3
"""Whether the selected website is set up, asked by a writing skill before it does anything (flows/gate.md). Writes nothing.

    gate.py [site] --skill NAME [--cwd DIR] [--last ID] [--root DIR] [--language TAG]

Exit codes: 0 open (JSON), 1 closed or unsupported (the finished message on stderr), 2 a question (`ask` and `options` in the JSON).
`--skill` names the skill a message speaks about.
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
    import gate_commands
    from site_common.context import context_from

    context = context or context_from(__file__)
    return gate_commands.main(argv, out, err, context=context)


if __name__ == "__main__":
    sys.exit(main())
