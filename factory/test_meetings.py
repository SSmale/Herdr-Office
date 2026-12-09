import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meetings

FULL = """# Private transactions

Chair: manager
Members: ba, dev, qa

## Question
Do we store them?

## Options
- Store them encrypted
- Never store them

Decision: Never store them.
Less risk, and nobody asked for history.
"""


class Meetings(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.state = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def put(self, floor, name, text):
        folder = self.state / floor / "meetings"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text)

    def test_a_full_record_is_read_into_its_parts(self):
        self.put("tracker", "2026-12-09-private-tx.md", FULL)
        [m] = meetings.all_meetings(self.state)
        self.assertEqual(m["floor"], "tracker")
        self.assertEqual(m["date"], "2026-12-09")
        self.assertEqual(m["topic"], "Private transactions")
        self.assertEqual(m["members"], ["manager", "ba", "dev", "qa"])
        self.assertEqual(m["options"], ["Store them encrypted", "Never store them"])
        self.assertEqual(m["decision"], "Never store them. Less risk, and nobody asked for history.")

    def test_a_meeting_without_a_decision_is_open(self):
        self.put("lamp", "2026-12-09-x.md", "# X\nMembers: ba\n")
        [m] = meetings.all_meetings(self.state)
        self.assertEqual(m["decision"], "")
        self.assertEqual(m["members"], ["ba"])

    def test_an_old_free_form_file_still_shows_with_the_name_as_topic(self):
        self.put("lamp", "2026-12-08-colour-sign.md", "just notes\n")
        [m] = meetings.all_meetings(self.state)
        self.assertEqual(m["topic"], "colour sign")

    def test_newest_first_and_a_word_filters_and_floor_filters(self):
        self.put("a", "2026-12-01-one.md", "# One\n")
        self.put("b", "2026-12-05-two.md", "# Two\nDecision: yes\n")
        self.assertEqual([m["topic"] for m in meetings.all_meetings(self.state)], ["Two", "One"])
        self.assertEqual([m["topic"] for m in meetings.all_meetings(self.state, word="yes")], ["Two"])
        self.assertEqual([m["topic"] for m in meetings.all_meetings(self.state, floor="a")], ["One"])

    def test_a_meeting_is_on_while_recent_and_undecided(self):
        import os, time
        open_ = self.state / "a" / "meetings" / "2026-12-09-x.md"
        open_.parent.mkdir(parents=True)
        open_.write_text("# X\n\nChair: manager\nMembers: dev\n")
        done = open_.with_name("2026-12-09-y.md")
        done.write_text(FULL)
        now = time.time()
        os.utime(open_, (now - 600, now - 600))
        self.assertTrue(meetings.parse(open_, "a", now)["active"])
        os.utime(open_, (now - 4000, now - 4000))
        self.assertFalse(meetings.parse(open_, "a", now)["active"])
        self.assertFalse(meetings.parse(done, "a", now)["active"])

if __name__ == "__main__":
    unittest.main()
