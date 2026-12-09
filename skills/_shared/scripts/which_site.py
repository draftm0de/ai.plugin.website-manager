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
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from messages_base import Failure  # noqa: E402
from site_common import manifest, sites  # noqa: E402
from site_common.context import context_from  # noqa: E402
from site_common.errors import Ask  # noqa: E402
from website_messages import changed, run_command  # noqa: E402

CALLERS = (
    "review",
    "edit",
    "preview",
)  # the skills that run the resolver; the first is the default

RULES_DIR = "rules"
BRAND_DIR = ".project/brand"  # rules of the brand, valid for every channel
BINDING_RULES = ("accessibility.md", "seo.md")


def configure(p):
    p.add_argument("site", nargs="?", help="domain, folder, title or alias")
    p.add_argument("--cwd", help="working directory of the conversation")
    p.add_argument("--last", help="site used last in this conversation")
    p.add_argument("--root", help="repository root (default: current directory)")
    p.add_argument("--skill", choices=CALLERS)
    p.add_argument("--written")
    p.add_argument("--require-rules", action="store_true")


def run(context, args) -> dict:
    root = Path(args.root).resolve() if args.root else Path.cwd().resolve()
    result = sites.resolve(sites.load(context, root), root, args.site, args.cwd, args.last)
    component = result["component"]
    site_dir = root / component["path"]
    if not site_dir.is_dir():
        raise Failure("SITE_FOLDER_MISSING", path=str(site_dir))
    notes = manifest.require_consistent(
        root, component
    )  # contradictions stop here, before anything is written or started
    rules = site_dir / RULES_DIR
    brand = root / BRAND_DIR
    rule_files = sorted(f.name for f in rules.glob("*.md")) if rules.is_dir() else []
    missing = [name for name in BINDING_RULES if name not in rule_files]
    if args.require_rules and missing:
        raise Failure("SITE_RULES_MISSING", path=", ".join(str(rules / name) for name in missing))
    return {
        "site": component["name"],
        "title": component["title"],
        "reason": result["reason"],
        "confirm": result["confirm"],
        "path": component["path"],
        "type": component["type"],
        "rules": f"{component['path']}/{RULES_DIR}",
        "rule_files": rule_files,
        "brand": BRAND_DIR,
        "brand_files": sorted(f.name for f in brand.glob("*.md")) if brand.is_dir() else [],
        "has_node_modules": (site_dir / "node_modules").is_dir(),
        "domain": component.get("domain"),
        "consistency_unverifiable": notes,
    }


def body(context, args, language, out):
    try:
        out.write(sites.as_json(run(context, args)) + "\n")
    except Failure as failure:
        if args.written:
            failure.facts["changed"] = changed("page_written", language, path=args.written)
        raise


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
