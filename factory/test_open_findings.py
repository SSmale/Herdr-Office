import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guard
import signoff
import timer
import watch


class ManagerAlone(unittest.TestCase):
    def test_a_floor_with_only_its_manager_is_a_team(self):
        self.assertEqual(timer.team([], "idle"), ["idle"])
        self.assertEqual(timer.team([], None), [])
        self.assertEqual(timer.team(["working"], None), ["working"])
        self.assertEqual(timer.team(["done"], "idle"), ["done"])


class SignOff(unittest.TestCase):
    def test_signs_only_the_commit_that_was_tested(self):
        head = "0123456789abcdef"
        self.assertTrue(signoff.is_head("0123456", head))
        self.assertTrue(signoff.is_head(head, head))
        for tested in ("", "012", "fffffff"):
            self.assertFalse(signoff.is_head(tested, head))


class MergeAfterCd(unittest.TestCase):
    def refusal(self, command):
        return guard.refusal(command, True, green=lambda *a: True)

    def test_a_merge_after_cd_must_name_the_repository(self):
        self.assertIn("-R", self.refusal("cd ../other && glab mr merge 5"))
        self.assertIsNone(self.refusal("cd ../other && glab mr merge 5 -R g/app"))
        self.assertIsNone(self.refusal("glab mr merge 5"))
        self.assertIsNone(self.refusal("cd ../other && glab mr view 5"))

    def test_the_refusal_names_pipe_redirect_and_yes(self):
        for command in ("glab mr merge -y", "glab mr merge 5 6 --yes", "glab mr merge"):
            self.assertIn("nothing after it (no 2>&1, | tail, --yes/-y", self.refusal(command), command)


class GitHub(unittest.TestCase):
    def read(self, state="OPEN", checks=()):
        return watch.from_github({"state": state, "title": "T", "headRefOid": "abc", "statusCheckRollup": list(checks)})

    def test_checks_become_one_pipeline(self):
        ok = {"status": "COMPLETED", "conclusion": "SUCCESS"}
        self.assertEqual(self.read(checks=[ok, {"state": "SUCCESS"}])["head_pipeline"]["status"], "success")
        self.assertEqual(self.read(checks=[ok, {"status": "COMPLETED", "conclusion": "FAILURE"}])["head_pipeline"]["status"], "failed")
        self.assertEqual(self.read(checks=[ok, {"status": "IN_PROGRESS", "conclusion": ""}])["head_pipeline"]["status"], "running")
        self.assertIsNone(self.read()["head_pipeline"])
        self.assertEqual(self.read("MERGED")["state"], "merged")
        self.assertEqual(self.read("CLOSED")["state"], "closed")


if __name__ == "__main__":
    unittest.main()
