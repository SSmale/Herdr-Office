import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import board

ROADMAP = """# Roadmap

## Now: find a milk machine near you
Try it: open the site and type a postcode
Not in it: MV-003 reviews
- [MV-001](tickets/MV-001.md) search
- [MV-002](tickets/MV-002.md) map
- [MV-010](tickets/MV-010.md) results

## Next: save favourites
- [MV-004](tickets/MV-004.md)
"""


def items(**status):
    return [{"id": f"MV-{k[1:]}", "title": "t", "status": v} for k, v in status.items()]


class Increment(unittest.TestCase):
    def test_counts_the_done_tickets_listed_under_now(self):
        got = board.increment(ROADMAP, items(m001="done", m002="doing", m010="merged", m003="done", m004="done"))
        self.assertEqual(got, {"goal": "find a milk machine near you", "done": 2, "total": 3})

    def test_a_dropped_ticket_is_not_counted(self):
        self.assertEqual(board.increment(ROADMAP, items(m001="done", m002="dropped"))["total"], 1)

    def test_a_roadmap_without_now_has_no_increment(self):
        self.assertIsNone(board.increment("# Roadmap\n\n## 1. Clear the queue\n- MV-001\n", items(m001="done")))


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                   capture_output=True, check=True)


def repo(case):
    tmp = tempfile.TemporaryDirectory()
    case.addCleanup(tmp.cleanup)
    root = Path(tmp.name)
    subprocess.run(["git", "init", "-qb", "main", str(root)], check=True)
    return root


def put(root, name, text):
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(text)
    git(root, "add", name)
    git(root, "commit", "-qm", name)


class Documents(unittest.TestCase):
    def test_a_floor_has_a_tab_for_each_document_it_keeps_and_the_board_page_to_link_to_tickets_from(self):
        root = repo(self)
        put(root, "docs/roadmap.md", "# Roadmap\n- [A-1](tickets/A-1.md)\n")
        put(root, "docs/tickets/A-1.md", "---\nid: A-1\ntitle: Search\nstatus: doing\n---\nBody\n")
        (root / "docs/roadmap.md").write_text("not committed")
        got = board.documents({"path": str(root)}, "the board")
        self.assertEqual([t["name"] for t in got["tabs"]], ["Roadmap", "Tickets"])
        self.assertTrue(got["files"][str(root / "docs/roadmap.md")].startswith("# Roadmap"))
        self.assertNotIn(str(root / "docs/tickets/A-1.md"), got["files"])  # read when its link is followed: they add up to megabytes
        self.assertEqual(got["files"][got["tabs"][-1]["path"]], "the board")

    def test_the_newest_main_is_read_whether_it_is_local_or_the_servers(self):
        root = repo(self)
        put(root, "docs/roadmap.md", "old")
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        put(root, "docs/roadmap.md", "new, not pushed")
        self.assertEqual(dict(board.committed(root / "docs"))["roadmap.md"], "new, not pushed")


def note(root, name, status="new"):
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(f"---\nfloor: x\nstatus: {status}\n---\n\nDo the thing\n")


class Open(unittest.TestCase):
    def test_only_a_message_nobody_has_replied_to_is_something_to_do(self):
        root = repo(self)
        note(root, "inbox/x/2026-12-11T01-00-00.md")
        note(root, "inbox/x/2026-12-11T02-00-00.md", "replied")
        note(root, "inbox/x/2026-12-11T03-00-00-ab12-answer.md")
        note(root, "inbox/x/2026-12-11T04-00-00-ab12-done.md")
        note(root, "inbox/x/2026-12-11T05-00-00-ab12-message.md")
        self.assertEqual([Path(i["file"]).name for i in board.sent("x", root)], ["2026-12-11T01-00-00.md"])

    def test_tickets_come_in_priority_order_and_the_floors_own_first(self):
        found = board.columns([{"id": "BL-2", "status": "todo", "priority": "7"}, {"id": "BL-1", "status": "check", "priority": "2"},
                               {"id": "UX-1", "status": "ready"}])
        self.assertEqual([i["id"] for i in found["todo"]], ["UX-1", "BL-1", "BL-2"])


class TicketList(unittest.TestCase):
    TEXT = "---\nid: MV-1\ntitle: Search\nstatus: ready\n---\n## Why\nPeople need to find a machine.\nMore.\n\n## Scope\n- x\n"

    def test_sections_read_in_the_order_work_is_reached(self):
        self.assertEqual(board.SECTIONS, ("Doing", "Now", "Next", "Backlog", "Review", "Done"))

    def test_the_summary_is_the_first_line_of_why(self):
        self.assertEqual(board.summary(self.TEXT), "People need to find a machine.")

    def test_roadmap_now_and_next_are_sections_and_done_wins(self):
        listed = board.roadmap_ids("# Roadmap\n## Now: a\n- [MV-1](t/MV-1.md)\n## Next: b\n- MV-2\n- MV-3\n## Future\n- MV-4\n")
        self.assertEqual(listed, {"MV-1": "Now", "MV-2": "Next", "MV-3": "Next"})
        self.assertEqual(board.section({"id": "MV-1", "status": "ready"}, listed), "Now")
        self.assertEqual(board.section({"id": "MV-1", "status": "done"}, listed), "Done")
        self.assertEqual(board.section({"id": "MV-9", "status": "ready"}, listed), "Backlog")
        self.assertEqual(board.section({"id": "MV-9", "status": "review"}, listed), "Review")
        self.assertEqual(board.section({"id": "MV-9", "status": "in progress"}, listed), "Doing")
        self.assertIsNone(board.section({"id": "MV-9", "status": "dropped"}, listed))

    def test_every_floors_tickets_are_listed_by_priority_with_a_link_to_the_file(self):
        root = repo(self)
        put(root, "docs/tickets/MV-1.md", self.TEXT.replace("---\n## Why", "priority: 2\n---\n## Why"))
        put(root, "docs/tickets/MV-2.md", self.TEXT.replace("MV-1", "MV-2").replace("ready", "done"))
        put(root, "docs/roadmap.md", "# Roadmap\n## Now: a\n- MV-1\n")
        with mock.patch.object(board, "own_tickets", return_value=[]):  # the building's own tickets must not leak in
            got = {s["name"]: s["tickets"] for s in board.ticket_list([{"id": "mv", "path": str(root)}])}
        self.assertEqual([t["id"] for t in got["Now"]], ["MV-1"])
        self.assertEqual([t["id"] for t in got["Done"]], ["MV-2"])
        self.assertEqual(got["Now"][0]["file"], str(root / "docs/tickets/MV-1.md"))
        self.assertEqual(got["Now"][0]["summary"], "People need to find a machine.")


