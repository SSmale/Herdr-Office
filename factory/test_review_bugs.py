import tempfile
import time
import unittest
from pathlib import Path

import board
import budget
import desk
import todo


class ReviewBugs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_ticking_1_leaves_12_open(self):
        state = self.dir / "state" / "f"
        state.mkdir(parents=True)
        (state / "todos.md").write_text("- [ ] dev: Merge !12\n- [ ] dev: Merge !1\n")
        desk.tick(self.dir, {"floor": "f", "line": "- [ ] dev: Merge !1"}, "todos.md")
        self.assertEqual((state / "todos.md").read_text(), "- [ ] dev: Merge !12\n- [x] dev: Merge !1\n")

    def test_the_humans_messages_reach_the_board(self):
        desk.post(self.dir, "f", "add a cat", lambda *a: True, time.time())
        old, board.FACTORY = board.FACTORY, self.dir
        self.addCleanup(setattr, board, "FACTORY", old)
        self.assertEqual([t["title"] for t in board.sent("f")], ["add a cat"])

    def test_each_floor_has_its_own_board_file(self):
        boards = [{"id": "a", "name": "A", "doing": [], "todo": [{"id": "A-1", "title": "one", "status": "todo"}], "done": []},
                  {"id": "b", "name": "B", "doing": [], "todo": [{"id": "B-1", "title": "two", "status": "todo"}], "done": []}]
        board.write_markdown(boards, self.dir / "state")
        mine = (self.dir / "state" / "board-a.md").read_text()
        self.assertIn("A-1", mine)
        self.assertNotIn("B-1", mine)
        self.assertIn("B-1", (self.dir / "state" / "board.md").read_text())

    def test_allotted_nothing_means_nothing(self):
        config = {"floors": {"f": {"opus_daily_tokens": 100}}}
        allocation = {"at": 1000, "opus": {"f": 0}}
        self.assertFalse(budget.opus("f", config, {}, allocation, 1000)[0])

    def test_only_todays_tokens_count(self):
        data = {"date": "2000-01-01", "floors": {"f": {"opus": 9}}}
        self.assertEqual(budget.todays(data), {})

    def test_another_number_is_another_task(self):
        todo.add(self.dir, "dev", "Merge request 41 | why | steps | result")
        self.assertIsNone(todo.listed(self.dir, "Merge request 57 | why | steps | result"))
        self.assertIsNotNone(todo.listed(self.dir, "Merge request 41 | other | x | y"))


if __name__ == "__main__":
    unittest.main()
