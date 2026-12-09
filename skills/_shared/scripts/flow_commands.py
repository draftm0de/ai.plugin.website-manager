"""The commands of `flow.py`; the usage and the exit codes are in the docstring of that entry file."""

import json
import sys
from pathlib import Path

import website_messages
from messages_base import Failure
from site_common import building, flowstate, sites
from site_common.errors import EXIT_ASK, EXIT_OK, EXIT_STOP, Ask
from site_common.project_layout import require_current_layout

SKILLS = (
    "start",
    "brief",
    "design",
    "implement",
)  # the skills that run the flow; the first is the default
COMMANDS = (
    "status",
    "brief-save",
    "brief-confirm",
    "directions-check",
    "colours-set",
    "direction-choose",
    "plan-set",
    "knowledge-add",
    "knowledge-remove",
    "design-new",
    "design-register",
    "design-feedback",
    "design-approve",
    "implement-preflight",
    "implement-start",
    "implement-apply",
    "implement-check",
    "implement-finish",
    "record-checks",
)


def configure(p):
    sub = p.add_subparsers(dest="command", required=True)
    for name in COMMANDS:
        s = sub.add_parser(name)
        s.add_argument("--root")
        s.add_argument("--site")
        s.add_argument("--skill", choices=SKILLS)
        s.add_argument("--language", default=website_messages.SUPPRESS)
        if name in ("brief-save", "plan-set"):
            s.add_argument("--file", required=True)
        if name == "direction-choose":
            s.add_argument("--choice", default="")
            s.add_argument(
                "--palette", help="JSON file {name, colors, rationale} of the chosen look"
            )
        if name == "colours-set":
            s.add_argument("--mode", default="")
        if name in ("knowledge-add", "knowledge-remove"):
            s.add_argument("--text", default="")
        if name in (
            "brief-confirm",
            "design-approve",
            "colours-set",
            "plan-set",
            "direction-choose",
            "knowledge-add",
            "knowledge-remove",
        ):
            s.add_argument("--statement", default="")
        if name in ("design-register", "design-approve"):
            s.add_argument("--revision", type=int, required=True)
        if name == "design-approve":
            s.add_argument("--variant", required=True)
        if name == "design-new":
            s.add_argument("--feedback")
        if name == "design-feedback":
            s.add_argument("--text", default="")
        if name == "implement-start":
            s.add_argument("--accept-current-page", action="store_true")
        if name == "implement-apply":
            s.add_argument("--staged", required=True)
        if name == "record-checks":
            s.add_argument("--visual", default="open")
            s.add_argument("--visual-note", default="")


def site_id(context, root: Path, query, allow_missing=False):
    manifest_file = root / ".project" / "specs" / "website.json"
    if not manifest_file.is_file():
        if allow_missing:
            return None
        raise Failure("SITE_LIST_MISSING", path=str(manifest_file))
    return sites.resolve(sites.load(context, root), root, query, None, None)["component"]["name"]


def _read_json(name):
    """The JSON content of an input file named on the command line."""
    path = Path(name)
    if path.is_symlink() or not path.is_file():
        raise Failure("FILE_NOT_REGULAR", path=str(path))
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise Failure("INPUT_UNREADABLE", path=str(path), detail=str(error)) from error


def with_blocker(context, root: Path, report: dict, language, skill) -> dict:
    """A status report that cannot simply go on carries the finished message of its cause. `design` never writes the page, so
    a page changed by someone else does not stop it: the report says so and leads to new drafts."""
    if skill == "design" and report["next_step"] in (
        "resolve-implementation-conflict",
        "resolve-user-change",
    ):
        report.update(next_step="design", page_changed=True)
        return report
    if skill == "design" and report.get("implementation", {}).get("page_changed"):
        report["page_changed"] = True
    failure = flowstate.blocker(context, root, report["site"], report)
    if failure:
        report.update(
            code=failure.code,
            message=website_messages.message(
                context.texts, failure, language, context.plugin, skill
            ),
        )
    return report


