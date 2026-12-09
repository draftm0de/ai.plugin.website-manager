"""The commands of `gate.py`; the usage and the exit codes are in the docstring of that entry file."""

import sys
from functools import partial
from pathlib import Path

from site_common import flowstate, sites
from site_common.errors import Ask
from website_messages import run_command

CALLERS = (
    "brief",
    "design",
    "preview",
    "edit",
    "review",
    "implement",
)  # the writing skills; the first speaks for a call that names none


def configure(p):
    p.add_argument("site", nargs="?", help="domain, folder, title or alias")
    p.add_argument("--cwd", help="working directory of the conversation")
    p.add_argument("--last", help="site used last in this conversation")
    p.add_argument("--root", help="project root (default: current directory)")
    p.add_argument("--skill", choices=CALLERS, required=True)


def body(context, args, language, out):
    root = Path(args.root).resolve() if args.root else Path.cwd().resolve()
    result, notes = flowstate.require_set_up(context, root, args.site, args.cwd, args.last)
    component = result["component"]
    out.write(
        sites.as_json(
            {
                "state": "open",
                "site": component["name"],
                "path": component["path"],
                "reason": result["reason"],
                "confirm": result["confirm"],
                "consistency_unverifiable": notes,
            }
        )
        + "\n"
    )


def caller(argv) -> str:
    """The skill named by --skill, read before the arguments are parsed so that a bad call is reported for it too."""
    for flag, value in zip(argv, argv[1:]):
        if flag == "--skill" and value in CALLERS:
            return value
    return CALLERS[0]


def main(argv=None, out=None, err=None, *, context) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    return run_command(
        context.texts,
        caller(argv),
        argv,
        context.plugin,
        configure,
        partial(body, context),
        out or sys.stdout,
        err or sys.stderr,
        Ask,
    )
