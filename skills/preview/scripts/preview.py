#!/usr/bin/env python3
"""Website plugin, skill `preview`: pick the site, write its dev-server entry into `.claude/launch.json`, print a JSON result.

`.claude/launch.json` is a Claude-desktop-specific artifact (see references/preview.md); it is not a Codex integration.
`--language` sets the language of messages and questions.
Exit codes: 0 resolved, 1 stopped (the finished message on stderr), 2 a question (`ask` and `options` in the JSON).
The caller starts the server with the returned launch name and opens the url. The skill's own start path is `control.py`.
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
    import preview_commands
    from site_common.context import context_from

    context = context or context_from(__file__)
    return preview_commands.main(argv, out, err, context=context)


if __name__ == "__main__":
    sys.exit(main())
