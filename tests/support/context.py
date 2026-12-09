"""The default context of this repository, as an entry script builds it; for calls of runtime functions in tests."""

from tests.support.projects import ROOT, use_shared_scripts

use_shared_scripts()
from site_common.context import context_from  # noqa: E402

CONTEXT = context_from(ROOT / "skills" / "_shared" / "scripts" / "which_site.py")
