#!/usr/bin/env python3
"""Website plugin: state of the guided flow (brief -> design -> implementation -> checks) for one site of the selected project.

    flow.py status        [--site S] [--root R]            read-only; derived state and the next step. For `--skill brief|design`
                                                           it stops when that skill cannot work on the site yet
    flow.py brief-save    --site S --file F [--root R]     save a brief revision (strict schema; earlier revisions are kept)
    flow.py brief-confirm --site S --statement T           the person's explicit confirmation of the current brief revision
    flow.py directions-check --site S                     create the folder for the three directions, then check them
    flow.py plan-set      --site S --file F --statement T                save structure and pages the person agreed to
    flow.py colours-set   --site S --mode brief|free --statement T       keep the brief's colours or not
    flow.py direction-choose --site S --choice T --statement T [--palette F]    save the look the person picked
    flow.py knowledge-add    --site S --text T --statement T      save a fact that holds for this website from now on
    flow.py knowledge-remove --site S --text T --statement T
    flow.py design-new    --site S [--feedback T]          create/resume the next design revision folder
    flow.py design-register --site S --revision N          validate and register the variants of that revision
    flow.py design-feedback --site S --text T              append feedback to the latest revision
    flow.py design-approve  --site S --revision N --variant V --statement T
    flow.py implement-preflight --site S      (read only; implement-start and implement-apply run it first)
    flow.py implement-start  --site S [--accept-current-page]
    flow.py implement-apply  --site S --staged DIR      write the staged files into the website, with backup
    flow.py implement-check  --site S                   build and check the website with the written files
    flow.py implement-finish --site S
    flow.py record-checks    --site S [--visual open|passed|failed] [--visual-note T]

Every command takes `--skill` (start, brief or design: the skill a message speaks about) and `--language`.
A `status` that cannot simply go on (`resolve-*`, `report-damaged-state`) also carries `code` and the finished `message`.
Exit codes: 0 ok, 1 stopped (`state: stop` with `code` and the finished `message`), 2 a question. Output: one JSON object; a
bad call writes its message to stderr. Format and rules: .plugins/plugin-manager/docs/development/guided-flow.md.
Only `implement-start` writes into the site folder, new pictures and fonts below `public/design/`; the page itself is written only by
the `edit` skill.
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
    import flow_commands
    from site_common.context import context_from

    context = context or context_from(__file__)
    return flow_commands.main(argv, out, err, context=context)


if __name__ == "__main__":
    sys.exit(main())
