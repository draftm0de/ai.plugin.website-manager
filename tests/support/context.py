"""The default context of this repository, as an entry script builds it; for calls of runtime functions in tests."""

from site_common.context import context_from

from tests.support.projects import ROOT

CONTEXT = context_from(ROOT / "skills" / "_shared" / "scripts" / "which_site.py")
