#!/usr/bin/env python3
"""Website plugin, skill `preview`: runtime control: start | status | stop | inspect of the dev server of one site.

Terminal path (host independent): this script starts the dev server itself in its own
process group, writes an ownership record and only ever signals a process group that
the record and live OS evidence prove to be its own. Launch name and port are never proof.

Exit codes: 0 running-new | running-reused | not-running | stopped | page-confirmed, 1 every failure state,
2 a choice is needed (ambiguous site). Output: one JSON object on stdout.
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
    import control_commands
    from site_common.context import context_from

    context = context or context_from(__file__)
    return control_commands.main(argv, out, err, context=context)


if __name__ == "__main__":
    sys.exit(main())
