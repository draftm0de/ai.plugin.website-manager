"""Judge what the browser showed (R38). `resources/collect.js` and `focus.js` only read; every rule is here.

Input:  {"pages": [{"url": "/", "views": [{"view": <collect.js>, "tab": {"complete": true, "steps": [<focus.js after each Tab>]}},
                                         <the same in the other colour scheme>],
                    "zoomed": <collect.js at 640 px width or less>}]}
Contrast and keyboard are seen in light and in dark: `view.scheme` says in which one the page was shown. They count as
done for a page only when both were seen; `view` gives contrast, `tab` with `complete` (the walk left the page or came
round) gives keyboard, `zoomed` gives zoom. Contrast needs at least one measurable text (or a page without text). The
toolbar the local preview adds is not part of the website and is ignored. The screen reader check (the names it announces,
from a `view`) is judged only when the person asked for it; otherwise nothing of it is added or ended.
"""

import math
import re

from messages_base import Failure

CHECKS = ("contrast", "keyboard", "zoom")  # part of every audit
ON_REQUEST = ("screenreader",)  # only when the person asks
SCHEMES = ("light", "dark")
BOTH_SCHEMES = (
    "contrast",
    "keyboard",
)  # what colours decide: done only when seen in light and in dark
ZOOM_WIDTH = 640  # 200 % of a 1280 px window
RGB_RE = re.compile(r"^rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)$")
SRGB_RE = re.compile(r"^color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*/\s*([\d.]+%?))?\s*\)$")
OK_RE = re.compile(
    r"^(oklab|oklch)\(\s*([\d.]+)\s+(-?[\d.]+(?:e-?\d+)?)\s+(-?[\d.]+(?:e-?\d+)?)(?:\s*/\s*([\d.]+%?))?\s*\)$"
)
OVERLAY_RE = re.compile(
    r"(^|> )astro-dev-toolbar($|[.# ])"
)  # added by the preview's development server, not built
SELECTOR_LISTS = (
    "unnamed",
    "hiddenFocusable",
    "positiveTabindex",
    "focusable",
    "overflowing",
    "clipped",
)
WHITE = (255.0, 255.0, 255.0)


def _alpha(text):
    text = text or "1"
    return float(text[:-1]) / 100 if text.endswith("%") else float(text)


def _from_oklab(lightness, a, b):
    """OKLab to sRGB 0..255 (out of gamut is clipped), as browsers report colours mixed in oklab."""
    lng, m, s = (
        (lightness + x * a + y * b) ** 3
        for x, y in (
            (0.3963377774, 0.2158037573),
            (-0.1055613458, -0.0638541728),
            (-0.0894841775, -1.2914855480),
        )
    )
    linear = (
        4.0767416621 * lng - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * lng + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * lng - 0.7034186147 * m + 1.7076147010 * s,
    )
    clipped = (min(max(c, 0.0), 1.0) for c in linear)
    return tuple(
        255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055) for c in clipped
    )


def parse_color(text):
    """((r, g, b), alpha) or None for a notation this check cannot measure."""
    for pattern, scale in ((RGB_RE, 1), (SRGB_RE, 255)):
        hit = pattern.match(text or "")
        if hit:
            return tuple(float(hit.group(i)) * scale for i in (1, 2, 3)), _alpha(hit.group(4))
    hit = OK_RE.match(text or "")
    if hit:
        lightness, a, b = (float(hit.group(i)) for i in (2, 3, 4))
        if hit.group(1) == "oklch":  # chroma and hue
            a, b = a * math.cos(math.radians(b)), a * math.sin(math.radians(b))
        return _from_oklab(lightness, a, b), _alpha(hit.group(5))
    return None


def _over(top, alpha, below):
    return tuple(t * alpha + b * (1 - alpha) for t, b in zip(top, below))


