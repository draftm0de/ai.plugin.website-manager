"""Logic around the message texts of Website Manager (.plugins/plugin-manager/docs/standards/messages.md).

The wording lives in the files of skills/_shared/messages (plugin/<language>.json and plugin/neutral.json); the layout of a
failure message lives only in the managed messages_base.py. This module words the facts of a failure (decisions, points of
the brief), fills the sentences about what was already changed, the questions and the summaries, and gives every script its
command frame. Every function takes the texts (`messages_base.Texts`, from the context of the run) as its first argument.
A deliberate stop (a conflict that protects content, the repair limit, the read-only guard, a busy port) carries the fact
`stopped=True`, so that the message says "was stopped". What was already changed is handed in as the fact `changed`.
"""

import argparse
import json

import messages_base
from messages_base import Failure, pick_language

SHOWN_POINTS = 3


def _flag(value):
    return value is True or value in ("True", "true", "1")


class Term(str):
    """One word of the section `terms`, named by its key."""


class Terms(tuple):
    """Several words of the section `terms`, listed with commas."""


def term(key) -> Term:
    return Term(key)


def terms(keys) -> Terms:
    return Terms(keys)


class Point(str):
    """One point a person has to correct (brief, design variants), said in plain words. The text of a Point is the technical
    line kept as detail; the message takes the wording of `point` and its facts."""

    def __new__(cls, text, point, **facts):
        self = super().__new__(cls, text)
        self.point, self.facts = point, facts
        return self


class Points(tuple):
    """Several points, listed in one sentence; only the first few are named, the others are counted."""


def _words(texts, language) -> dict:
    return texts.section("terms", language)


def _worded_point(texts, point, language) -> str:
    return texts.section("points", language)[point.point].format_map(
        _Facts(_worded(texts, point.facts, language))
    )


def _worded_value(texts, value, language):
    def word(key):
        words = _words(texts, language)
        return words[key] if key in words else key

    if isinstance(value, Term):
        return word(value)
    if isinstance(value, Terms):
        return ", ".join(map(word, value))
    if isinstance(value, Point):
        return _worded_point(texts, value, language)
    if isinstance(value, Points):
        said = list(dict.fromkeys(_worded_point(texts, point, language) for point in value))
        rest = len(said) - SHOWN_POINTS
        if rest > 0:
            more = texts.section("more_points", language)[rest > 1]
            said = said[:SHOWN_POINTS] + [more.format(n=rest)]
        return "; ".join(said)
    return value


def _worded(texts, facts, language) -> dict:
    language = pick_language(language)
    return {name: _worded_value(texts, value, language) for name, value in facts.items()}


SUPPRESS = (
    argparse.SUPPRESS
)  # default of a subcommand's --language: it must not override the one given before the command


