import datetime
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import history


class History(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.state = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def put(self, hour, text, day=9, who="manager", kind="done", floor="lamp"):
        history.add(floor, who, kind, text, datetime.datetime(2026, 12, day, hour, 5), self.state)

    def test_keeps_the_whole_text_with_its_time(self):
        self.put(7, "line one\nline two")
        self.assertEqual(history.days("lamp", state=self.state),
                         [{"day": "2026-12-09", "entries": [{"time": "07:05", "who": "manager", "kind": "done", "text": "line one\nline two"}]}])

    def test_newest_day_and_entry_first(self):
        self.put(7, "a", day=8)
        self.put(8, "b")
        self.put(9, "c")
        got = history.days("lamp", state=self.state)
        self.assertEqual([d["day"] for d in got], ["2026-12-09", "2026-12-08"])
        self.assertEqual([e["text"] for e in got[0]["entries"]], ["c", "b"])

    def test_search_drops_days_with_no_match(self):
        self.put(7, "pushed MV-153", day=8)
        self.put(8, "reviewed pipeline")
        got = history.days("lamp", "PIPELINE", state=self.state)
        self.assertEqual([d["day"] for d in got], ["2026-12-09"])

    def test_no_history_is_empty(self):
        self.assertEqual(history.days("none", state=self.state), [])

    def test_digest_is_one_short_line_of_today(self):
        self.put(7, "old", day=8)
        self.put(8, "x" * 300)
        self.put(9, "merged !94", floor="shop")
        text = history.digest(datetime.datetime(2026, 12, 9, 18), self.state)
        self.assertTrue(text.startswith("lamp 1: xxx") or "shop 1: merged !94" in text)
        self.assertLessEqual(len(text), 190)
        self.assertNotIn("old", text)


    def test_drafts_line_counts_waiting_drafts(self):
        self.assertEqual(history.drafts_line({}), "")
        self.assertEqual(history.drafts_line({"shop": 1, "lamp": 2}), "2 drafts waiting on lamp; 1 draft waiting on shop")

    def test_a_long_digest_cuts_each_entry_not_the_last_floors(self):
        floors = ["notes-app", "building", "lamp", "bakery", "herdr", "shop"]
        for floor in floors:
            self.put(9, "y" * 80, floor=floor)
        text = history.digest(datetime.datetime(2026, 12, 9, 18), self.state)
        self.assertLessEqual(len(text), 190)
        for floor in floors:
            self.assertIn(f"{floor} 1: yy", text)


class Digest(unittest.TestCase):
    def test_gazette_only_sends_nothing_to_the_manager(self):
        import timer
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "my").mkdir()
            (Path(d) / "my" / "digest.json").write_text('{"at": "08:00", "push": false}')
            sent = []
            real, timer.history.digest = timer.history.digest, lambda now, since=None: "lamp 1: merged"
            real_f, timer.FACTORY = timer.FACTORY, Path(d)
            try:
                timer.send_digest(datetime.datetime(2026, 12, 9, 8, 1), lambda to, m: sent.append(m) or True, Path(d) / "mark")
                self.assertEqual(sent, [])
            finally:
                timer.history.digest, timer.FACTORY = real, real_f

    def test_sends_once_a_day_after_the_time_and_only_with_news(self):
        import timer
        with tempfile.TemporaryDirectory() as d:
            mark, sent = Path(d) / "digest.json", []
            real, timer.history.digest = timer.history.digest, lambda now, since=None: "lamp 1: merged"
            real_f, timer.FACTORY = timer.FACTORY, Path(d)  # no my/digest.json: the 09:00 and 17:30 default
            try:
                send = lambda to, m: sent.append(m) or True
                self.assertFalse(timer.send_digest(datetime.datetime(2026, 12, 9, 8, 59), send, mark))
                self.assertTrue(timer.send_digest(datetime.datetime(2026, 12, 9, 9, 0), send, mark))
                self.assertFalse(timer.send_digest(datetime.datetime(2026, 12, 9, 12, 0), send, mark))
                self.assertTrue(timer.send_digest(datetime.datetime(2026, 12, 9, 17, 30), send, mark))
                self.assertFalse(timer.send_digest(datetime.datetime(2026, 12, 9, 19, 0), send, mark))
                self.assertEqual(len(sent), 2)
                self.assertTrue(timer.send_digest(datetime.datetime(2026, 12, 10, 9, 0), send, mark))  # next day
                self.assertIn("lamp 1: merged", sent[0])
                (Path(d) / "state" / "shop" / "community").mkdir(parents=True)  # a draft waiting is named with no agent report
                (Path(d) / "state" / "shop" / "community" / "a.md").write_text("https://github.com/a/b/issues/1\nhi")
                self.assertTrue(timer.send_digest(datetime.datetime(2026, 12, 11, 17, 30), send, mark))
                self.assertIn("1 draft waiting on shop", sent[-1])
            finally:
                timer.history.digest, timer.FACTORY = real, real_f

    def test_two_times_each_cover_what_came_since_the_last(self):
        import timer
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "my").mkdir()
            (root / "my" / "digest.json").write_text('{"at": ["06:00", "16:00"]}')
            seen, sent = [], []
            real_f, real_d = timer.FACTORY, timer.history.digest
            timer.FACTORY = root
            timer.history.digest = lambda now, since=None: seen.append(since) or "x"
            try:
                send = lambda to, m: sent.append(m) or True
                mark = root / "mark"
                self.assertFalse(timer.send_digest(datetime.datetime(2026, 12, 9, 5, 59), send, mark))
                self.assertTrue(timer.send_digest(datetime.datetime(2026, 12, 9, 6, 0), send, mark))
                self.assertEqual(seen[-1], datetime.datetime(2026, 12, 8, 16, 0))
                self.assertFalse(timer.send_digest(datetime.datetime(2026, 12, 9, 7, 0), send, mark))
                self.assertTrue(timer.send_digest(datetime.datetime(2026, 12, 9, 16, 1), send, mark))
                self.assertEqual(seen[-1], datetime.datetime(2026, 12, 9, 6, 0))
                self.assertEqual(len(sent), 2)
            finally:
                timer.FACTORY, timer.history.digest = real_f, real_d

    def test_the_digest_also_becomes_an_edition_of_the_gazette(self):
        import timer
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            history.add("lamp", "manager", "done", "merged\nAll green.", datetime.datetime(2026, 12, 9, 10, 0), root / "state")
            real_f, timer.FACTORY = timer.FACTORY, root
            try:
                self.assertTrue(timer.send_digest(datetime.datetime(2026, 12, 9, 18, 0), lambda to, m: True, root / "mark"))
            finally:
                timer.FACTORY = real_f
            import gazette
            got = gazette.editions(root / "state" / "gazette.json")
            self.assertEqual([(e["number"], e["stories"][0]["headline"], e["read"]) for e in got], [(1, "merged", False)])


if __name__ == "__main__":
    unittest.main()
