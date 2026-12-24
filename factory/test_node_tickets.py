"""Up, Down, Park and Comment on a node floor's ticket reach the node's file (FA-080). The fake runner runs the node's
`sh -c` for real, in a temporary folder that stands for the node checkout."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import board
import remote
import reorder

TEXT = "---\nid: {i}\ntitle: T\nstatus: ready\npriority: {n}\n---\n## Why\nWhy.\n\n## Out of scope\nNone.\n"


class NodeTickets(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.node = self.root / "node"
        self.local = self.root / "factory"
        self.floor = {"id": "nf", "machine": "vps", "checkout": str(self.node)}
        (self.local / "my").mkdir(parents=True)
        (self.local / "my" / "floors.json").write_text(json.dumps({"floors": [self.floor]}))
        (self.local / "state").mkdir()
        items = []
        for n, i in enumerate(("N-1", "N-2"), 1):
            for base in (self.node, self.local / "state" / "nf" / "mirror"):
                (base / "docs" / "tickets").mkdir(parents=True, exist_ok=True)
                (base / "docs" / "tickets" / f"{i}.md").write_text(TEXT.format(i=i, n=n))
            items.append({"id": i, "floor": "nf", "group": "", "order": 999, "priority": n, "lane": "ready",
                          "file": str(self.local / "state" / "nf" / "mirror" / "docs" / "tickets" / f"{i}.md")})
        (self.local / "state" / "tickets-nf.json").write_text(json.dumps([{"name": "Now", "tickets": items}]))
        self.calls = []
        self.up = True
        for patcher in (mock.patch.object(board, "FACTORY", self.local), mock.patch.object(remote, "FACTORY", self.local),
                        mock.patch.object(board, "write_ticket_list")):
            patcher.start()
            self.addCleanup(patcher.stop)

    def runner(self, argv):
        self.calls.append(argv)
        if not self.up:
            return None
        done = subprocess.run(argv[argv.index("sh"):], capture_output=True, text=True)
        return done.stdout if done.returncode == 0 else None

    def both(self, name):
        return ((self.node / "docs" / "tickets" / name).read_text(),
                (self.local / "state" / "nf" / "mirror" / "docs" / "tickets" / name).read_text())

    def go(self, *args):
        said = []
        return reorder.run(list(args), said.append, self.runner), " ".join(said)

    def test_down_changes_the_nodes_file_then_the_copy(self):
        code, _ = self.go("down", "N-1")
        self.assertEqual(code, 0)
        for text in self.both("N-1.md"):
            self.assertIn("priority: 2", text)
        for text in self.both("N-2.md"):
            self.assertIn("priority: 1", text)
        self.assertTrue(all(c[:3] == ["exec", "--on", "vps"] for c in self.calls))

    def test_up_moves_the_other_way(self):
        self.assertEqual(self.go("up", "N-2")[0], 0)
        self.assertIn("priority: 1", self.both("N-2.md")[0])

    def test_park_sets_later_on_the_node_and_in_the_copy(self):
        self.assertEqual(self.go("park", "N-1")[0], 0)
        for text in self.both("N-1.md"):
            self.assertIn("status: later", text)

    def test_comment_is_added_under_comments_on_the_node_and_in_the_copy(self):
        self.assertEqual(self.go("comment", "N-1", "needs", "a", "login")[0], 0)
        for text in self.both("N-1.md"):
            self.assertTrue(text.endswith("None.\n\n## Comments\n- needs a login\n"), text)
        self.go("comment", "N-1", "second")
        for text in self.both("N-1.md"):
            self.assertTrue(text.endswith("## Comments\n- needs a login\n- second\n"), text)

    def test_a_comment_goes_inside_an_existing_comments_section(self):
        for base in (self.node, self.local / "state" / "nf" / "mirror"):
            p = base / "docs" / "tickets" / "N-1.md"
            p.write_text(p.read_text() + "\n## Comments\n- one\n\n## After\nx\n")
        self.go("comment", "N-1", "two")
        for text in self.both("N-1.md"):
            self.assertIn("## Comments\n- one\n- two\n\n## After\nx\n", text)

    def test_an_unreachable_node_says_so_and_leaves_the_copy_alone(self):
        self.up = False
        before = self.both("N-1.md")
        for args in (("down", "N-1"), ("park", "N-1"), ("comment", "N-1", "hi")):
            code, said = self.go(*args)
            self.assertEqual(code, 1)
            self.assertIn("unreachable", said)
        self.assertEqual(self.both("N-1.md"), before)

    def test_a_local_floor_is_written_directly_and_never_calls_hc(self):
        (self.local / "my" / "floors.json").write_text(json.dumps({"floors": [{"id": "nf", "path": str(self.node)}]}))
        self.assertEqual(self.go("down", "N-1")[0], 0)
        self.assertEqual(self.calls, [])
        self.assertIn("priority: 2", self.both("N-1.md")[1])
        self.assertIn("priority: 1", self.both("N-1.md")[0])  # the node folder here is untouched
        code, said = self.go("comment", "N-1", "x")
        self.assertEqual(code, 1)

    def test_a_gitea_floor_is_refused(self):
        self.floor["gitea"] = True
        (self.local / "my" / "floors.json").write_text(json.dumps({"floors": [self.floor]}))
        code, said = self.go("park", "N-1")
        self.assertEqual(code, 1)
        self.assertIn("Gitea", said)


if __name__ == "__main__":
    unittest.main()
