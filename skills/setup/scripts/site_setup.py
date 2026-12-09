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

import argparse
import json
import sys
from pathlib import Path

for _folder in (
    Path(__file__).resolve().parent,
    Path(__file__).resolve().parents[2] / "_shared" / "scripts",
):
    sys.path.insert(0, str(_folder))  # this skill's scripts and the shared package `site_common`

import static_setup  # noqa: E402
import website_messages  # noqa: E402
from messages_base import Failure, language_in  # noqa: E402
from site_common.context import context_from  # noqa: E402

NOT_AVAILABLE = ("update", "--add-missing", "--regenerate", "--adopt-edits")


def build_parser(p=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--type", dest="site_type")
    common.add_argument(
        "--path",
        dest="sites_dir",
        help="sites folder, relative to the project root (default: sites)",
    )
    common.add_argument(
        "--domain",
        help="public domain, only if the owner stated one; omitted = not decided yet (no public URL is configured)",
    )
    common.add_argument("--title")
    common.add_argument("--alias", action="append", default=[], help="repeatable")
    common.add_argument("--port", type=int)
    common.add_argument("--environment")
    common.add_argument("--root", help="selected project folder (default: working directory)")
    common.add_argument("--json", action="store_true")
    common.add_argument(
        "--build",
        action="store_true",
        help="npm install, npm run build, npm run check; real exit codes are reported",
    )
    common.add_argument("--language", default=argparse.SUPPRESS)
    p = p or argparse.ArgumentParser(prog="site_setup.py")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("create", "adopt"):
        s = sub.add_parser(name, parents=[common])
        s.add_argument(
            "site",
            nargs="?",
            help="stable site ID (becomes manifest name and folder name); not necessarily a domain",
        )
    s = sub.add_parser("plan", parents=[common])
    s.add_argument("target", nargs="?", help="create | adopt")
    s.add_argument("site", nargs="?")
    s = sub.add_parser("complete")
    s.add_argument("--root")
    s.add_argument("--json", action="store_true")
    s.add_argument("--language", default=argparse.SUPPRESS)
    s = sub.add_parser("verify")
    s.add_argument("site", nargs="?")
    s.add_argument("--root")
    s.add_argument("--json", action="store_true")
    s.add_argument("--language", default=argparse.SUPPRESS)
    s = sub.add_parser("set-domain")
    s.add_argument("site", nargs="?")
    s.add_argument("domain", nargs="?")
    s.add_argument("--root")
    s.add_argument("--json", action="store_true")
    s.add_argument("--plan", action="store_true", help="show what would change, write nothing")
    s.add_argument("--language", default=argparse.SUPPRESS)
    return p


def options_from(args, operation, language, context) -> static_setup.Options:
    return static_setup.Options(
        operation=operation,
        site=args.site,
        domain=getattr(args, "domain", None),
        root=args.root,
        site_type=getattr(args, "site_type", None),
        sites_dir=getattr(args, "sites_dir", None),
        title=getattr(args, "title", None),
        aliases=tuple(getattr(args, "alias", []) or ()),
        port=getattr(args, "port", None),
        environment=getattr(args, "environment", None),
        build=getattr(args, "build", False),
        language=language,
        context=context,
    )


def refuse(failure, language, plugin, as_json, out) -> int:
    """A command that does not exist: nothing is read or written. Runs inside the command frame, which prints the message of
    the raised failure; a JSON result carries it as the field `message`."""
    if not as_json:
        raise failure
    out.write(
        json.dumps(
            {
                "state": "not-available",
                "exit": 1,
                "problems": [website_messages.cause(failure, language, plugin)],
                "codes": [failure.code],
                "message": website_messages.message(failure, language, plugin, "setup"),
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )
    return 1


def run(args, language, context, runner=None) -> dict:
    if args.command == "plan":
        return static_setup.plan_only(options_from(args, args.target, language, context))
    if args.command == "set-domain":
        return static_setup.set_domain(
            static_setup.Options(
                "set-domain",
                args.site,
                root=args.root,
                domain=args.domain,
                language=language,
                context=context,
            ),
            plan_only_mode=args.plan,
        )
    if args.command == "complete":
        return static_setup.complete(
            static_setup.Options(
                "complete", None, root=args.root, language=language, context=context
            )
        )
    if args.command == "verify":
        return static_setup.verify(
            static_setup.Options(
                "verify", args.site, root=args.root, language=language, context=context
            ),
            runner,
        )
    return static_setup.execute(options_from(args, args.command, language, context), runner)


def main(argv=None, runner=None, out=None, err=None, context=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    out, err = out or sys.stdout, err or sys.stderr
    context = context or context_from(__file__)
    plugin = context.plugin
    unavailable = next(
        (word for word in NOT_AVAILABLE if word in (argv[:1] if word == "update" else argv)), None
    )
    if unavailable:
        failure = Failure(
            "NOT_AVAILABLE", value="setup update" if unavailable == "update" else unavailable
        )

        def not_available(args, language, stream):
            return refuse(failure, language, plugin, "--json" in argv, stream)

        # the words of such a call are not parsed: only its language goes into the command frame
        return website_messages.run_command(
            "setup",
            ["--language", language_in(argv)],
            plugin,
            lambda p: None,
            not_available,
            out,
            err,
        )

    def body(args, language, stream):
        if args.command == "plan" and args.target not in ("create", "adopt"):
            return refuse(Failure("PLAN_NEEDS_OPERATION"), language, plugin, args.json, stream)
        try:
            result = run(args, language, context, runner)
        except Failure:
            raise
        except Exception as error:  # a command that writes: whether anything changed is not known
            raise Failure(
                "FILE_OPERATION_FAILED",
                changed=website_messages.changed("unsure", language),
                more=str(error),
            ) from error
        stream.write(
            (
                json.dumps(result, indent=2, ensure_ascii=False)
                if args.json
                else static_setup.render_text(result)
            )
            + "\n"
        )
        if result.get("message") and not args.json:
            err.write(result["message"] + "\n")
        return result["exit"]

    return website_messages.run_command("setup", argv, plugin, build_parser, body, out, err)


if __name__ == "__main__":
    sys.exit(main())
