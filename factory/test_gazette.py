import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gazette
import history


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.state = Path(self.dir.name)
        self.file = self.state / "gazette.json"

    def tearDown(self):
        self.dir.cleanup()

    def put(self, hour, text, kind="done", floor="lamp", day=9):
        history.add(floor, "manager", kind, text, datetime.datetime(2026, 12, day, hour, 5), self.state)

    def build(self, since_hour=6, now_hour=16):
        return gazette.build(datetime.datetime(2026, 12, 9, now_hour), datetime.datetime(2026, 12, 9, since_hour), self.state)


class FloorItems(Base):
    def item(self, name, text, floor="lamp"):
        d = self.state / floor / "gazette"
        d.mkdir(parents=True, exist_ok=True)
        (d / name).write_text(text)
        return d

    def test_an_item_is_a_section_named_for_the_floor_and_shows_once(self):
        d = self.item("ha.md", "# Home Assistant 2026.12\nNew dashboards.\nSee [x](http://e.com) <b>bold</b>")
        e = self.build()
        self.assertEqual(e["stories"][0]["floor"], "lamp")
        self.assertEqual(e["stories"][0]["headline"], "Home Assistant 2026.12")
        self.assertIn("http://e.com", e["stories"][0]["text"])
        self.assertTrue((d / "used" / "ha.md").exists())
        self.assertFalse((d / "ha.md").exists())
        self.assertIsNone(self.build())

    def test_a_long_body_is_cut(self):
        self.item("a.md", "# T\n" + "word " * 400)
        self.assertLessEqual(len(self.build()["stories"][0]["text"]), gazette.ITEM)

    def test_no_title_or_empty_is_skipped(self):
        self.item("a.md", "no title\nbody")
        self.item("b.md", "# Only a title")
        self.item("c.md", "")
        self.assertIsNone(self.build())
        self.put(10, "real")
        self.assertEqual([s["headline"] for s in self.build()["stories"]], ["real"])


class Gazette(Base):

    def test_a_finished_report_is_a_story_with_headline_and_body(self):
        self.put(10, "Opening hours on the front page\nReview passed and merged.")
        e = self.build()
        self.assertEqual(e["stories"], [{"floor": "lamp", "headline": "Opening hours on the front page", "text": "Review passed and merged."}])
        self.assertEqual((e["finished"], e["waiting"], e["floors"]), (0, 0, 1))  # a manager report is not a shipped ticket

    def test_only_what_came_after_since_and_not_after_now(self):
        self.put(5, "too early")
        self.put(10, "in")
        self.put(17, "too late")
        self.assertEqual([s["headline"] for s in self.build()["stories"]], ["in"])

    def test_things_waiting_for_you_are_counted_and_listed_apart(self):
        self.put(9, "Which holidays do you close?", kind="needs-you")
        self.put(10, "Held up: sign-in test fails", kind="blocked")
        e = self.build()
        self.assertEqual(e["waiting"], 1)
        self.assertEqual([s["headline"] for s in e["asks"]], ["Which holidays do you close?"])
        self.assertEqual([s["headline"] for s in e["stories"]], ["Held up: sign-in test fails"])

    def test_a_floor_gives_at_most_four_stories_newest_first_and_long_text_is_cut(self):
        for h in range(7, 13):
            self.put(h, f"story {h}\n" + "x" * 500)
        e = self.build()
        self.assertEqual([s["headline"] for s in e["stories"]], ["story 12", "story 11", "story 10", "story 9"])
        self.assertLessEqual(len(e["stories"][0]["text"]), 240)

    def test_a_raw_markdown_list_report_loses_its_markers_and_is_cut(self):
        item = "- milkvend: 0 working, 6 idle. Idle: manual pace: it is never nudged, it works when you tell it to"
        self.put(10, "\n".join([item] * 4))
        s = self.build()["stories"][0]
        self.assertFalse(s["headline"].startswith("-"))
        self.assertTrue(s["headline"].startswith("milkvend: 0 working"))
        self.assertLessEqual(len(s["headline"]), 100)
        self.assertLessEqual(len(s["text"]), 240)

    def test_a_long_ask_is_cut_short_so_it_cannot_fill_the_column(self):
        self.put(10, "Update PRs 100, 114, 116 (behind main)?\n" + "why: required check blocks merge. " * 40, kind="needs-you")
        a = self.build()["asks"][0]
        self.assertLessEqual(len(a["headline"]), 100)
        self.assertLessEqual(len(a["text"]), 160)

    def test_nothing_reported_makes_no_edition(self):
        self.assertIsNone(self.build())

    def test_editions_are_numbered_through_the_day_and_kept_until_read(self):
        self.put(10, "a")
        first = gazette.publish(self.build(), self.file)
        self.put(15, "b")
        second = gazette.publish(self.build(since_hour=12, now_hour=17), self.file)
        self.assertEqual((first["number"], second["number"]), (1, 2))
        self.assertEqual([e["read"] for e in gazette.editions(self.file)], [False, False])  # newest first

    def test_publishing_the_same_slot_twice_keeps_one_edition(self):
        self.put(10, "a")
        gazette.publish(self.build(), self.file)
        gazette.publish(self.build(), self.file)
        self.assertEqual(len(gazette.editions(self.file)), 1)

    def test_mark_read_one_or_all(self):
        self.put(10, "a")
        a = gazette.publish(self.build(), self.file)
        self.put(15, "b")
        gazette.publish(self.build(since_hour=12, now_hour=17), self.file)
        gazette.mark_read(a["id"], self.file)
        self.assertEqual([e["read"] for e in gazette.editions(self.file)], [False, True])
        gazette.mark_read("all", self.file)
        self.assertTrue(all(e["read"] for e in gazette.editions(self.file)))

    def test_only_the_newest_twenty_editions_are_kept(self):
        for d in range(1, 26):
            gazette.publish({"id": f"2026-12-{d:02d}T16:00", "day": f"2026-12-{d:02d}", "stories": [], "asks": []}, self.file)
        self.assertEqual(len(gazette.editions(self.file)), 20)

    def test_a_missing_or_broken_file_is_no_editions(self):
        self.assertEqual(gazette.editions(self.file), [])
        self.file.write_text("{")
        self.assertEqual(gazette.editions(self.file), [])