def run(context, args, language="en", skill=SKILLS[0]) -> dict:
    root = Path(args.root).resolve() if args.root else Path.cwd().resolve()
    require_current_layout(root)
    if args.command == "status":
        site = site_id(
            context, root, args.site, allow_missing=args.skill not in ("brief", "design")
        )
        if site is None:
            candidate = args.site if args.site and flowstate.SITE_ID_RE.match(args.site) else None
            if candidate:
                return with_blocker(
                    context, root, flowstate.derive(context, root, candidate), language, skill
                )
            leftovers = flowstate.existing_artifacts(root)
            if leftovers:  # not a new project: never routed into a new setup
                report = {
                    "site": None,
                    "state": "problems",
                    "next_step": "resolve-setup",
                    "stale": [],
                    "setup": {
                        "state": "contradictory",
                        "problems": [
                            "website or flow artifacts exist ("
                            + "; ".join(leftovers)
                            + ") but .project/specs/website.json is missing; "
                            "no new setup is started and nothing was changed."
                        ],
                    },
                }
                return with_blocker(context, root, report, language, skill)
            return {
                "site": None,
                "setup": {"state": "missing", "problems": []},
                "next_step": "setup",
                "state": "ok",
            }
        flowstate.require_for(context, root, site, args.skill)
        report = flowstate.derive(context, root, site)
        known = flowstate.knowledge_load(root, site)
        report["knowledge"] = [fact["text"] for fact in known["facts"]]
        report["direction"] = known["direction"]["choice"] if known["direction"] else None
        report["colours"] = known["colours"]["mode"] if "colours" in known else None
        report["plan"] = known.get("plan")
        return with_blocker(context, root, report, language, skill)
    site = site_id(context, root, args.site)
    if args.command == "brief-save":
        document = _read_json(args.file)
        return flowstate.brief_save(root, site, document)
    if args.command == "brief-confirm":
        return flowstate.brief_confirm(root, site, args.statement)
    if args.command == "directions-check":
        return flowstate.directions_check(context, root, site, language)
    if args.command == "direction-choose":
        palette = _read_json(args.palette) if args.palette else None
        return flowstate.direction_choose(root, site, args.choice, args.statement, palette)
    if args.command == "plan-set":
        return flowstate.plan_set(root, site, _read_json(args.file), args.statement)
    if args.command == "colours-set":
        return flowstate.colours_set(root, site, args.mode, args.statement)
    if args.command == "knowledge-add":
        return flowstate.knowledge_add(root, site, args.text, args.statement)
    if args.command == "knowledge-remove":
        return flowstate.knowledge_remove(root, site, args.text, args.statement)
    if args.command == "design-new":
        return flowstate.design_new(context, root, site, args.feedback)
    if args.command == "design-register":
        return flowstate.design_register(context.texts, root, site, args.revision, language)
    if args.command == "design-feedback":
        return flowstate.design_feedback(root, site, args.text)
    if args.command == "design-approve":
        return flowstate.design_approve(
            context, root, site, args.revision, args.variant, args.statement
        )
    if args.command == "implement-preflight":
        return building.preflight(context, root, site)
    if args.command in ("implement-start", "implement-apply"):
        building.preflight(
            context, root, site
        )  # read only: a missing prerequisite stops before anything is written
    if args.command == "implement-start":
        return flowstate.implement_start(context, root, site, args.accept_current_page)
    if args.command == "implement-apply":
        return building.apply(context, root, site, args.staged)
    if args.command == "implement-check":
        return building.check(context, root, site)
    if args.command == "implement-finish":
        return building.finish(context, root, site)
    return flowstate.record_checks(context, root, site, args.visual, args.visual_note)


def caller(argv) -> str:
    """The skill named by --skill, read before the arguments are parsed so that a bad call is reported for it too."""
    for flag, value in zip(argv, argv[1:]):
        if flag == "--skill" and value in SKILLS:
            return value
    return SKILLS[0]


def main(argv=None, out=None, err=None, *, context) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    skill, plugin = caller(argv), context.plugin

    def body(args, language, stream):
        def answer(report, status):
            stream.write(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
            return status

        def written(error):
            done = getattr(error, "written", None)
            return (
                website_messages.changed(context.texts, "written", language, paths=", ".join(done))
                if done
                else None
            )

        def stopped(failure):
            if written(failure):
                failure.facts["changed"] = written(failure)
            report = {
                "state": "stop",
                "code": failure.code,
                "message": website_messages.message(
                    context.texts, failure, language, plugin, skill
                ),
            }
            if failure.facts.get("detail") or failure.facts.get("more"):
                report["detail"] = failure.facts.get("detail") or failure.facts["more"]
            return answer(report, EXIT_STOP)

        try:
            return answer(run(context, args, language, skill), EXIT_OK)
        except Ask as question:
            text = website_messages.question(context.texts, question.code, language, question.facts)
            return answer({"state": "ask", "question": text, "options": question.options}, EXIT_ASK)
        except Failure as failure:
            return stopped(failure)
        except OSError as error:  # a file operation failed part-way: nothing is reported as done
            return stopped(
                Failure(
                    "FILE_OPERATION_FAILED",
                    changed=written(error)
                    or website_messages.changed(context.texts, "unsure", language),
                    detail=str(error),
                )
            )
        except Exception as error:  # an unexpected error of an operation that writes
            raise Failure(
                "UNKNOWN",
                changed=written(error)
                or website_messages.changed(context.texts, "unsure", language),
            ) from error

    return website_messages.run_command(
        context.texts, skill, argv, plugin, configure, body, out or sys.stdout, err or sys.stderr
    )
