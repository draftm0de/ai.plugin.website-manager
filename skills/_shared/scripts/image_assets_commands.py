"""The commands of `image_assets.py`; the usage and the exit codes are in the docstring of that entry file."""

import json
import sys
from functools import partial
from pathlib import Path

from messages_base import Failure
from site_common import flowstate, media
from site_common.errors import Ask
from website_messages import SUPPRESS, run_command

CALLERS = ("design", "edit")  # the first speaks for a call that names none


def configure(p):
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("generate", "add", "use", "publish", "list", "font"):
        s = sub.add_parser(name)
        s.add_argument("--site", required=True)
        s.add_argument("--root")
        s.add_argument("--skill", choices=CALLERS)
        s.add_argument("--language", default=SUPPRESS)
        if name in ("generate", "add"):
            s.add_argument("--name", required=True)
            s.add_argument("--alt", default="")
        if name == "generate":
            s.add_argument("--description", default="")
            s.add_argument("--statement", default="")
        if name == "add":
            s.add_argument("--file", required=True)
            s.add_argument("--origin", choices=("own", "ai"), default="own")
        if name in ("use", "publish"):
            s.add_argument("--image", required=True)
        if name == "font":
            s.add_argument("--family", required=True)
            s.add_argument("--weight", type=int, default=400)
        if name in ("use", "font"):
            s.add_argument("--into", required=True)


def body(context, args, language, out):
    root = Path(args.root).resolve() if args.root else Path.cwd().resolve()
    component = flowstate.require_set_up(context, root, args.site)[0]["component"]
    site = component["name"]
    try:
        if args.command == "generate":
            result = media.generate(
                root, site, args.name, args.alt, args.description, args.statement
            )
        elif args.command == "add":
            result = media.add(root, site, args.file, args.name, args.alt, args.origin)
        elif args.command == "use":
            result = media.use(root, site, args.image, args.into)
        elif args.command == "publish":
            result = media.publish(root, component, site, args.image)
        elif args.command == "font":
            result = media.font(context, root, site, args.family, args.into, args.weight)
        else:
            result = media.listing(root, site)
    except OSError as error:
        raise Failure("FILE_OPERATION_FAILED", detail=str(error)) from error
    out.write(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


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
