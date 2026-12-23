import subprocess
import sys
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


    def listed(self, name, *specs):
        """A section of tickets with `priority:` lines, as the list gives them (priority, then id)."""
        items = []
        for i, priority in specs:
            p = Path(self.dir.name) / f"{i}.md"
            p.write_text(TEXT.format(i=i, extra=f"priority: {priority}\n"))
            items.append({"id": i, "group": "", "order": 999, "priority": priority, "file": str(p)})
        return [{"name": name, "tickets": sorted(items, key=lambda t: (t["priority"], t["id"]))}]

    def test_down_in_now_and_next_swaps_the_priority_lines_in_the_files(self):
        for name in ("Now", "Next", "Doing", "Review"):
            sections = self.listed(name, (f"{name[0]}-1", 1), (f"{name[0]}-2", 2), (f"{name[0]}-3", 3))
            first, second, third = (t["file"] for t in sections[0]["tickets"])
            before = Path(first).read_text()
            changes = reorder.move(sections, f"{name[0]}-1", "down")
            self.assertEqual(sorted(n for _, n in changes), [1, 2], name)
            for path, n in changes:
                reorder.set_order(path, n, reorder.field_of(name))
            self.assertEqual(Path(first).read_text(), before.replace("priority: 1", "priority: 2"), name)
            self.assertIn("priority: 1\n", Path(second).read_text())
            self.assertIn("priority: 3\n", Path(third).read_text())
            self.assertNotIn("order:", Path(first).read_text())

    def test_tickets_sharing_a_priority_still_move_and_the_numbers_keep_rising(self):
        sections = self.listed("Now", ("N-1", 1), ("N-2", 1), ("N-3", 1))
        changes = dict(reorder.move(sections, "N-1", "down"))
        files = [t["file"] for t in sections[0]["tickets"]]
        self.assertEqual(changes, {files[0]: 2, files[2]: 3})  # N-2 keeps 1, so now sorts first

    def test_a_press_that_cannot_move_says_why(self):
        sections = self.listed("Now", ("N-1", 1), ("N-2", 2))
        self.assertEqual(reorder.move(sections, "N-1", "up"), [])
        self.assertIn("already first in Now", reorder.why_not(sections, "N-1", "up"))
        self.assertIn("already last in Now", reorder.why_not(sections, "N-2", "down"))
        self.assertIn("not in the ticket list", reorder.why_not(sections, "Z-9", "down"))
        self.assertIn("Done", reorder.why_not(self.listed("Done", ("D-1", 1)), "D-1", "down"))
        self.assertEqual(reorder.why_not(sections, "N-1", "down"), "")

    def test_the_script_exits_1_with_the_reason_instead_of_a_silent_ok(self):
        state = Path(self.dir.name) / "state"
        state.mkdir()
        (state / "tickets-a.json").write_text(__import__("json").dumps(self.listed("Now", ("N-1", 1), ("N-2", 2))))
        with mock.patch.object(board, "FACTORY", Path(self.dir.name)), mock.patch("builtins.print") as out:
            self.assertEqual(reorder.main(["up", "N-1"]), 1)
        self.assertIn("already first in Now", out.call_args[0][0])
        result = __import__("json").loads((state / "ticket-move.json").read_text())
        self.assertEqual((result["ok"], result["id"], result["way"]), (False, "N-1", "up"))
        self.assertIn("already first in Now", result["error"])
        with mock.patch.object(board, "FACTORY", Path(self.dir.name)), mock.patch.object(board, "write_ticket_list"):
            self.assertEqual(reorder.main(["down", "N-1"]), 0)
        result = __import__("json").loads((state / "ticket-move.json").read_text())
        self.assertEqual((result["ok"], result["error"]), (True, ""))

    @mock.patch.object(board, "own_tickets", return_value=[])
    def test_the_list_shows_a_changed_priority_from_the_working_file(self, _own):
        root = repo(self)
        for i, n in (("A-1", 1), ("A-2", 2)):
            put(root, f"docs/tickets/{i}.md", TEXT.format(i=i, extra=f"priority: {n}\n").replace("ready", "in progress"))
        floors = [{"id": "a", "path": str(root)}]
        ids = lambda: [t["id"] for s in board.ticket_list(floors) if s["name"] == "Doing" for t in s["tickets"]]
        self.assertEqual(ids(), ["A-1", "A-2"])
        reorder.set_order(root / "docs/tickets/A-1.md", 5, "priority")
        self.assertEqual(ids(), ["A-2", "A-1"])


    def test_it_runs_the_way_the_panel_runs_it_with_python_dash_i_from_another_folder(self):
        """`python3 -I` leaves the script's folder off sys.path, so `import board` must not depend on it."""
        root = Path(self.dir.name) / "factory"
        for name in ("reorder.py", "board.py"):
            (root).mkdir(exist_ok=True)
            (root / name).write_text((Path(__file__).parent / name).read_text())
        (root / "state").mkdir()
        (root / "my").mkdir()
        (root / "my" / "floors.json").write_text('{"floors": []}')
        tickets = self.listed("Now", ("N-1", 1), ("N-2", 2))
        (root / "state" / "tickets-a.json").write_text(__import__("json").dumps(tickets))
        first = tickets[0]["tickets"][0]["file"]
        elsewhere = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(elsewhere, ignore_errors=True))
        out = subprocess.run([sys.executable, "-I", str(root / "reorder.py"), "down", "N-1"], cwd=elsewhere, capture_output=True, text=True)
        self.assertEqual((out.returncode, out.stderr), (0, ""))
        self.assertIn("priority: 2", Path(first).read_text())


