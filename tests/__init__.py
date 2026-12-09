"""Makes the flat script modules of every skill and the shared package `site_common` importable for all tests."""

import sys
from pathlib import Path

_SKILLS = Path(__file__).resolve().parents[1] / "skills"
for _scripts in sorted(_SKILLS.glob("*/scripts")):
    if str(_scripts) not in sys.path:
        sys.path.insert(0, str(_scripts))