if __name__ == "__main__":
    unittest.main()


class Lanes(unittest.TestCase):
    def test_a_status_goes_to_its_workflow_lane(self):
        for status, lane in (("idea", "idea"), ("Refine: BA", "refine"), ("ready", "ready"), ("doing", "doing"), ("review", "review"),
                             ("check", "check"), ("human", "human"), ("done", "done"), ("merged", "done"), ("later", "later"),
                             ("blocked", "human"), ("proposed", "idea"), ("in-progress", "doing")):
            self.assertEqual(board.lane(status), lane, status)
        self.assertEqual(board.LANES[:3], ("idea", "refine", "ready"))

    def test_the_list_marks_each_ticket_with_its_floor_lane_and_now_or_next(self):
        root = repo(self)
        put(root, "docs/tickets/A-1.md", "---\nid: A-1\ntitle: T\nstatus: ready\n---\n")
        put(root, "docs/roadmap.md", "# Roadmap\n## Now: x\n- [A-1](tickets/A-1.md)\n## Future\n")
        with mock.patch.object(board, "own_tickets", return_value=[]):
            got = [t for s in board.ticket_list([{"id": "a", "path": str(root)}]) for t in s["tickets"]]
        self.assertEqual([(t["floor"], t["lane"], t["mark"]) for t in got], [("a", "ready", "Now")])


class TicketFiles(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.state = Path(self.dir.name) / "state"

    @mock.patch.object(board, "own_tickets", return_value=[])
    def test_each_floor_has_its_own_small_file_and_they_read_back_together(self, _own):
        roots = [repo(self), repo(self)]
        for n, root in enumerate(roots):
            put(root, f"docs/tickets/F{n}-1.md", f"---\nid: F{n}-1\ntitle: T\nstatus: doing\n---\n## Why\n{'x' * 20000}\n")
        floors = [{"id": "a", "path": str(roots[0])}, {"id": "b", "path": str(roots[1])}]
        with mock.patch.object(board, "FACTORY", Path(self.dir.name)):
            (Path(self.dir.name) / "state").mkdir()
            (self.state / "tickets.json").write_text("[]")
            board.write_ticket_list(floors)
            self.assertFalse((self.state / "tickets.json").exists())
            self.assertEqual(sorted(p.name for p in self.state.iterdir()), ["tickets-a.json", "tickets-b.json", "tickets-building.json"])
            for p in self.state.iterdir():
                self.assertLess(p.stat().st_size, board.PANEL_FILE_LIMIT)
            one = json.loads((self.state / "tickets-a.json").read_text())
            self.assertEqual([t["id"] for s in one for t in s["tickets"]], ["F0-1"])
            self.assertNotIn("text", one[0]["tickets"][0] if one[0]["tickets"] else {})
            every = board.read_ticket_list()
            self.assertEqual(sorted(t["id"] for s in every for t in s["tickets"]), ["F0-1", "F1-1"])

    def test_a_floor_that_is_gone_loses_its_file(self):
        (Path(self.dir.name) / "state").mkdir()
        (self.state / "tickets-old.json").write_text("[]")
        with mock.patch.object(board, "FACTORY", Path(self.dir.name)), mock.patch.object(board, "own_tickets", return_value=[]):
            board.write_ticket_list([])
        self.assertFalse((self.state / "tickets-old.json").exists())


class Startable(unittest.TestCase):
    def test_top_three_ready_or_doing_by_priority_then_order(self):
        its = [{"id": f"X-{n}", "title": f"t{n}", "status": s, "priority": p, **({"order": o} if o else {})}
               for n, s, p, o in [(1, "ready", "5", None), (2, "doing", "2", None), (3, "ready", "2", "1"), (4, "ready", "9", None),
                                  (5, "ready", "1", None), (6, "human", "1", None), (7, "refine", "1", None), (8, "later", "1", None),
                                  (9, "review", "1", None), (10, "check", "1", None), (11, "blocked", "1", None), (12, "idea", "1", None)]]
        got = board.startable(its)
        self.assertEqual([i["id"] for i in got], ["X-5", "X-3", "X-2"])
        self.assertEqual(got[0], {"id": "X-5", "title": "t5"})

    def test_nothing_startable(self):
        self.assertEqual(board.startable(items(m1="review", m2="done", m3="check")), [])
