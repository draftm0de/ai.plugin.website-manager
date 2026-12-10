#!/usr/bin/env python3
"""Run an explicit test layer using only the Python standard library."""

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KINDS = ("unit", "integration", "contracts", "native")
SHARED = ROOT / "skills/_shared"


def add_arguments(parser):
    parser.add_argument("--kind", choices=("deterministic",) + KINDS, default="deterministic")
    parser.add_argument("--group", help="Optional skill/component, e.g. plugin-create or setup")
    parser.add_argument("--list", action="store_true", help="Collect tests without executing them")


def operate(args, language, out):
    import messages_base

    group = args.group.replace("-", "_") if args.group else None
    if group and (not group.isidentifier() or group.startswith("_")):
        raise messages_base.Failure("TEST_GROUP_INVALID", changed="none")
    os.environ["AI_PLUGIN_TEST_NATIVE"] = "1" if args.kind == "native" else "0"
    layers = ("unit", "integration", "contracts") if args.kind == "deterministic" else (args.kind,)
    suite = unittest.TestSuite()
    loader = unittest.TestLoader()
    for layer in layers:
        path = ROOT / "tests" / layer
        if group:
            path /= group
        found = (
            loader.discover(str(path), pattern="test_*.py", top_level_dir=str(ROOT))
            if path.is_dir()
            else unittest.TestSuite()
        )
        if not found.countTestCases():  # a missing layer is reported, never counted as passed
            print("NOT RUN: no tests configured for " + layer + ("/" + group if group else ""))
        suite.addTests(found)
    if loader.errors:
        for error in loader.errors:
            print(error, file=sys.stderr)
        return 1
    count = suite.countTestCases()
    if not count:
        return 1  # nothing selected is never a passed check; every layer has reported NOT RUN above
    if args.list:

        def identifiers(items):
            for item in items:
                if isinstance(item, unittest.TestSuite):
                    yield from identifiers(item)
                else:
                    yield item.id()

        for identifier in identifiers(suite):
            print(identifier)
        print(str(count) + " tests collected")
        return 0
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def main(argv=None):
    import messages_base

    return messages_base.run(
        "test",
        sys.argv[1:] if argv is None else argv,
        None,
        sys.stdout,
        sys.stderr,
        add_arguments,
        operate,
        messages_base.Texts(SHARED / "messages"),
        saved_language=lambda args: messages_base.saved_language_in(ROOT),
    )


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/_shared/scripts"))
    sys.exit(main())
