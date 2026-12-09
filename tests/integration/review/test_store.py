"""Protection of the website state folder: one file, symlinks, damaged work lists, locks and concurrent updates.

Ported from the source suite; fixtures fictional."""

import hashlib
import os
import unittest
from pathlib import Path
from unittest import mock

import audit_commands as audit
import store
import worklist as wl
from messages_base import Failure

from tests.support import review_helpers as h


def tree(root: Path) -> dict:
    """Content hash of every file outside .git, build outputs and the project state."""
    out = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if (
            p.is_dir()
            or rel.startswith(".git/")
            or "/dist/" in rel
            or "/node_modules/" in rel
            or rel.startswith(".project/sites")
        ):
            continue
        out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


class Protection(h.AuditCase):
    def test_audit_writes_only_the_one_file(self):
        before = tree(self.root)
        self.audit()
        self.audit(minutes=1)
        self.assertEqual(tree(self.root), before)
        self.assertEqual([p.name for p in self.state_dir().rglob("*")], ["optimize.json"])
        self.assertFalse((self.root / ".project" / "reports").exists())

    def test_symlinked_state_folder_is_refused(self):
        outside = self.tmp / "elsewhere"
        outside.mkdir()
        os.makedirs(self.state_dir().parent)
        os.symlink(outside, self.state_dir())
        with self.assertRaises(Failure) as ctx:
            self.audit()
        self.assertEqual(ctx.exception.code, "REPORT_LINK")
        self.assertEqual(list(outside.iterdir()), [])
        self.assertEqual(self.npm_calls(), [])

    def test_symlinked_work_list_is_refused(self):
        self.state_dir().mkdir(parents=True)
        target = self.tmp / "target.json"
        target.write_text("keep")
        os.symlink(target, self.optimize_file())
        with self.assertRaises(Failure):
            self.audit()
        self.assertEqual(target.read_text(), "keep")

    def test_symlinked_project_folder_is_refused(self):
        real = self.tmp / "real-project"
        self.state_dir().parent.mkdir(parents=True)
        os.rename(self.state_dir().parent, real)
        os.symlink(real, self.state_dir().parent)
        with self.assertRaises(Failure):
            self.audit()

    def test_site_name_cannot_traverse(self):
        for bad in ("../x", "a/b", "", ".hidden", "A B", "a..b"):
            with self.assertRaises(Failure, msg=bad):
                store.site_root(self.root, bad)

    def test_other_files_and_earlier_reports_stay_untouched_and_are_not_read(self):
        self.state_dir().mkdir(parents=True)
        (self.state_dir() / "brief.json").write_text("foreign")
        earlier = self.root / ".project" / "reports" / "fx.test"
        (earlier / "review").mkdir(parents=True)
        (earlier / "review.md").write_text("not a work list")
        (earlier / "review" / "20260101-000000.md").write_text("old")
        self.audit()
        self.assertEqual((self.state_dir() / "brief.json").read_text(), "foreign")
        self.assertEqual((earlier / "review.md").read_text(), "not a work list")
        self.assertEqual((earlier / "review" / "20260101-000000.md").read_text(), "old")

    def test_interrupted_replace_keeps_old_worklist_and_leaves_no_temp(self):
        self.audit()
        old = self.stored()
        with mock.patch("os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                self.decide(["SEO-001"], "approved")
        self.assertEqual(self.stored(), old)
        self.assertEqual([p.name for p in self.state_dir().iterdir()], ["optimize.json"])
        self.assertEqual(self.finding("SEO-001")["status"], "proposed")


class DamagedWorklist(h.AuditCase):
    def test_garbage_stops_before_anything_is_built_and_is_not_overwritten(self):
        self.state_dir().mkdir(parents=True)
        self.optimize_file().write_text("this is not a work list\n")
        with self.assertRaises(Failure) as ctx:
            self.audit()
        self.assertEqual(ctx.exception.code, "WORKLIST_DAMAGED")
        self.assertEqual(self.optimize_file().read_text(), "this is not a work list\n")
        self.assertEqual(self.npm_calls(), [])

    def test_a_hand_edit_is_detected_and_decisions_are_not_overwritten(self):
        self.audit()
        text = self.optimize_file().read_text()
        edited = text.replace('"status": "proposed"', '"status": "approved"', 1)
        self.assertNotEqual(edited, text)
        self.optimize_file().write_text(edited)
        for call in (lambda: self.audit(minutes=1), lambda: self.decide(["SEO-002"], "wont-do")):
            with self.assertRaises(Failure) as ctx:
                call()
            self.assertEqual(ctx.exception.code, "WORKLIST_EDITED")
        self.assertEqual(self.optimize_file().read_text(), edited)

    def test_worklist_of_another_site_is_refused(self):
        self.audit()
        state = self.state()
        state["site"] = "other.test"
        self.optimize_file().write_text(wl.render(state))
        with self.assertRaises(Failure) as ctx:
            self.audit(minutes=1)
        self.assertEqual(ctx.exception.code, "WORKLIST_OTHER_SITE")

    def test_decide_without_worklist_stops(self):
        with self.assertRaises(Failure):
            self.decide(["SEO-001"], "approved")


class Concurrency(h.AuditCase):
    def test_existing_lock_blocks_commit_and_names_the_file(self):
        self.audit()
        before = self.stored()
        lock = self.state_dir() / store.LOCK
        lock.write_text("pid=1")
        with self.assertRaises(store.Conflict) as ctx:
            self.audit(minutes=1)
        self.assertEqual(
            (ctx.exception.code, ctx.exception.facts["path"]),
            ("WORKLIST_LOCKED", str(lock.resolve())),
        )
        self.assertEqual(self.stored(), before)
        self.assertEqual(lock.read_text(), "pid=1")
        with self.assertRaises(store.Conflict):
            self.decide(["SEO-001"], "approved")

    def test_decision_made_while_the_audit_ran_is_merged_not_overwritten(self):
        self.audit()

        def hook():
            return self.decide(["SEO-001"], "wont-do", reason="decided meanwhile")

        r = audit.do_audit(
            self.root,
            h.COMPONENT,
            npm=str(self.npm),
            now=self.now(2),
            hooks={"before_commit": hook},
        )
        self.assertTrue(r["rebased"])
        f = self.finding("SEO-001")
        self.assertEqual((f["status"], f["reason"]), ("wont-do", "decided meanwhile"))

    def test_a_second_writer_is_stopped_by_the_lock(self):
        self.audit()

        def meddle():
            self.decide(["SEO-001"], "deferred")

        with self.assertRaises(store.Conflict):
            audit.do_audit(
                self.root,
                h.COMPONENT,
                npm=str(self.npm),
                now=self.now(2),
                hooks={"before_replace": meddle},
            )
        self.assertEqual(self.finding("SEO-001")["status"], "proposed")
        self.assertFalse((self.state_dir() / store.LOCK).exists())

    def test_outside_edit_at_write_time_is_detected(self):
        self.audit()
        marker = self.optimize_file().read_text() + "\nextra\n"

        def meddle():
            self.optimize_file().write_text(marker)

        with self.assertRaises(store.Conflict) as ctx:
            audit.do_audit(
                self.root,
                h.COMPONENT,
                npm=str(self.npm),
                now=self.now(2),
                hooks={"before_replace": meddle},
            )
        self.assertEqual(ctx.exception.code, "WORKLIST_CHANGED")
        self.assertEqual(self.optimize_file().read_text(), marker)


if __name__ == "__main__":
    unittest.main()
