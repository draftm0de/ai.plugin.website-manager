"""Fictional browser snapshots for the review tests."""


def view(**changes):
    base = {
        "path": "/",
        "scheme": "light",
        "width": 1280,
        "scrollWidth": 1280,
        "texts": [],
        "unnamed": [],
        "hiddenFocusable": [],
        "positiveTabindex": [],
        "focusable": [],
        "overflowing": [],
        "clipped": [],
    }
    return {**base, **changes}


def text(
    color, background="rgb(255, 255, 255)", selector="p.lead", size=16, weight=400, image=False
):
    return {
        "selector": selector,
        "color": color,
        "backgrounds": [background],
        "image": image,
        "size": size,
        "weight": weight,
        "sample": "Hallo",
    }


def page_data(view=None, zoomed=None, tab=None, schemes=("light", "dark"), url="/"):
    """One page entry: the same view and Tab walk in each colour scheme."""
    result = {"url": url}
    if view:
        result["views"] = [
            {"view": {**view, "scheme": s}, **({"tab": tab} if tab else {})} for s in schemes
        ]
    if zoomed:
        result["zoomed"] = zoomed
    return result


def criteria(result):
    return sorted(r["criterion"] for r in result["raw"])
