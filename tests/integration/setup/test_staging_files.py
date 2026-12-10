"""Staging files of `setup` are exclusive and unpredictable; foreign files and links are neither followed nor removed, failures restore."""

import os
import unittest
from pathlib import Path
from unittest import mock

import static_setup

from tests.support import setup_helpers as h


def create(root, domain="b.example", **kw):
    return static_setup.execute(h.opts("create", domain, root, **kw), h.FakeRunner())


def file_writes(root, domain="b.example"):
    return len(
        [
            w
            for w in static_setup.make_plan(h.opts("create", domain, root)).writes
            if w.kind == "file"
        ]
    )


def tmp_leftovers(root):
    return [k for k in h.snapshot(root) if k.endswith(".zw-tmp") and "foreign" not in k]


class StagingFileTests(unittest.TestCase):
    def setUp(self):
        self.root = h.repo()
        self.outside = Path(self.root.parent) / f"outside-{self.root.name}.txt"
        self.outside.write_text("outside\n")
        self.addCleanup(lambda: self.outside.unlink(missing_ok=True))

    def fail_nth_replace(self, n):
        real, calls = os.replace, []

        def failing(src, dst):
            calls.append(dst)
            if len(calls) == n:
                raise OSError("injected rename failure")
            return real(src, dst)

        return mock.patch.object(static_setup, "_replace", failing)

    def test_foreign_predictable_tmp_file_is_kept_byte_identical(self):
        (self.root / ".gitignore").write_text("keep\n")
        foreign = self.root / "..gitignore.zw-tmp"
        old_names = [
            self.root / ".gitignore.zw-tmp",
            foreign,
            self.root / ".project" / "specs" / ".website.json.zw-tmp",
        ]
        (self.root / ".project" / "specs").mkdir(parents=True)
        for f in old_names:
            f.write_bytes(b"foreign\x00bytes\n")
        before = {f: f.read_bytes() for f in old_names}
        result = create(self.root)
        self.assertEqual(result["state"], "created", result)
        for f, data in before.items():
            self.assertEqual(f.read_bytes(), data, f)
        with self.fail_nth_replace(3):
            self.assertEqual(create(self.root, "c.example")["state"], "failed-rolled-back")
        for f, data in before.items():
            self.assertEqual(f.read_bytes(), data, f)

    def test_symlink_at_the_old_predictable_name_is_neither_followed_nor_removed(self):
        for name in ("..gitignore.zw-tmp", ".gitignore.zw-tmp"):
            (self.root / name).symlink_to(self.outside)
        result = create(self.root)
        self.assertEqual(result["state"], "created", result)
        self.assertEqual(self.outside.read_text(), "outside\n")
        for name in ("..gitignore.zw-tmp", ".gitignore.zw-tmp"):
            self.assertTrue((self.root / name).is_symlink())
            self.assertEqual(os.readlink(self.root / name), str(self.outside))
        with self.fail_nth_replace(2):
            create(self.root, "c.example")
        self.assertEqual(self.outside.read_text(), "outside\n")
        self.assertTrue((self.root / "..gitignore.zw-tmp").is_symlink())

    def test_symlink_in_the_site_folder_target_is_not_written_through(self):
        # the staging file of a rollback restore must not follow a link either
        (self.root / ".gitignore").write_text("keep\n")
        (self.root / ".gitignore.zw-tmp").symlink_to(self.outside)
        with self.fail_nth_replace(file_writes(self.root) - 1):
            result = create(self.root)
        self.assertEqual(result["state"], "failed-rolled-back", result)
        self.assertEqual((self.root / ".gitignore").read_text(), "keep\n")
        self.assertEqual(self.outside.read_text(), "outside\n")
        self.assertEqual(tmp_leftovers(self.root), [".gitignore.zw-tmp"])

    def test_staging_files_are_created_exclusively_with_unpredictable_names(self):
        seen = []
        real = static_setup.tempfile.mkstemp

        def spy(*a, **kw):
            fd, name = real(*a, **kw)
            seen.append((name, os.fstat(fd).st_mode & 0o777))
            return fd, name

        with mock.patch.object(static_setup.tempfile, "mkstemp", spy):
            create(self.root)
        self.assertGreater(len(seen), 40)
        self.assertEqual(len({n for n, _ in seen}), len(seen))
        self.assertTrue(all(n.endswith(".zw-tmp") for n, _ in seen))
        self.assertFalse(tmp_leftovers(self.root))
        mode = (self.root / ".project" / "specs" / "website.json").stat().st_mode & 0o777
        mask = os.umask(0)
        os.umask(mask)
        self.assertEqual(mode, 0o666 & ~mask)

    def test_existing_file_keeps_its_mode(self):
        (self.root / ".gitignore").write_text("keep\n")
        os.chmod(self.root / ".gitignore", 0o640)
        create(self.root)
        self.assertEqual((self.root / ".gitignore").stat().st_mode & 0o777, 0o640)

    def test_write_and_rename_failures_leave_no_own_tmp_file_and_restore_state(self):
        (self.root / ".gitignore").write_text("keep\n")
        foreign = self.root / ".gitignore.zw-tmp"
        foreign.write_bytes(b"foreign\n")
        before = h.snapshot(self.root)
        total = file_writes(self.root)
        for n in (1, 5, 30, total - 1, total):
            with self.fail_nth_replace(n):
                result = create(self.root)
            self.assertEqual(result["state"], "failed-rolled-back", (n, result))
            self.assertEqual(h.snapshot(self.root), before, n)
        real, count = static_setup._write_all, []

        def failing_write(fd, data):
            count.append(1)
            if len(count) == 10:
                raise OSError("injected write failure")
            return real(fd, data)

        with mock.patch.object(static_setup, "_write", failing_write):
            result = create(self.root)
        self.assertEqual(result["state"], "failed-rolled-back", result)
        self.assertEqual(h.snapshot(self.root), before)

    def test_failing_restore_cleans_its_own_tmp_file_and_reports_partial(self):
        (self.root / ".gitignore").write_text("keep\n")
        with (
            self.fail_nth_replace(file_writes(self.root) - 1),
            mock.patch.object(static_setup, "_restore", side_effect=OSError("injected: restore")),
        ):
            result = create(self.root)
        self.assertEqual(result["state"], "failed-partial", result)
        self.assertFalse(tmp_leftovers(self.root))
        self.assertTrue(any(".gitignore" in r for r in result["remaining"]), result["remaining"])


if __name__ == "__main__":
    unittest.main()
