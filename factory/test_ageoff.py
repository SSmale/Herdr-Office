import os
import tempfile
import time
import unittest
from pathlib import Path

import ageoff

NOW = 1_000_000_000.0
DAY = 86400


def make(root, rel, days, text="x"):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    os.utime(p, (NOW - days * DAY, NOW - days * DAY))
    return p


class AgeoffTest(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.root = Path(self.t.name)
        self.state = self.root / "state"
        self.inbox = self.root / "inbox"
        self.addCleanup(self.t.cleanup)

    def go(self, fn, *a, **k):
        return fn("f1", *a, state=self.state, inbox=self.inbox, now=NOW, **k)

    def test_old_moves_keeps_path(self):
        make(self.state, "f1/chat/old.md", 40, "hello")
        make(self.inbox, "f1/msg.md", 45)
        self.go(ageoff.run)
        self.assertEqual((self.state / "archive/f1/chat/old.md").read_text(), "hello")
        self.assertTrue((self.state / "archive/f1/inbox/msg.md").exists())
        self.assertFalse((self.state / "f1/chat/old.md").exists())

    def test_fresh_and_protected_stay(self):
        make(self.state, "f1/chat/new.md", 5)
        make(self.state, "f1/handover.md", 90)
        make(self.state, "f1/dev/notes.md", 90)
        make(self.state, "f1/triage.json", 90)
        self.assertEqual(self.go(ageoff.plan), [])
        self.go(ageoff.run)
        self.assertTrue((self.state / "f1/handover.md").exists())
        self.assertTrue((self.state / "f1/triage.json").exists())

    def test_marked_done_moves_when_fresh(self):
        make(self.state, "f1/board-1.done.md", 1)
        self.assertEqual(len(self.go(ageoff.plan)), 1)

    def test_days_changes_what_moves(self):
        make(self.state, "f1/a.md", 40)
        self.assertEqual(len(self.go(ageoff.plan)), 1)
        self.assertEqual(self.go(ageoff.plan, days=60), [])
        self.assertEqual(ageoff.DEFAULT_DAYS, 30)

    def test_plan_and_run_agree_and_log_and_restore(self):
        make(self.state, "f1/a.md", 40)
        make(self.state, "f1/b/c.txt", 50)
        planned = [r for r, _ in self.go(ageoff.plan)]
        moved = [r for r, _ in self.go(ageoff.run)]
        self.assertEqual(sorted(planned), sorted(moved))
        self.assertEqual(len((self.state / "f1/ageoff.log").read_text().splitlines()), 2)
        self.go(ageoff.restore, "a.md")
        self.assertTrue((self.state / "f1/a.md").exists())
        self.assertFalse((self.state / "archive/f1/a.md").exists())

    def test_nothing_deleted(self):
        make(self.state, "f1/a.md", 40, "keep")
        self.go(ageoff.run)
        files = [p.read_text() for p in self.root.rglob("a.md")]
        self.assertEqual(files, ["keep"])

    def test_failure_on_one_does_not_stop_others(self):
        make(self.state, "f1/a.md", 40)
        make(self.state, "f1/b.md", 40)
        real = ageoff.shutil.move
        def bad(src, dst):
            if str(src).endswith("a.md"):
                raise OSError("no")
            return real(src, dst)
        ageoff.shutil.move = bad
        try:
            self.go(ageoff.run)
        finally:
            ageoff.shutil.move = real
        self.assertTrue((self.state / "f1/a.md").exists())
        self.assertTrue((self.state / "archive/f1/b.md").exists())
        self.assertIn("failed", (self.state / "f1/ageoff.log").read_text())

    def test_done_tickets_listed_as_candidates(self):
        tickets = self.root / "tickets"
        make(tickets, "FA-1.md", 40, "---\nstatus: done\n---\n")
        make(tickets, "FA-2.md", 40, "---\nstatus: ready\n---\n")
        self.assertEqual([p.name for p in ageoff.old_tickets(tickets, 30, NOW)], ["FA-1.md"])

    def test_roles_do_not_name_archive(self):
        for f in (Path(__file__).parent / "roles").rglob("*"):
            if f.is_file():
                self.assertNotIn("state/archive", f.read_text(errors="ignore"), f)


if __name__ == "__main__":
    unittest.main()
