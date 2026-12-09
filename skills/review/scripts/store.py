"""Safe storage of the one optimize file of a website (standard library only).

Layout (per canonical site name from the manifest):
  .project/sites/<site>/optimize.json    the work list: everything that is not done, replaced atomically

Guarantees: the site name is validated, no path component below the repository root may be a
symlink, the file is replaced only through a private temp file in the same folder (os.replace),
updates are serialised by an exclusively created lock file, and a changed file is detected by its
SHA-256. No run leaves a further file behind.
"""

import hashlib
import os
import re
import tempfile
import time
from pathlib import Path

from messages_base import Failure
from site_common import project_layout

SITE_RE = re.compile(r"^[a-z0-9]+(?:[.-][a-z0-9]+)*$")
LOCK = ".optimize.lock"


class Conflict(Failure):
    """The work list changed or is locked by someone else; nothing was overwritten (a deliberate stop)."""

    def __init__(self, code, **facts):
        super().__init__(code, stopped=True, **facts)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _no_symlinks(root: Path, target: Path):
    """Every existing component from root down to target must be a real directory (or the final file)."""
    current = root
    for part in target.relative_to(root).parts:
        current = current / part
        if current.is_symlink():
            raise Failure("REPORT_LINK", path=str(current))


def site_root(root: Path, site: str, create: bool = False) -> Path:
    """.project/sites/<site>/ after validating the name and every component; optionally create it."""
    if not isinstance(site, str) or not SITE_RE.match(site) or ".." in site:
        raise Failure("SITE_NAME_UNUSABLE", value=site)
    root = root.resolve()
    target = root / project_layout.BASE / site
    _no_symlinks(root, target)
    if create:
        current = root
        for part in target.relative_to(root).parts:
            current = current / part
            if current.is_symlink():
                raise Failure("REPORT_LINK", path=str(current))
            current.mkdir(exist_ok=True)
            if not current.is_dir():
                raise Failure("REPORT_NOT_FOLDER", path=str(current))
    resolved = target.resolve()
    if root not in resolved.parents and resolved != root:
        raise Failure("REPORT_OUTSIDE", path=str(resolved))
    return target


def worklist_path(root: Path, site: str) -> Path:
    base = site_root(root, site)
    path = base / project_layout.OPTIMIZE
    _no_symlinks(root.resolve(), path)
    return path


def read_worklist(root: Path, site: str):
    """Return (text, sha256) or (None, None) when no work list exists yet."""
    path = worklist_path(root, site)
    if not path.exists():
        return None, None
    if not path.is_file():
        raise Failure("FILE_NOT_REGULAR", path=str(path))
    try:
        text = path.read_bytes().decode(
            "utf-8"
        )  # no newline translation: the text is compared byte for byte
    except (OSError, UnicodeDecodeError) as error:
        raise Failure("WORKLIST_UNREADABLE", path=str(path), more=str(error)) from error
    return text, sha256_text(text)


def _private_tmp(directory: Path, prefix: str, text: str) -> Path:
    fd, name = tempfile.mkstemp(prefix=prefix, suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "wb") as handle:  # byte-exact: the text is stored exactly as rendered
            handle.write(text.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(name, 0o644)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
    return Path(name)


class Lock:
    """Exclusive lock file next to the work list; a leftover lock is reported, never broken silently."""

    def __init__(self, root: Path, site: str):
        self.path = site_root(root, site, create=True) / LOCK
        self.held = False

    def __enter__(self):
        try:
            fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
        except FileExistsError:
            raise Conflict("WORKLIST_LOCKED", path=str(self.path))
        with os.fdopen(fd, "w") as handle:
            handle.write(f"pid={os.getpid()} time={time.strftime('%Y-%m-%dT%H:%M:%S%z')}\n")
        self.held = True
        return self

    def __exit__(self, *exc):
        if self.held:
            self.path.unlink(missing_ok=True)
            self.held = False


def replace_worklist(root: Path, site: str, text: str, expected_sha):
    """Atomically replace the work list; Conflict if its content is not the one the caller started from."""
    path = worklist_path(root, site)
    current, sha = read_worklist(root, site)
    if sha != expected_sha:
        raise Conflict(
            "WORKLIST_CHANGED",
            path=str(path),
            detail=f"expected {str(expected_sha)[:12]}, found {str(sha)[:12]}",
        )
    tmp = _private_tmp(path.parent, ".optimize-", text)
    try:
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