if __name__ == "__main__":
    unittest.main()


class Park(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def listed(self, *specs):
        items = []
        for i, status in specs:
            p = Path(self.dir.name) / f"{i}.md"
            p.write_text(f"---\nid: {i}\ntitle: T\nstatus: {status}\npriority: 3\n---\n## Why\nWhy.\n")
            items.append({"id": i, "lane": board.lane(status), "file": str(p)})
        return [{"name": "Backlog", "tickets": items}]

    def test_park_writes_only_the_status_line(self):
        sections = self.listed(("P-1", "ready"))
        path = sections[0]["tickets"][0]["file"]
        before = Path(path).read_text()
        self.assertEqual(reorder.park(sections, "P-1"), path)
        reorder.set_order(path, "later", "status")
        self.assertEqual(Path(path).read_text(), before.replace("status: ready", "status: later"))

    def test_park_is_refused_on_tickets_an_agent_may_be_working_on(self):
        for status in ("doing", "review", "check", "done", "later"):
            sections = self.listed(("P-1", status))
            self.assertIsInstance(reorder.park(sections, "P-1"), str, status)
            self.assertNotIn("/", reorder.park(sections, "P-1"), status)  # a reason, not a path
        self.assertIn("not in the ticket list", reorder.park([], "Z-9"))


class NodeFloor(unittest.TestCase):
    """A node floor's ticket is a copy under state/<floor>/mirror; the change goes to the node's file, then the copy."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        (self.root / "state/n/mirror/docs/tickets").mkdir(parents=True)
        self.copy = self.root / "state/n/mirror/docs/tickets/N-1.md"
        self.copy.write_text("---\nid: N-1\ntitle: T\nstatus: ready\npriority: 2\n---\n## Why\nx\n")
        self.floors = [{"id": "n", "machine": "box", "checkout": "/srv/n"}]
        self.calls = []
        patch = mock.patch.object(reorder, "FACTORY", self.root)
        patch.start()
        self.addCleanup(patch.stop)

    def run_ok(self, argv):
        self.calls.append(argv)
        return ""

    def test_a_node_ticket_is_written_on_the_node_and_in_the_copy(self):
        self.assertIsNone(reorder.write_line(str(self.copy), 1, "priority", self.floors, self.run_ok))
        (argv,) = self.calls
        self.assertEqual(argv[:4], ["exec", "--on", "box", "python3"])
        self.assertIn("/srv/n/docs/tickets/N-1.md", argv)
        self.assertIn("priority: 1", self.copy.read_text())

    def test_a_node_that_cannot_be_written_leaves_the_copy_alone_and_says_why(self):
        before = self.copy.read_text()
        got = reorder.write_line(str(self.copy), "later", "status", self.floors, lambda argv: None)
        self.assertIn("node", got)
        self.assertEqual(self.copy.read_text(), before)

    def test_a_local_ticket_is_written_in_place_with_no_call(self):
        local = self.root / "L-1.md"
        local.write_text("---\nid: L-1\nstatus: ready\npriority: 2\n---\n")
        self.assertIsNone(reorder.write_line(str(local), 1, "priority", self.floors, self.run_ok))
        self.assertEqual(self.calls, [])
        self.assertIn("priority: 1", local.read_text())

    def test_the_node_side_script_changes_one_line(self):
        node = self.root / "node.md"
        node.write_text("---\nid: N-1\nstatus: ready\npriority: 2\n---\nbody priority: 2\n")
        done = subprocess.run([sys.executable, "-I", "-c", reorder.NODE_SET, str(node), "priority", "5"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(node.read_text(), "---\nid: N-1\nstatus: ready\npriority: 5\n---\nbody priority: 2\n")


class Demo(unittest.TestCase):
    def test_the_demo_moves_and_parks_scratch_tickets_without_touching_live_state(self):
        live = board.FACTORY / "state" / "ticket-move.json"
        before = live.read_text() if live.exists() else None
        out = subprocess.run([sys.executable, "-I", str(Path(__file__).parent / "reorder.py"), "--demo"], capture_output=True, text=True)
        self.assertEqual((out.returncode, out.stderr), (0, ""))
        self.assertIn("down D-1: ok=True", out.stdout)
        self.assertIn("park D-2: ok=True", out.stdout)
        self.assertIn("status: later", out.stdout)
        self.assertEqual(live.read_text() if live.exists() else None, before)
