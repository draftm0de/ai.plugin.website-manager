"""edit: the temp folder is reached through a symbolic link (macOS: /var -> /private/var), reproduced on every host with an
explicit link as TMPDIR. The own state folder is accepted in both spellings; links inside the backup area stay refused."""

import os
from pathlib import Path

from tests.support.edit_helpers import GOOD, EditCase

NEW = GOOD.replace("Training twice a week.", "Training three times a week.")


class AliasedTempFolder(EditCase):
    def setUp(self):
        super().setUp()
        self.real = self.tmpdir / "real-tmp"
        self.real.mkdir()
        self.alias = self.tmpdir / "alias-tmp"
        os.symlink(self.real, self.alias)
        self.env = {**self.env, "TMPDIR": str(self.alias)}

    def test_the_state_folder_that_begin_prints_works_for_every_command(self):
        st = self.begin()
        self.assertTrue(st.startswith(str(self.alias) + os.sep), st)
        code, d = self.write(st, NEW)
        self.assertEqual((code, d["state"]), (0, "written"), d)
        self.assertEqual(self.replace(st, "Sundays", "Fridays")[0], 0)
        self.assertEqual(self.check(st)[0], 0)
        self.assertEqual(self.edit("diff", "--state", st)[0], 0)
        code, f = self.finish(st, visual=True)
        self.assertEqual(
            (code, f["outcome"], f["backup"]), (0, "complete", "removed (own folder only)"), f
        )
        self.assertFalse(Path(st).exists())

    def test_the_resolved_spelling_of_the_same_folder_is_accepted(self):
        st = self.begin()
        code, d = self.write(os.path.realpath(st), NEW)
        self.assertEqual((code, d["state"]), (0, "written"), d)
        self.assertEqual(self.index.read_text(), NEW)

    def test_links_inside_the_backup_area_stay_refused(self):
        st = Path(self.begin())
        link = st.parent / "edit-link"
        os.symlink(st, link)
        code, d = self.write(str(link), NEW)
        self.assertEqual((code, d["state"]), (1, "refused"), d)
        moved = self.real / "moved-project-area"
        os.rename(st.parent, moved)
        os.symlink(moved, st.parent)
        code, d = self.write(str(st), NEW)
        self.assertEqual((code, d["state"]), (1, "refused"), d)
        self.assertEqual(self.index.read_text(), GOOD)


if __name__ == "__main__":
    import unittest

    unittest.main()
