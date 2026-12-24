import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

import prune_branches as p


def git(cwd, *a):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True, capture_output=True)


def commit(cwd, name, text="x"):
    (Path(cwd) / name).write_text(text)
    git(cwd, "add", name)
    git(cwd, "commit", "-qm", name)


def heads(cwd):
    return set(p.refs(cwd, "refs/heads"))


class Prune(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        git(t, "init", "-q", "--bare", "-b", "main", "origin.git")
        git(t, "clone", "-q", "origin.git", "w")
        self.w = t / "w"
        commit(self.w, "base")
        git(self.w, "push", "-q", "origin", "main")
        self.addCleanup(self.tmp.cleanup)

    def branch(self, name, n=1):
        git(self.w, "checkout", "-q", "-b", name, "main")
        for i in range(n):
            commit(self.w, f"{name}{i}", name + str(i))

    def land(self, how, name):
        git(self.w, "checkout", "-q", "main")
        if how == "ancestor":
            git(self.w, "merge", "-q", "--no-ff", "-m", "m", name)
        elif how == "squash":
            git(self.w, "merge", "-q", "--squash", name)
            git(self.w, "commit", "-qm", "squash " + name)
        else:  # rebase: copies of each commit on top of main
            git(self.w, "cherry-pick", f"main..{name}")
        git(self.w, "push", "-q", "origin", "main")

    def cands(self, current="main", busy=()):
        git(self.w, "fetch", "-q", "origin")
        return p.local_candidates(self.w, current, set(busy))

    def test_ancestor_squash_and_rebase_merges_count_unmerged_does_not(self):
        for name in ("anc", "sq", "reb", "open"):
            self.branch(name, 2)
        for how, name in (("ancestor", "anc"), ("squash", "sq"), ("rebase", "reb")):
            self.land(how, name)
        self.assertEqual(self.cands(), ["anc", "reb", "sq"])

    def test_current_worktree_and_main_are_kept(self):
        self.branch("cur")
        self.branch("wt")
        self.land("ancestor", "cur")
        self.land("ancestor", "wt")
        self.assertEqual(self.cands(current="cur", busy={"wt"}), [])

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = p.main([*args, str(self.w)])
        return code, out.getvalue()

    def test_dry_run_changes_nothing_apply_deletes_only_merged(self):
        self.branch("done")
        self.branch("wip")
        self.land("squash", "done")
        git(self.w, "checkout", "-q", "main")
        before = heads(self.w)
        code, out = self.run_main()
        self.assertEqual((code, heads(self.w)), (0, before))
        self.assertIn("would delete local done", out)
        self.assertNotIn("wip", out)
        self.run_main("--apply")
        self.assertEqual(heads(self.w), before - {"done"})

    def test_refuses_without_origin_main(self):
        git(self.w, "remote", "remove", "origin")
        code, _ = self.run_main("--apply")
        self.assertEqual(code, 1)

    def test_remote_needs_merged_unchanged_and_no_open_pull_request(self):
        tips = {"main": "0", "a": "1", "grew": "2", "reopened": "1", "never": "3", "cur": "1"}
        merged = {"a": "1", "grew": "1", "reopened": "1", "cur": "1", "main": "0"}
        self.assertEqual(p.remote_candidates(tips, merged, {"reopened": "1"}, "cur", set()), ["a"])


if __name__ == "__main__":
    unittest.main()
