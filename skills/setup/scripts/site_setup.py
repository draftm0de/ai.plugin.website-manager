#!/usr/bin/env python3
"""Website plugin, skill `setup`: static Astro sites: complete | create | adopt | plan | verify.

    site_setup.py complete [--root R] [--json]               # create what is missing in a set-up project; never overwrites
    site_setup.py create <site-id> [--domain D] --type astro-static [options]
    site_setup.py adopt  <site-id> [--domain D] [options]
    site_setup.py plan create|adopt <site-id> [options]      # writes, installs and builds nothing
    site_setup.py set-domain <site-id> <domain> [--plan]   # later domain assignment; ID, folder and assignments stay
    site_setup.py verify <site-id> [--root R] [--json]       # install + build + check of the current content

Every command takes `--language <tag>`, the language of questions and messages (default English).
Exit codes: 0 ok (completed, created, adopted, verified, unchanged, planned), 1 refused or failed (the finished message is the field
`message` of a JSON result, else it goes to stderr), 2 input missing (needs-input).
Only the type `astro-static` exists. `update`, `--add-missing`, `--regenerate`, `--adopt-edits` and `plan` without an
operation are NOT available; any other option (including the options of the removed Docker/Caddy path) is an argument error.
"""

import sys
from pathlib import Path


def main(argv=None, runner=None, out=None, err=None, context=None) -> int:
    # the entry file locates the scripts it imports from and the plugin it belongs to
    here = Path(__file__).resolve()
    sys.dont_write_bytecode = True
    for folder in (here.parents[2] / "_shared" / "scripts", here.parent):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    import site_setup_commands
    from site_common.context import context_from

    context = context or context_from(__file__)
    return site_setup_commands.main(argv, runner, out, err, context=context)


if __name__ == "__main__":
    sys.exit(main())