class _Facts(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def message(texts, failure, language, plugin, skill) -> str:
    """The finished two-paragraph message of a failure, for a result field or a stream."""
    facts = _worded(texts, failure.facts, language)
    changed_sentence = facts.pop("changed", None)
    stopped = _flag(facts.pop("stopped", None))
    unsure = _flag(facts.pop("unsure", None))
    facts.pop("more", None)
    facts.pop("detail", None)
    return messages_base.render_failure(
        texts,
        failure.code,
        language,
        plugin,
        skill,
        changed=changed_sentence,
        stopped=stopped,
        unsure=unsure or (failure.code == "UNKNOWN" and not changed_sentence),
        **facts,
    )


def cause(texts, failure, language, plugin=None) -> str:
    """Only the cause clause of a failure, for a result that lists several problems beside its message."""
    language = pick_language(language)
    entries = texts.failures(language)
    entry = entries.get(failure.code, entries["UNKNOWN"])
    return entry["cause"].format_map(
        _Facts(_worded(texts, failure.facts, language), plugin=plugin or "")
    )


def question(texts, code, language, facts) -> str:
    return texts.section("questions", pick_language(language))[code].format_map(_Facts(facts))


def changed(texts, key, language, **facts) -> str:
    """The sentence about what was already changed (fact `changed` of a failure)."""
    language = pick_language(language)
    if key == "unsure":
        return texts.layout(language)["unsure"]
    return texts.section("changed", language)[key].format_map(_Facts(facts))


def screenreader_hint(texts, language, plugin, site) -> str:
    """The screen reader check runs only on request (R38): the hint every run without it carries."""
    return texts.section("screenreader_hint", pick_language(language)).format(
        plugin=plugin, site=site
    )


def comparison(texts, language) -> dict:
    """The words of the page on which drafts are compared."""
    return texts.section("comparison", pick_language(language))


def page_name(texts, language, url) -> str:
    t = texts.section("browser_summary", pick_language(language))
    url = (
        url[: -len("index.html")] if url.endswith("/index.html") else url.removesuffix(".html")
    )  # the check scripts name files
    url = url.rstrip("/") or "/"
    return t["home"] if url == "/" else t["lost"] if url == "/404" else t["page"].format(url=url)


def browser_summary(texts, language, checked, found, unmeasured, left=None, half=None) -> str:
    """What was looked at and how it went; "" when there is nothing to say but what stayed open (browser_unchecked)."""
    t = texts.section("browser_summary", pick_language(language))

    def names(pages):
        return ", ".join(page_name(texts, language, p) for p in pages)

    blind = list(dict.fromkeys(item.split(" ", 1)[0] for item in unmeasured))
    lines = []
    for check, pages in checked.items():
        if check == "contrast" and not found.get(
            check
        ):  # "easy to read" only where every text was measured
            pages = [page for page in pages if page not in blind]
        if pages:
            word = (
                f"{t['bad'][check]}, {t['see']}"
                if found.get(check)
                else f"{t['bad'][check]}, {t['left']}"
                if (left or {}).get(check)
                else t["good"][check]
            )
            lines.append(f"- {word} ({names(pages)}).")
    if not any(checked.values()):
        return (
            "" if any((half or {}).values()) else t["none"]
        )  # seen in one colour scheme only: named as unchecked
    head = t["head"] if checked.get("contrast") or checked.get("keyboard") else t["head_plain"]
    return "\n".join([head, *lines]) if lines else ""


def browser_unchecked(texts, language, not_checked, half, unmeasured) -> list:
    """The points the report adds to what was not checked."""
    t = texts.section("browser_summary", pick_language(language))
    points = []
    blind = list(dict.fromkeys(item.split(" ", 1)[0] for item in unmeasured))
    if blind:
        points.append(
            t["unmeasured"].format(pages=", ".join(page_name(texts, language, p) for p in blind))
        )
    for check, pages in not_checked.items():
        if not pages:
            continue
        seen = half.get(check, {})
        where = ", ".join(
            page_name(texts, language, p)
            + (f" ({t['only'].format(scheme=t[seen[p]])})" if p in seen else "")
            for p in pages
        )
        points.append(f"{t['what'][check]}: {where}")
    return points


def _managed_options(argv) -> list:
    """The arguments with `--language` named as the managed frame reads it: `--message-language`. The scripts of this plugin
    take the language of the message as `--language`."""
    return [
        "--message-language" + item[len("--language") :]
        if item.split("=")[0] == "--language"
        else item
        for item in argv
    ]


def language_in(argv) -> str:
    """The message language of an argument list, named by `--language` or `--message-language`."""
    return messages_base.language_in(_managed_options(argv))


def run_command(texts, skill, argv, plugin, configure, body, out, err, ask_type=None) -> int:
    """The command frame of every script: messages_base.run with these texts. `body(args, language, out)` returns the
    exit status (None = 0), so that a refusal result keeps its status. A question (`ask_type`) is printed as the `ask` JSON
    and ends with status 2. The fact `more` of a failure holds what the message cannot say (all further problems, the raw
    error text): it is put on `out` as `{"code", "detail"}` beside the message on `err`, and shown only when the person asks.
    A failure that carries the sentence about what was already changed (fact `changed`) is worded here, since that sentence
    holds facts of its own; every other failure is worded by messages_base."""
    status = []
    argv = _managed_options(argv)

    def framed(args, language, stream):
        args.language = language
        try:
            status.append(body(args, language, stream) or 0)
        except Exception as error:
            if ask_type is not None and isinstance(error, ask_type):
                stream.write(
                    json.dumps(
                        {
                            "ask": question(texts, error.code, language, error.facts),
                            "options": error.options,
                        },
                        indent=2,
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                status.append(2)
                return
            if isinstance(error, Failure):
                if error.facts.get("more"):
                    stream.write(
                        json.dumps(
                            {"code": error.code, "detail": error.facts["more"]},
                            indent=2,
                            ensure_ascii=False,
                        )
                        + "\n"
                    )
                if error.facts.get("changed"):
                    err.write(message(texts, error, language, plugin, skill) + "\n")
                    status.append(1)
                    return
                error.facts = _worded(texts, error.facts, language)
            raise

    failed = messages_base.run(skill, argv, plugin, out, err, configure, framed, texts)
    return failed or (status[0] if status else 0)
