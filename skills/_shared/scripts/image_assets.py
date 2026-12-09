#!/usr/bin/env python3
"""Pictures and fonts for the drafts of a website: generate, take over, copy beside a draft, list (R47, R48). Used by every skill.

    image_assets.py generate --site S --name N --alt A --description D --statement T   one new picture through Codex
    image_assets.py add      --site S --file F --name N --alt A [--origin own|ai]       take an existing picture
    image_assets.py use      --site S --image FILE --into directions|<revision>
    image_assets.py publish  --site S --image FILE             into the website itself (for `edit`)
    image_assets.py list     --site S
    image_assets.py font     --site S --family "<name>" --into directions|<revision> [--weight 700]

Every command takes `--skill`, `--root` and `--language`. Output: one JSON object; a stop writes its finished message to
stderr. `generate` uses the person's quota and sends the description to OpenAI; it needs their explicit yes.
"""

import sys
from pathlib import Path


def main(argv=None, out=None, err=None, context=None) -> int:
    # the entry file locates the scripts it imports from and the plugin it belongs to
    here = Path(__file__).resolve()
    sys.dont_write_bytecode = True
    for folder in (here.parents[2] / "_shared" / "scripts", here.parent):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    import image_assets_commands
    from site_common.context import context_from

    context = context or context_from(__file__)
    return image_assets_commands.main(argv, out, err, context=context)


if __name__ == "__main__":
    sys.exit(main())