def _luminance(rgb):
    channel = [c / 255 for c in rgb]
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channel]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(color, backgrounds):
    """WCAG ratio of the text colour on its stacked backgrounds (nearest first, white below); None if not measurable."""
    below = WHITE
    for text in reversed(backgrounds):
        layer = parse_color(text)
        if layer is None:
            return None
        below = _over(*layer, below)
    front = parse_color(color)
    if front is None:
        return None
    high, low = sorted((_luminance(_over(*front, below)), _luminance(below)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def required_ratio(size, weight):
    return 3.0 if size >= 24 or (size >= 18.66 and weight >= 700) else 4.5


def _raw(url, check, name, detail, message, cls="warning"):
    return {
        "family": "browser",
        "class": cls,
        "criterion": f"browser.{check}.{name}",
        "location": url,
        "detail": detail[:160],
        "message": message,
        "occurrences": 1,
    }


def _contrast(url, view, unmeasured):
    worst = {}
    for item in view["texts"]:
        ratio = None if item["image"] else contrast_ratio(item["color"], item["backgrounds"])
        if ratio is None:
            unmeasured.append(f"{url} {item['selector']}")
            continue
        needed = required_ratio(item["size"], item["weight"])
        if ratio < needed and (item["selector"] not in worst or ratio < worst[item["selector"]][0]):
            worst[item["selector"]] = (ratio, needed, item.get("sample", ""))
    return [
        _raw(
            url,
            "contrast",
            "low",
            selector,
            f'contrast {ratio:.2f}:1, at least {needed}:1 needed, for "{sample}"',
        )
        for selector, (ratio, needed, sample) in worst.items()
    ]


def _own(selector):
    return not (isinstance(selector, str) and OVERLAY_RE.search(selector))


def _without_overlay(view):
    """A copy of a collected view without the preview's toolbar; data of another shape stays and is refused later."""
    if not view:
        return view
    cleaned = dict(view)
    if isinstance(view.get("texts"), list):
        cleaned["texts"] = [t for t in view["texts"] if _own(t["selector"])]
    for key in SELECTOR_LISTS:
        if isinstance(view.get(key), list):
            cleaned[key] = [s for s in view[key] if _own(s)]
    return cleaned


def _screenreader(url, view):
    return [
        _raw(
            url,
            "screenreader",
            "name-missing",
            s,
            "control without a name for assistive technology",
        )
        for s in view["unnamed"]
    ] + [
        _raw(
            url,
            "screenreader",
            "hidden-focusable",
            s,
            "reachable by keyboard but hidden from screen readers",
        )
        for s in view["hiddenFocusable"]
    ]


def _zoom(url, zoomed):
    found = []
    if zoomed["scrollWidth"] > zoomed["width"] + 1:
        found.append(
            _raw(
                url,
                "zoom",
                "sideways-scroll",
                "",
                f"at 200 % the page scrolls sideways ({zoomed['scrollWidth']} px in {zoomed['width']} px); outside: "
                + (", ".join(zoomed["overflowing"]) or "not determined"),
            )
        )
    found += [
        _raw(url, "zoom", "text-clipped", s, "at 200 % text is cut off") for s in zoomed["clipped"]
    ]
    return found


def _keyboard(url, view, tab):
    steps = [s for s in tab["steps"] if s.get("selector")]
    reached = {s["selector"] for s in steps}
    found = [
        _raw(url, "keyboard", "focus-invisible", s, "the keyboard focus cannot be seen")
        for s in sorted({s["selector"] for s in steps if not s["visible"]})
    ]
    found += [
        _raw(url, "keyboard", "unreachable", s, "not reached with the Tab key")
        for s in view["focusable"]
        if s not in reached
    ]
    found += [
        _raw(url, "keyboard", "order-forced", s, "a positive tabindex forces the Tab order")
        for s in view["positiveTabindex"]
    ]
    return found


def _by_scheme(found):
    """One finding per problem; its message says in which colour scheme it was seen."""
    merged = {}
    for scheme, item in found:
        entry = merged.setdefault((item["criterion"], item["location"], item["detail"]), (item, {}))
        entry[1].setdefault(scheme, item["message"])
    for item, seen in merged.values():
        messages = sorted(set(seen.values()), key=list(seen.values()).index)
        text = "; ".join(
            f"{' and '.join(s for s in SCHEMES if seen.get(s) == m)} mode: {m}" for m in messages
        )
        yield dict(item, message=text)


def evaluate(document, path, screenreader=False) -> dict:
    """{"raw": findings, "covered": {(check, url)}, "half": {(check, url): scheme seen}, "unmeasured": [...]}; a coded
    failure for data of another shape."""
    raw, coloured, covered, seen, unmeasured = [], [], set(), {}, []
    try:
        for page in document["pages"]:
            url, zoomed = page["url"], _without_overlay(page.get("zoomed"))
            if not isinstance(url, str) or not url.startswith("/"):
                raise Failure("BROWSER_PAGE_UNKNOWN", value=str(url))
            if set(page) - {"url", "views", "zoomed"}:
                raise ValueError(  # caught here
                    f"unknown keys: {', '.join(sorted(set(page) - {'url', 'views', 'zoomed'}))}"
                )
            for shown in page.get("views", []):
                view, tab = _without_overlay(shown["view"]), shown.get("tab")
                scheme = view["scheme"]
                if scheme not in SCHEMES:
                    raise ValueError("scheme")  # caught here
                if tab:
                    tab = dict(tab, steps=[s for s in tab["steps"] if _own(s.get("selector"))])
                missed = []
                coloured += [(scheme, item) for item in _contrast(url, view, missed)]
                unmeasured += missed
                if not view["texts"] or len(missed) < len(view["texts"]):
                    seen.setdefault(("contrast", url), set()).add(scheme)
                if tab and tab.get("complete") is True and (tab["steps"] or not view["focusable"]):
                    coloured += [(scheme, item) for item in _keyboard(url, view, tab)]
                    seen.setdefault(("keyboard", url), set()).add(scheme)
                if screenreader:
                    raw += _screenreader(url, view)
                    covered.add(("screenreader", url))
            if zoomed and zoomed["width"] <= ZOOM_WIDTH:
                raw += _zoom(url, zoomed)
                covered.add(("zoom", url))
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise Failure(
            "INPUT_UNREADABLE", path=str(path), more=f"not browser results: {error!r}"
        ) from error
    covered |= {key for key, schemes in seen.items() if len(schemes) == len(SCHEMES)}
    merged = {}
    for item in raw:
        merged.setdefault((item["criterion"], item["location"], item["detail"]), item)
    return {
        "raw": list(merged.values()) + list(_by_scheme(coloured)),
        "covered": covered,
        "half": {key: next(iter(schemes)) for key, schemes in seen.items() if len(schemes) == 1},
        "unmeasured": sorted(set(unmeasured)),
    }
