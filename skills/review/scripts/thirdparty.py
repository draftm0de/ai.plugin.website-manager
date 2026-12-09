"""What the built website loads from other providers and what it stores in a visitor's browser (R49).

Read from the finished page files only, so it needs no judgement: what a page names to be loaded (not what it merely links
to) and the places where its own scripts write cookies or browser storage. What a script fetches or a foreign program
stores while it runs is not visible here. It says nothing about whether consent is needed.
"""

import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

# host ending -> (provider, kind); a script text that names one of these hosts counts as loading it.
KNOWN = (
    ("fonts.googleapis.com", "Google", "font"),
    ("fonts.gstatic.com", "Google", "font"),
    ("maps.googleapis.com", "Google", "map"),
    ("maps.google.com", "Google", "map"),
    ("google-analytics.com", "Google", "statistics"),
    ("googletagmanager.com", "Google", "statistics"),
    ("youtube.com", "YouTube", "video"),
    ("youtube-nocookie.com", "YouTube", "video"),
    ("player.vimeo.com", "Vimeo", "video"),
    ("connect.facebook.net", "Facebook", "statistics"),
)
LINK_KINDS = {
    "stylesheet": "style",
    "preload": "other",
    "modulepreload": "program",
    "preconnect": "other",
    "icon": "image",
}
TAG_KINDS = {
    "script": "program",
    "img": "image",
    "iframe": "frame",
    "video": "video",
    "audio": "other",
    "source": "other",
    "embed": "frame",
    "object": "frame",
}
ADDRESS_RE = re.compile(r"""(?i)(?:url\(\s*|@import\s+)["']?((?:https?:)?//[^"')\s;]+)""")
FONT_RE = re.compile(r"(?i)\.(woff2?|ttf|otf|eot)$")
COOKIE_RE = re.compile(r"document\.cookie\s*=(?!=)")
STORAGE_RE = re.compile(
    r"\b(?:localStorage|sessionStorage)\s*(?:\.setItem\s*\(|\[[^\]]*\]\s*=(?!=))|\bindexedDB\.open\s*\("
)


class _Page(HTMLParser):
    """The addresses a page loads, and the text of its scripts and style blocks."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.loads, self.scripts, self.styles, self.inside = [], [], [], None

    def handle_starttag(self, tag, attrs):
        a = {key: value or "" for key, value in attrs}
        if tag == "link":
            kind = next(
                (LINK_KINDS[rel] for rel in a.get("rel", "").lower().split() if rel in LINK_KINDS),
                None,
            )
            if kind:
                self.loads.append((a.get("href", ""), kind))
        elif tag in TAG_KINDS:
            addresses = [
                a.get("src", ""),
                a.get("poster", ""),
                a.get("data", "") if tag == "object" else "",
            ]
            addresses += [
                part.split()[0] for part in a.get("srcset", "").split(",") if part.split()
            ]
            self.loads += [(address, TAG_KINDS[tag]) for address in addresses if address]
        if a.get("style"):
            self.styles.append(a["style"])
        if (
            tag == "style"
            or tag == "script"
            and a.get("type", "").lower() in ("", "module", "text/javascript")
        ):
            self.inside = tag

    def handle_endtag(self, tag):
        if tag == self.inside:
            self.inside = None

    def handle_data(self, data):
        if self.inside:
            (self.scripts if self.inside == "script" else self.styles).append(data)


def _foreign(address: str, own: set):
    """The host of an address on another site, else None."""
    if not re.match(r"(?i)(https?:)?//", address.strip()):
        return None
    host = (urlsplit(address.strip()).hostname or "").lower()
    plain = host[4:] if host.startswith("www.") else host
    return host if host and plain not in own and plain not in ("localhost", "127.0.0.1") else None


def scan(dist, domain=None) -> dict:
    """{"loads": [{"kind", "provider"}], "stores": ["cookies"|"storage"]} of the built files, each once."""
    own = {domain.lower().removeprefix("www.")} if domain else set()
    loads, stores = {}, set()

    def add(address, kind):
        host = _foreign(address, own)
        if not host:
            return
        known = next((k for k in KNOWN if host == k[0] or host.endswith("." + k[0])), None)
        if known:
            loads[(known[2], known[1])] = True
        else:
            loads[("font" if FONT_RE.search(urlsplit(address).path) else kind, host)] = True

    for path in sorted(dist.rglob("*")) if dist.is_dir() else []:
        suffix = path.suffix.lower()
        if suffix not in (".html", ".css", ".js", ".mjs") or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        scripts, styles = (
            ([text] if suffix in (".js", ".mjs") else []),
            ([text] if suffix == ".css" else []),
        )
        if suffix == ".html":
            page = _Page()
            page.feed(text)
            scripts, styles = page.scripts, page.styles
            for address, kind in page.loads:
                add(address, kind)
        for style in styles:
            for address in ADDRESS_RE.findall(style):
                add(address, "style")
        for script in scripts:
            for host, provider, kind in KNOWN:
                if re.search(r"//(?:[a-z0-9-]+\.)*" + re.escape(host) + r"\b", script):
                    loads[(kind, provider)] = True
            if COOKIE_RE.search(script):
                stores.add("cookies")
            if STORAGE_RE.search(script):
                stores.add("storage")
    return {
        "loads": [{"kind": kind, "provider": provider} for kind, provider in sorted(loads)],
        "stores": sorted(stores),
    }
