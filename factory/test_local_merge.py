"""FA-133: a local-merge floor's manager has one merge form; nothing else widens."""
import os
import subprocess
import unittest

import guard

GREEN = lambda *a: True
ROOT = os.path.realpath("/tmp/fa133-floor")
FLOOR = {"merge": True, "local": True, "path": ROOT}


def why(command, manager=True, floor=FLOOR):
    return guard.refusal(command, manager, green=GREEN, local_merge=guard.local_checkouts(floor))


class LocalMerge(unittest.TestCase):
    def test_the_one_form_passes(self):
        self.assertIsNone(why(f"git -C {ROOT} merge --no-edit feat/x-1"))

    def test_other_forms_are_refused(self):
        for c in (f"git -C {ROOT} merge --squash feat/x", f"git -C {ROOT} merge --no-edit -X theirs feat/x",
                  f"git -C {ROOT} merge --no-edit a b", f"git -C {ROOT} merge feat/x", f"git -C {ROOT} merge --no-edit --ff-only x",
                  f"git -C {ROOT}/../other merge --no-edit feat/x", "git -C /somewhere/else merge --no-edit feat/x",
                  f"git -C {ROOT} merge --no-edit -x", f"git -C {ROOT} merge --no-edit a..b", f"git -C {ROOT} merge --no-edit $B"):
            with self.subTest(c=c):
                self.assertIsNotNone(why(c))

    def test_only_the_manager(self):
        self.assertIsNotNone(why(f"git -C {ROOT} merge --no-edit feat/x", manager=False))

    def test_floor_without_both_settings_gets_nothing(self):
        for floor in ({**FLOOR, "local": False}, {**FLOOR, "merge": False}, {"path": ROOT}):
            self.assertEqual(guard.local_checkouts(floor), ())

    def test_start_floor_allows_only_that_floor(self):
        text = open(os.path.join(os.path.dirname(__file__), "start-floor.sh")).read()
        line = next(l for l in text.splitlines() if "git -C" in l and "merge --no-edit" in l)
        self.assertIn('"$role" != MGR', line)
        self.assertIn('"$merge" != yes', line)
        self.assertIn('"$local" != yes', line)
        self.assertEqual(text.count("merge --no-edit"), 1)

    def test_end_to_end_merge_in_a_sandbox_floor(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            repo = os.path.realpath(d)
            run = lambda *a: subprocess.run(["git", "-C", repo, *a], check=True, capture_output=True,
                                            env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@x"})
            run("init", "-q", "-b", "main"); run("commit", "-q", "--allow-empty", "-m", "a")
            run("checkout", "-q", "-b", "feat/t"); open(os.path.join(repo, "f"), "w").close(); run("add", "f"); run("commit", "-q", "-m", "b")
            run("checkout", "-q", "main"); run("commit", "-q", "--allow-empty", "-m", "c")
            command = f"git -C {repo} merge --no-edit feat/t"
            self.assertIsNone(why(command, floor={**FLOOR, "path": repo}))
            run("merge", "--no-edit", "feat/t")
            self.assertTrue(os.path.exists(os.path.join(repo, "f")))


if __name__ == "__main__":
    unittest.main()
