import subprocess
import tempfile
import unittest
from pathlib import Path

import park
from test_checkouts import commit, git


class Park(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        origin, other, self.mine = root / "origin.git", root / "other", root / "mine"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(origin), str(other)], check=True, capture_output=True)
        git(other, "symbolic-ref", "HEAD", "refs/heads/main")
        commit(other, "a")
        git(other, "push", "-q", "origin", "main")
        subprocess.run(["git", "clone", "-q", str(origin), str(self.mine)], check=True)
        self.other = other

    def move_origin(self, name="b", text="x"):
        commit(self.other, name, text)
        git(self.other, "push", "-q", "origin", "main")

    def ok(self):
        self.assertEqual(git(self.mine, "rev-parse", "--abbrev-ref", "HEAD"), "main")
        self.assertEqual(git(self.mine, "status", "--porcelain"), "")
        self.assertEqual(git(self.mine, "rev-parse", "HEAD"), git(self.mine, "rev-parse", "origin/main"))

    def test_dirty_file_and_untracked_are_parked(self):
        self.move_origin()
        (self.mine / "a").write_text("changed")
        (self.mine / "new").write_text("n")
        (self.mine / ".git" / "info" / "exclude").write_text("secret\n")
        (self.mine / "secret").write_text("s")
        got = park.park(self.mine, "2026-01-02")
        self.assertEqual(got, "wip/2026-01-02")
        self.ok()
        self.assertEqual(git(self.mine, "show", "wip/2026-01-02:a"), "changed")
        self.assertEqual(git(self.mine, "show", "wip/2026-01-02:new"), "n")
        self.assertNotIn("secret", git(self.mine, "ls-tree", "-r", "--name-only", "wip/2026-01-02"))
        self.assertTrue((self.mine / "secret").exists())

    def test_local_only_commit_on_main_is_parked(self):
        commit(self.mine, "mine")
        self.move_origin()
        self.assertEqual(park.park(self.mine, "2026-01-02"), "wip/2026-01-02")
        self.ok()
        self.assertEqual(git(self.mine, "show", "wip/2026-01-02:mine"), "x")

    def test_local_only_commit_on_other_branch_is_parked(self):
        git(self.mine, "switch", "-q", "-c", "feat/x")
        commit(self.mine, "mine")
        (self.mine / "a").write_text("dirty")
        self.assertEqual(park.park(self.mine, "2026-01-02"), "wip/2026-01-02")
        self.ok()
        self.assertEqual(git(self.mine, "show", "wip/2026-01-02:a"), "dirty")
        self.assertEqual(git(self.mine, "show", "wip/2026-01-02:mine"), "x")

    def test_second_park_on_same_day_gets_a_new_name(self):
        (self.mine / "a").write_text("1")
        first = park.park(self.mine, "2026-01-02")
        (self.mine / "a").write_text("2")
        second = park.park(self.mine, "2026-01-02")
        self.assertNotEqual(first, second)
        self.assertTrue(second.startswith("wip/2026-01-02"))
        self.ok()

    def test_merged_leftover_branch_is_deleted(self):
        git(self.mine, "switch", "-q", "-c", "feat/done")
        self.move_origin()
        self.assertIsNone(park.park(self.mine, "2026-01-02"))
        self.ok()
        self.assertEqual(git(self.mine, "branch", "--list", "feat/done"), "")
        self.assertEqual(git(self.mine, "branch", "--list", "wip/*"), "")

    def test_clean_main_is_left_alone(self):
        self.assertIsNone(park.park(self.mine, "2026-01-02"))
        self.ok()

    def test_true_conflict_is_reported_and_nothing_changes(self):
        self.move_origin("c")
        # a merge in progress with unmerged paths cannot be parked safely
        git(self.mine, "switch", "-q", "-c", "feat/y")
        (self.mine / "a").write_text("y")
        git(self.mine, "commit", "-qam", "y")
        git(self.mine, "switch", "-q", "main")
        (self.mine / "a").write_text("m")
        git(self.mine, "commit", "-qam", "m")
        subprocess.run(["git", "-C", str(self.mine), "merge", "feat/y"], capture_output=True)
        got = park.park(self.mine, "2026-01-02")
        self.assertIsInstance(got, park.Conflict)
        self.assertEqual(git(self.mine, "branch", "--list", "wip/*"), "")
        self.assertEqual(git(self.mine, "rev-parse", "--abbrev-ref", "HEAD"), "main")


if __name__ == "__main__":
    unittest.main()
