#!/usr/bin/env python3
"""Pictures and fonts for the drafts of a website: generate, take over, copy beside a draft, list (R47, R48). Used by every skill.

    image_assets.py generate --site S --name N --alt A --description D --statement T   one new picture through Codex
    image_assets.py add      --site S --file F --name N --alt A [--origin own|ai]       take an existing picture
    image_assets.py use      --site S --image FILE --into directions|<revision>
    image_assets.py publish  --site S --image FILE             into the website itself (for `edit`)
    image_assets.py list     --site S
    image_assets.py font     --site S --family "<name>" --into directions|<revision> [--weight 700]

Every command takes `--skill`, `--root` and `--language`. Output: one JSON object; a stop writes its finished message to
stderr. `generate` uses the person's quota and sends the description to OpenAI; it needs their explicit yes.
"""

import json
import sys
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from messages_base import Failure  # noqa: E402
from site_common import flowstate, media  # noqa: E402
from site_common.context import context_from  # noqa: E402
from site_common.errors import Ask  # noqa: E402
from website_messages import SUPPRESS, run_command  # noqa: E402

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


def main(argv=None, out=None, err=None, context=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    context = context or context_from(__file__)
    return run_command(
        caller(argv),
        argv,
        context.plugin,
        configure,
        partial(body, context),
        out or sys.stdout,
        err or sys.stderr,
        Ask,
    )


if __name__ == "__main__":
    sys.exit(main())
