import datetime
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gazette
import history


class Gazette(unittest.TestCase):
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

    def test_a_finished_report_is_a_story_with_headline_and_body(self):
        self.put(10, "Opening hours on the front page\nReview passed and merged.")
        e = self.build()
        self.assertEqual(e["stories"], [{"floor": "lamp", "headline": "Opening hours on the front page", "text": "Review passed and merged."}])
        self.assertEqual((e["finished"], e["waiting"], e["floors"]), (1, 0, 1))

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


if __name__ == "__main__":
    unittest.main()
