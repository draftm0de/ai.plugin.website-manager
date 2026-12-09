"""The commands of `which_site.py`; the usage and the exit codes are in the docstring of that entry file."""

import sys
from functools import partial
from pathlib import Path

from messages_base import Failure
from site_common import manifest, sites
from site_common.errors import Ask
from website_messages import changed, run_command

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
            failure.facts["changed"] = changed(
                context.texts, "page_written", language, path=args.written
            )
        raise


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
