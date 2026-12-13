import tempfile
import unittest
from pathlib import Path
from unittest import mock

import board
import reorder
from test_board import put, repo

TEXT = "---\nid: {i}\ntitle: T\nstatus: ready\n{extra}---\n## Why\nWhy {i}.\n"


class Reorder(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def sections(self, *specs):
        tickets = []
        for i, group, order in specs:
            p = Path(self.dir.name) / f"{i}.md"
            p.write_text(TEXT.format(i=i, extra=(f"epic: {group}\n" if group else "") + (f"order: {order}\n" if order else "")))
            item = board.ticket(p.read_text())
            tickets.append({"id": i, "group": item.get("group", ""), "order": int(item.get("order", 999)), "file": str(p)})
        return [{"name": "Backlog", "tickets": tickets}]

    def test_front_matter_reads_epic_group_and_order(self):
        got = board.ticket("---\nid: A-1\nstatus: ready\ngroup: Search\norder: 3\n---\n")
        self.assertEqual((got["group"], got["order"]), ("Search", "3"))
        self.assertEqual(board.ticket("---\nid: A-1\nstatus: ready\nepic: Map\n---\n")["group"], "Map")

    def test_down_swaps_with_the_next_in_the_group_and_writes_only_the_order_line(self):
        sections = self.sections(("A-1", "e", 1), ("A-2", "e", 2), ("A-3", "e", 3))
        files = [t["file"] for t in sections[0]["tickets"]]
        before = Path(files[0]).read_text()
        for path, n in reorder.move(sections, "A-1", "down"):
            reorder.set_order(path, n)
        self.assertEqual(Path(files[0]).read_text(), before.replace("order: 1", "order: 2"))
        self.assertIn("order: 1", Path(files[1]).read_text())
        self.assertIn("order: 3", Path(files[2]).read_text())

    def test_unordered_tickets_get_numbers_and_the_ungrouped_ones_stay_apart(self):
        sections = self.sections(("A-1", "e", None), ("A-2", "e", None), ("B-1", "", None))
        files = [t["file"] for t in sections[0]["tickets"]]
        got = dict(reorder.move(sections, "A-2", "up"))
        self.assertEqual((got[files[1]], got[files[0]]), (1, 2))
        self.assertNotIn(files[2], got)
        reorder.set_order(files[1], 1)
        self.assertIn("order: 1\n---", Path(files[1]).read_text())

    def test_nothing_moves_past_the_edge_of_a_group(self):
        sections = self.sections(("A-1", "e", 1), ("A-2", "e", 2))
        self.assertEqual(reorder.move(sections, "A-1", "up"), [])
        self.assertEqual(reorder.move(sections, "A-2", "down"), [])
        self.assertEqual(reorder.move(sections, "Z-9", "down"), [])

    @mock.patch.object(board, "own_tickets", return_value=[])  # the building's own tickets must not leak in
    def test_the_list_orders_a_group_by_order_puts_ungrouped_last_and_shows_a_new_order_from_disk(self, _own):
        root = repo(self)
        for i, extra in (("A-1", "epic: e\norder: 2\n"), ("A-2", "epic: e\norder: 1\n"), ("A-3", "")):
            put(root, f"docs/tickets/{i}.md", TEXT.format(i=i, extra=extra))
        floors = [{"id": "a", "path": str(root)}]
        ids = lambda: [t["id"] for s in board.ticket_list(floors) if s["name"] == "Backlog" for t in s["tickets"]]
        self.assertEqual(ids(), ["A-2", "A-1", "A-3"])
        reorder.set_order(root / "docs/tickets/A-2.md", 5)  # the working file, not yet committed
        self.assertEqual(ids(), ["A-1", "A-2", "A-3"])

    @mock.patch.object(board, "own_tickets", return_value=[])
    def test_moving_a_ticket_changes_only_its_order_lines_end_to_end(self, _own):
        root = repo(self)
        for i, order in (("A-1", 1), ("A-2", 2), ("A-3", 3)):
            put(root, f"docs/tickets/{i}.md", TEXT.format(i=i, extra=f"epic: e\norder: {order}\n"))
        floors = [{"id": "a", "path": str(root)}]
        before = {i: (root / f"docs/tickets/{i}.md").read_text() for i in ("A-1", "A-2", "A-3")}
        changes = reorder.move(board.ticket_list(floors), "A-1", "down")
        self.assertEqual([n for _, n in changes], [1, 2])
        for path, number in changes:
            reorder.set_order(path, number)
        after = {i: (root / f"docs/tickets/{i}.md").read_text() for i in before}
        self.assertEqual(after["A-3"], before["A-3"])
        for i, order in (("A-1", 2), ("A-2", 1)):
            self.assertEqual(after[i], before[i].replace(f"order: {before[i].split('order: ')[1].split()[0]}", f"order: {order}"))
        ids = [t["id"] for s in board.ticket_list(floors) if s["name"] == "Backlog" for t in s["tickets"]]
        self.assertEqual(ids, ["A-2", "A-1", "A-3"])


if __name__ == "__main__":
    unittest.main()
