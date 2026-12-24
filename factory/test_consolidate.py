import json
import tempfile
import unittest
from pathlib import Path

import consolidate

FLOOR = {"id": "alpha", "machine": "node1", "checkout": "/w/alpha", "node_factory": "/f/factory", "gitea": True, "roles": ["BA", "DEV"]}
ISSUE = [{"index": 1, "title": "T-1: x", "body": "---\nid: T-1\ntitle: x\nstatus: todo\n---\nWhy\n", "labels": [], "assignees": [], "state": "open"}]


def fake(status="", unpushed="", files=("T-1",), issues=ISSUE, calls=None):
    def run(argv):
        if calls is not None:
            calls.append(argv)
        script = argv[-1]
        if "tea" in argv:
            return json.dumps(issues)
        if "git status" in script:
            return status
        if "git log" in script:
            return unpushed
        if "docs/tickets" in script and "FILE" in script:
            return "".join(f"=====FILE docs/tickets/{n}.md\n---\nid: {n}\n---\n" for n in files)
        return ""
    return run


class Check(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.local = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def why(self, run):
        return consolidate.check(FLOOR, run, self.local)

    def test_a_clean_floor_passes(self):
        self.assertEqual(self.why(fake()), [])

    def test_a_dirty_tree_fails(self):
        self.assertIn("uncommitted", self.why(fake(status=" M a.py\n?? b\n"))[0])

    def test_an_unpushed_commit_fails(self):
        self.assertIn("not pushed", self.why(fake(unpushed="abc1234 wip\n"))[0])

    def test_a_ticket_missing_in_gitea_fails_and_is_named(self):
        got = self.why(fake(files=("T-1", "T-2")))
        self.assertEqual(len(got), 1)
        self.assertIn("T-2", got[0])

    def test_an_open_question_or_todo_fails(self):
        folder = self.local / "state" / "alpha"
        folder.mkdir(parents=True)
        (folder / "questions.md").write_text("- [ ] dev: which? | a | b\n- [x] dev: old\n")
        (folder / "todos.md").write_text("- [ ] ba: do it\n")
        got = self.why(fake())
        self.assertEqual(len(got), 2)
        self.assertIn("1 open question", got[0])
        self.assertIn("1 open to-do", got[1])

    def test_an_unreadable_node_fails_rather_than_passing(self):
        self.assertIn("nothing was checked", self.why(lambda argv: None)[0])


class Plan(unittest.TestCase):
    def test_the_steps_are_in_order_and_runs_nothing(self):
        steps = consolidate.plan(FLOOR, "node2")
        cmds = [c for _, c in steps]
        self.assertIn("consolidate.py check alpha", cmds[0])
        self.assertTrue(any("remote.py add node2 alpha /w/alpha" in c for c in cmds))
        self.assertTrue(any("remote.py start alpha BA DEV" in c for c in cmds))
        self.assertLess(next(i for i, c in enumerate(cmds) if "git push --mirror" in c), next(i for i, c in enumerate(cmds) if "remote.py add" in c))
        self.assertNotIn("rm ", " ".join(cmds))
        self.assertNotIn("volume rm", " ".join(cmds))

    def test_plan_takes_no_runner(self):
        import inspect
        self.assertEqual(list(inspect.signature(consolidate.plan).parameters), ["floor", "to_node"])


if __name__ == "__main__":
    unittest.main()
