import subprocess
import tempfile
import unittest
from pathlib import Path

import checkouts


def git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                          capture_output=True, text=True, check=True).stdout.strip()


def commit(folder, name, text="x"):
    (folder / name).write_text(text)
    git(folder, "add", name)
    git(folder, "commit", "-qm", name)


class Checkout(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.origin, self.other, self.mine = root / "origin.git", root / "other", root / "mine"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.other)], check=True, capture_output=True)
        git(self.other, "symbolic-ref", "HEAD", "refs/heads/main")
        commit(self.other, "a")
        git(self.other, "push", "-q", "origin", "main")
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.mine)], check=True)

    def move_origin(self, name="b"):
        commit(self.other, name)
        git(self.other, "push", "-q", "origin", "main")

    def head(self):
        return git(self.mine, "rev-parse", "--abbrev-ref", "HEAD")

    def test_main_that_is_behind_is_brought_up_to_date(self):
        self.move_origin()
        (self.mine / "a").write_text("mine, not committed")
        self.assertIsNone(checkouts.tidy(self.mine))
        self.assertTrue((self.mine / "b").exists())
        self.assertEqual((self.mine / "a").read_text(), "mine, not committed")

    def test_uncommitted_work_in_the_way_is_left_alone_and_reported(self):
        self.move_origin("a2")
        (self.mine / "a2").write_text("mine")
        self.assertIn("local changes", checkouts.tidy(self.mine))
        self.assertEqual((self.mine / "a2").read_text(), "mine")

    def test_a_finished_branch_is_swapped_for_main(self):
        git(self.mine, "switch", "-qc", "done-work")
        self.move_origin()
        self.assertIsNone(checkouts.tidy(self.mine))
        self.assertEqual(self.head(), "main")
        self.assertTrue((self.mine / "b").exists())

    def test_a_branch_with_its_own_work_stays_and_is_reported(self):
        git(self.mine, "switch", "-qc", "wip")
        commit(self.mine, "c")
        self.assertIn("wip", checkouts.tidy(self.mine))
        self.assertEqual(self.head(), "wip")

    def test_a_branch_with_changed_files_stays(self):
        git(self.mine, "switch", "-qc", "wip")
        self.move_origin()
        (self.mine / "a").write_text("changed")
        self.assertIn("wip", checkouts.tidy(self.mine))
        self.assertEqual(self.head(), "wip")

    def test_commits_on_main_that_are_nowhere_else_are_reported(self):
        commit(self.mine, "c")
        self.assertIn("1 commit", checkouts.tidy(self.mine))

    def test_commits_already_pushed_on_a_branch_are_waiting_for_a_merge_not_a_problem(self):
        commit(self.mine, "c")
        git(self.mine, "push", "-q", "origin", "main:for-review")
        self.move_origin()
        self.assertIsNone(checkouts.tidy(self.mine))

    def test_a_server_that_cannot_be_reached_is_reported(self):
        git(self.mine, "remote", "set-url", "origin", str(self.origin) + "-gone")
        self.assertIn("fetch", checkouts.tidy(self.mine))

    def test_only_a_changed_list_of_problems_is_told(self):
        self.assertEqual(checkouts.news({"a": ["x"], "b": []}, {}), ["a"])
        self.assertEqual(checkouts.news({"a": ["x"]}, {"a": ["x"]}), [])


if __name__ == "__main__":
    unittest.main()
