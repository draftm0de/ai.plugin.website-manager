"""Where the website project keeps its working state per website, shared by setup, the flow and review (R36).

    .project/sites/<site-id>/        what is known about a website: brief, knowledge, flow state, the one optimize file
    .drafts/<site-id>/designs/       drafts (R42), kept out of Git

The earlier folders `.project/website/` and `.project/sites/<site-id>/design/` are not read and never moved: they stop
with the way for the person.
"""

import hashlib
import json
import os
from pathlib import Path

from messages_base import Failure

BASE = Path(".project") / "sites"
EARLIER = Path(".project") / "website"
DRAFTS = Path(".drafts")
OPTIMIZE = "optimize.json"
FORMAT = "website-manager-optimize-worklist"
VERSION = 2


def require_current_layout(root: Path):
    """Stop while the earlier folder exists, so that its brief and designs are never taken for missing."""
    earlier = Path(root) / EARLIER
    if os.path.lexists(earlier):
        raise Failure("PROJECT_EARLIER_FOLDER", path=str(earlier), new=str(Path(root) / BASE))
    base = Path(root) / BASE
    if base.is_dir():
        for folder in sorted(base.iterdir()):
            if os.path.lexists(folder / "design"):
                raise Failure(
                    "PROJECT_EARLIER_DESIGNS",
                    path=str(folder / "design"),
                    new=str(designs_dir(root, folder.name)),
                )


def designs_dir(root: Path, site: str) -> Path:
    return Path(root) / DRAFTS / site / "designs"


def optimize_relative(site: str) -> str:
    return f"{BASE.as_posix()}/{site}/{OPTIMIZE}"


def new_optimize(site: str) -> dict:
    return {
        "format": FORMAT,
        "version": VERSION,
        "site": site,
        "counters": {},
        "last_run": None,
        "findings": [],
    }


def checksum(state: dict) -> str:
    body = {key: value for key, value in state.items() if key != "checksum"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def render_optimize(state: dict) -> str:
    """The exact text of the optimize file: a hand edit or a cut-off write differs from it."""
    document = dict(state, checksum=checksum(state))
    return json.dumps(document, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
