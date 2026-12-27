import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import floor_rules as fr


def cells(entry, pace="steady"):
    return fr.cells(entry, pace)


class FloorRules(unittest.TestCase):
    def test_local_floor(self):
        c = cells({"id": "a", "local": True, "merge": False})
        self.assertEqual((c["repo"], c["tool"], c["push"], c["merge"]), ("local", "claude", "nobody", "the human"))
        self.assertEqual((c["approval"], c["green"], c["cm"], c["pace"]), ("yes", "n/a", "no", "steady"))

    def test_local_floor_with_merge(self):
        c = cells({"id": "a", "local": True, "merge": True, "roles": ["DEV", "CM"]})
        self.assertEqual((c["merge"], c["approval"], c["green"], c["cm"]), ("manager", "no", "no", "yes"))

    def test_github_branch_push(self):
        c = cells({"id": "a", "gh_repo": "o/n", "push": "branches", "agent": "codex", "force_push": True})
        self.assertEqual((c["repo"], c["tool"], c["push"]), ("GitHub", "codex", "branches with force"))
        self.assertEqual(cells({"id": "a", "gh_repo": "o/n", "push": "branches"})["push"], "branches only")

    def test_github_merging_floor(self):
        c = cells({"id": "a", "gh_repo": "o/n", "push": "branches", "merge_token": "keychain:x"})
        self.assertEqual((c["merge"], c["approval"], c["green"]), ("manager", "no", "yes"))

    def test_gitlab_and_gitea(self):
        g = cells({"id": "a", "gitlab": True, "push": "branches", "merge": True})
        self.assertEqual((g["repo"], g["merge"], g["approval"], g["green"]), ("GitLab", "manager", "yes", "yes"))
        self.assertEqual(cells({"id": "a", "gitea": True, "push": "branches"})["repo"], "Gitea")

    def test_machine_floor(self):
        self.assertEqual(cells({"id": "a", "machine": "box", "gh_repo": "o/n"})["repo"], "GitHub on machine box")

    def test_no_push(self):
        self.assertEqual(cells({"id": "a", "push": False, "force_push": True})["push"], "nobody")

    def test_human_gate_off(self):
        self.assertEqual(cells({"id": "a", "merge": True, "local": True, "human_gate": False})["approval"], "no")

    def test_unknown(self):
        c = cells({"id": "a", "push": "weird", "agent": "gemini", "roles": "x"}, None)
        self.assertEqual((c["repo"], c["tool"], c["push"], c["cm"], c["pace"]), ("unknown",) * 5)

    def test_nothing_secret(self):
        entry = {"id": "a", "path": "/Users/someone/proj", "gh_repo": "o/n", "gh_token": "keychain:herdr-gh-a",
                 "merge_token": "keychain:herdr-merge-a", "glab_token": "keychain:y", "ssh_key": "/Users/someone/.ssh/k",
                 "push": "branches"}
        text = json.dumps(fr.table({"floors": [entry]}, {"floors": {"a": {"pace": "slow"}}}))
        for bad in ("keychain", "/Users", "token", "someone", ".ssh"):
            self.assertNotIn(bad, text)

    def test_table_takes_pace_from_budget(self):
        rows = fr.table({"floors": [{"id": "a", "local": True}, {"id": "b", "local": True}]}, {"floors": {"a": {"pace": "fast"}}})
        self.assertEqual([(r["id"], r["pace"]) for r in rows], [("a", "fast"), ("b", "unknown")])
        self.assertEqual(fr.table(None, {}), [])


if __name__ == "__main__":
    unittest.main()
