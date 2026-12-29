import datetime
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import history
import timer

S = [{"id": "A-1", "title": "one"}, {"id": "A-2", "title": "two"}, {"id": "A-3", "title": "three"}]


class Nudge(unittest.TestCase):
    def test_names_the_startable_tickets(self):
        self.assertEqual(timer.nudge([], S), "NEXT: start A-1 one; then A-2, A-3")
        self.assertEqual(timer.nudge([], S[:1]), "NEXT: start A-1 one")

    def test_bare_next_without_any(self):
        self.assertEqual(timer.nudge([]), "NEXT")
        self.assertEqual(timer.nudge([], []), "NEXT")

    def test_red_build_goes_first_and_is_unchanged(self):
        self.assertEqual(timer.nudge(["main"], S), "CI main. Fix this before any new work.")


class NearRefresh(unittest.TestCase):
    NOW = 1_000_000
    CFG = {"week": {"max": 90}}

    def lim(self, used, left):
        return {"seven_day": {"used_percentage": used, "resets_at": self.NOW + left}}

    def test_last_day_with_budget_left(self):
        self.assertTrue(timer.near_refresh(self.CFG, self.lim(50, 3600), self.NOW))

    def test_not_in_the_last_day(self):
        self.assertFalse(timer.near_refresh(self.CFG, self.lim(50, 3 * 86400), self.NOW))

    def test_not_at_the_ceiling(self):
        self.assertFalse(timer.near_refresh(self.CFG, self.lim(90, 3600), self.NOW))

    def test_not_when_the_week_is_unknown(self):
        self.assertFalse(timer.near_refresh(self.CFG, {}, self.NOW))

    def test_nudge_adds_the_more_work_line(self):
        self.assertIn("refresh", timer.nudge([], S, True))
        self.assertNotIn("refresh", timer.nudge([], S))
        self.assertNotIn("refresh", timer.nudge(["main"], S, True))


class HasWork(unittest.TestCase):
    def test_unreadable_board_is_nudged_as_before(self):
        self.assertTrue(timer.has_work(None))
        self.assertTrue(timer.has_work({"known": 0}))

    def test_readable_board_needs_a_startable_ticket(self):
        self.assertFalse(timer.has_work({"known": 3, "ready": 2, "startable": []}))
        self.assertTrue(timer.has_work({"known": 3, "ready": 0, "startable": S}))


class IdleNote(unittest.TestCase):
    def go(self, h, now, sent=False, working=False, sig="a", held=False, startable=False, notes=None):
        notes = [] if notes is None else notes
        timer.idle_note(h, working, sent, sig, now, 10, held, startable, notes.append)
        return notes

    def test_one_note_after_a_full_interval_with_the_reason(self):
        h, notes = {}, []
        self.go(h, 0, sent=True, notes=notes)
        self.go(h, 599, notes=notes)
        self.assertEqual(notes, [])
        self.go(h, 600, notes=notes)
        self.go(h, 5000, notes=notes)
        self.assertEqual(len(notes), 1)
        self.assertIn("no startable", notes[0])

    def test_reasons(self):
        for kw, word in ((dict(startable=True), "did not start"), (dict(held=True), "budget")):
            h, notes = {}, []
            self.go(h, 0, sent=True, **kw, notes=notes)
            self.go(h, 600, **kw, notes=notes)
            self.assertIn(word, notes[0])

    def test_board_change_restarts_the_wait(self):
        h, notes = {}, []
        self.go(h, 0, sent=True, notes=notes)
        self.go(h, 600, sig="b", notes=notes)
        self.assertEqual(notes, [])
        self.go(h, 1200, sig="b", notes=notes)
        self.assertEqual(len(notes), 1)

    def test_working_clears_and_a_second_spell_writes_again(self):
        h, notes = {}, []
        self.go(h, 0, sent=True, notes=notes)
        self.go(h, 600, notes=notes)
        self.go(h, 700, working=True, notes=notes)
        self.go(h, 800, sent=True, notes=notes)
        self.go(h, 1400, notes=notes)
        self.assertEqual(len(notes), 2)

    def test_nothing_sent_no_note(self):
        notes = self.go({}, 0)
        self.go({}, 9999, notes=notes)
        self.assertEqual(notes, [])


class Stall(unittest.TestCase):
    def test_ba_message_says_what_to_do_when_nothing_is_startable(self):
        text = timer.ba_message()
        self.assertLess(text.index("refine"), text.index("propose"))
        self.assertIn("idle", text)


if __name__ == "__main__":
    unittest.main()


class Parked(unittest.TestCase):
    """FA-175: tick() skips nudge, wake and BA grill for a floor park() reports as parked."""

    def test_two_idle_reports_park_one_does_not_and_done_never(self):
        now = datetime.datetime.now()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "state").mkdir()
            (root / "state" / "board.json").write_text(json.dumps({"f": {"ready": 0, "known": 1}}))
            with mock.patch.object(timer, "FACTORY", root):
                history.add("f", "manager", "idle", "nothing", now=now, state=root / "state")
                self.assertFalse(timer.park("f", ["idle"], "idle"))
                history.add("f", "manager", "idle", "nothing", now=now, state=root / "state")
                self.assertTrue(timer.park("f", ["idle"], "idle"))
                self.assertTrue(timer.park("f", ["idle"], "idle"))
                self.assertFalse(timer.park("f", ["working"], "idle"))  # started again: woken
                history.add("f", "manager", "done", "work", now=now, state=root / "state")
                self.assertFalse(timer.park("f", ["idle"], "idle"))