class Page(Base):
    """The fixed one-page edition: `page`, filled by gazette.build."""

    def ask(self, floor, line):
        d = self.state / floor
        d.mkdir(exist_ok=True)
        with (d / "questions.md").open("a") as f:
            f.write(line + "\n")

    def write(self, name, data):
        (self.state / name).write_text(json.dumps(data))

    def repo(self, *changes):
        """A floor repo with tickets; each change is (hour, ticket id, title, status), committed at that hour of the 9th."""
        root = self.state / "repo"
        root.mkdir(exist_ok=True)
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        git = lambda *a, **k: subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True, env={**env, **k})
        if not (root / ".git").exists():
            git("init", "-q")
        (root / "docs" / "tickets").mkdir(parents=True, exist_ok=True)
        for hour, ident, title, status in changes:
            (root / "docs" / "tickets" / f"{ident}.md").write_text(f"---\nid: {ident}\ntitle: {title}\nstatus: {status}\n---\nbody\n")
            when = f"2026-12-09T{hour:02d}:30:00"
            git("add", "-A")
            git("commit", "-q", "-m", ident, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
        return [{"id": "lamp", "path": str(root)}]

    def page(self, floors=(), **kw):
        self.put(10, "something reported", floor="lamp", kind="note")
        return gazette.build(datetime.datetime(2026, 12, 9, 16), datetime.datetime(2026, 12, 9, 6), self.state, repos=list(floors), **kw)["page"]

    def test_no_open_questions_is_empty_needs(self):
        self.assertEqual(self.page()["needs"], [])

    def test_each_open_question_is_one_line_with_its_floor(self):
        self.ask("lamp", "- [ ] ba: Which holidays? | why: opening hours | Mon: x")
        self.ask("lamp", "- [x] ba: Closed one | why: z")
        self.ask("shop", "- [ ] dev: Ship it? | why: y")
        self.assertEqual(self.page()["needs"], [{"floor": "lamp", "text": "Which holidays?"}, {"floor": "shop", "text": "Ship it?"}])

    def test_spend_from_limits(self):
        self.write("limits.json", {"five_hour": {"used_percentage": 22.4}, "seven_day": {"used_percentage": 8},
                                   "samples": [[0, 10], [3600, 24]]})
        self.assertEqual(self.page()["spend"], "5-hour 22% · week 8% · 14% an hour")

    def test_spend_without_limits_is_empty(self):
        self.assertEqual(self.page()["spend"], "")

    def test_shipped_is_a_ticket_whose_status_became_done_in_the_window(self):
        floors = self.repo((4, "LA-001", "Old", "ready"), (5, "LA-001", "Old", "done"), (8, "LA-003", "Opening hours", "doing"),
                           (11, "LA-003", "Opening hours", "done"), (12, "LA-004", "Later", "review"))
        # LA-001 shipped before the window, LA-004 not done: only LA-003 counts
        self.assertEqual(self.page(floors)["floors"][0]["shipped"], ["LA-003 Opening hours"])

    def test_a_chatter_report_with_a_ticket_id_is_not_shipped(self):
        floors = self.repo((8, "LA-003", "Opening hours", "doing"))
        self.put(11, "LA-003 status: still working on it", kind="done")
        self.assertEqual(self.page(floors)["floors"][0]["shipped"], [])

    def test_finished_counts_shipped_tickets_not_reports(self):
        floors = self.repo((8, "LA-003", "Opening hours", "doing"), (11, "LA-003", "Opening hours", "done"))
        self.put(11, "LA-003 Opening hours", kind="done")
        self.put(12, "All quiet", kind="done")
        e = gazette.build(datetime.datetime(2026, 12, 9, 16), datetime.datetime(2026, 12, 9, 6), self.state, repos=floors)
        self.assertEqual(e["finished"], 1)

    def test_doing_from_the_board(self):
        self.write("board.json", {"lamp": {"doing": {"count": 1, "top": ["LA-004 Holidays"]}}})
        self.assertEqual(self.page()["floors"][0]["doing"], ["LA-004 Holidays"])

    def test_blocked_is_one_line_from_a_blocked_report_or_red_ci(self):
        self.put(11, "Held up: sign-in fails\nlong body", kind="blocked")
        self.assertEqual(self.page()["floors"][0]["blocked"], "Held up: sign-in fails")

    def test_red_ci_is_blocked(self):
        self.write("ci.json", {"lamp": {"red": True, "problems": ["main is red"]}})
        self.assertEqual(self.page()["floors"][0]["blocked"], "CI red: main is red")

    def test_a_quiet_floor_has_nothing(self):
        f = self.page()["floors"][0]
        self.assertEqual((f["shipped"], f["doing"], f["blocked"]), ([], [], ""))

    def test_at_most_three_lines_then_more(self):
        floors = self.repo(*[(7 + i, f"LA-00{i}", f"Thing {i}", "done") for i in range(5)])
        f = self.page(floors)["floors"][0]
        self.assertEqual(len(f["shipped"]), 3)
        self.assertEqual(f["more"], 2)

    def test_building_lists_fixes_and_health_flags_once(self):
        self.put(12, "Fixed the timer loop", kind="fix", floor="building")
        self.write("health.json", {"found": ["lamp-dev not running", "lamp-dev not running"]})
        self.assertEqual(self.page()["building"], ["Fixed the timer loop", "lamp-dev not running"])

    def test_coming_up_is_ready_tickets_by_order_three_at_most(self):
        floors = self.repo((1, "LA-001", "One", "ready"), (2, "LA-002", "Two", "ready"), (3, "LA-003", "Three", "ready"),
                           (4, "LA-004", "Four", "ready"), (5, "LA-005", "Idea", "idea"), (6, "LA-006", "Done", "done"))
        d = self.state / "repo" / "docs" / "tickets"
        for i, o in ((1, 4), (2, 1), (3, 3), (4, 2)):
            p = d / f"LA-00{i}.md"
            p.write_text(p.read_text().replace("status:", f"order: {o}\nstatus:"))
        self.assertEqual(self.page(floors)["coming"], {"lamp": ["LA-002 Two", "LA-004 Four", "LA-003 Three"]})

    def test_a_floor_with_nothing_ready_adds_nothing_to_coming_up(self):
        floors = self.repo((1, "LA-001", "One", "done"))
        self.assertEqual(self.page(floors)["coming"], {})

    def test_footer(self):
        self.assertEqual(self.page(nxt="18:00")["footer"], "Next edition 18:00 · timer: nothing stalled")
        self.write("ci.json", {"lamp": {"red": True, "problems": ["x"]}})
        self.assertEqual(self.page(nxt="18:00")["footer"], "Next edition 18:00 · timer: 1 red build first")

    def test_masthead_data(self):
        p = self.page()
        self.assertEqual((p["day"], p["at"], p["since"]), ("2026-12-09", "16:00", "2026-12-09 06:00"))

    def test_digest_text_reuses_needs_and_floors(self):
        self.ask("lamp", "- [ ] ba: Which holidays? | why: a")
        floors = self.repo((11, "LA-003", "Opening hours", "done"))
        self.put(11, "merged", kind="done")
        e = gazette.build(datetime.datetime(2026, 12, 9, 16), datetime.datetime(2026, 12, 9, 6), self.state, repos=floors)
        self.assertEqual(gazette.digest_text(e["page"]), "NEEDS YOU: lamp: Which holidays?; lamp: shipped LA-003 Opening hours")
        self.assertEqual(gazette.digest_text({"needs": [], "floors": []}), "NOTHING NEEDS YOU")

    def test_an_old_edition_without_page_still_loads(self):
        gazette.publish({"id": "x", "day": "2026-12-01", "stories": [], "asks": []}, self.file)
        self.assertNotIn("page", gazette.editions(self.file)[0])


if __name__ == "__main__":
    unittest.main()
