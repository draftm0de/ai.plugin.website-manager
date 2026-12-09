"""R14: `edit` also changes what `implement` wrote, and a new picture reaches the website as a new file. Real scripts on a
fictional project; no network, no npm run."""

import unittest

import edit_commands as edit
from messages_base import Failure
from site_common import flowstate, media

from tests.support import flow_helpers as f
from tests.support.context import CONTEXT

SITE = f.SITE
DETAIL = "src/pages/ruecken/index.astro"
PNG = b"\x89PNG\r\n\x1a\n fictional"


def built():
    root = f.approved_project()
    f.build(root, **{DETAIL: "<h1>Rücken</h1>\n"})
    return root


class TargetTests(unittest.TestCase):
    def test_only_the_start_page_is_a_target_before_anything_was_built(self):
        root = f.approved_project()
        self.assertEqual(edit.allowed_files(root, SITE), ("src/pages/index.astro",))

    def test_built_pages_become_targets_and_nothing_else(self):
        root = built()
        allowed = edit.allowed_files(root, SITE)
        self.assertEqual(allowed, ("src/pages/index.astro", DETAIL))
        self.assertEqual(
            edit.safe_target(root, f"sites/{SITE}", DETAIL, allowed), root / "sites" / SITE / DETAIL
        )
        for other in ("src/pages/404.astro", "package.json", "src/pages/ruecken/../404.astro"):
            with self.assertRaises(edit.Refused):
                edit.safe_target(root, f"sites/{SITE}", other, allowed)

    def test_a_damaged_flow_record_leaves_only_the_start_page(self):
        root = built()
        (root / ".project/sites" / SITE / "flow.json").write_text("{")
        self.assertEqual(edit.allowed_files(root, SITE), ("src/pages/index.astro",))


class PictureTests(unittest.TestCase):
    def test_a_new_picture_is_a_new_file_and_the_old_one_stays(self):
        root = built()
        component = flowstate.setup_state(CONTEXT, root, SITE)["component"]
        public = root / "sites" / SITE / "public/design"
        for raw in (PNG, PNG + b" two"):
            source = root / "picture.png"
            source.write_bytes(raw)
            image = media.add(root, SITE, str(source), "hero", "Behandlung", "ai")["image"]
            self.assertEqual(
                media.publish(root, component, SITE, image),
                {"state": "copied", "reference": f"/design/{image}", "generated": True},
            )
        self.assertEqual(len(list(public.iterdir())), 2)
        (public / image).write_bytes(b"own")
        with self.assertRaises(Failure) as stop:
            media.publish(root, component, SITE, image)
        self.assertEqual(
            (stop.exception.code, (public / image).read_bytes()), ("IMAGE_TAKEN", b"own")
        )


if __name__ == "__main__":
    unittest.main()
