import datetime
import os
import tempfile
import unittest
from pathlib import Path

import history
import parking

NOW = datetime.datetime(2026, 12, 29, 12, 0)
T = NOW.timestamp()


class Run(unittest.TestCase):
    def test_trailing_idles_of_the_manager_only(self):
        e = lambda who, kind: {"who": who, "kind": kind}
        self.assertEqual(parking.idle_run([e("manager", "done"), e("manager", "idle"), e("timer", "idle"), e("manager", "idle")]), 2)
        self.assertEqual(parking.idle_run([e("manager", "idle"), e("manager", "done")]), 0)
        self.assertEqual(parking.idle_run([e("manager", "idle"), e("manager", "blocked")]), 0)


class Advance(unittest.TestCase):
    def go(self, steps):
        """steps: (run, sig, opens, human, working); returns the list of parked flags."""
        rec, out = None, []
        for i, (run, sig, opens, human, working) in enumerate(steps):
            rec = parking.advance(rec, run, sig, opens, human, working, 1000 + i)
            out.append(bool(rec and rec.get("parked")))
        return out

    def test_one_idle_does_not_park(self):
        self.assertEqual(self.go([(1, "a", 0, 0, False)]), [False])

    def test_two_idles_on_an_unchanged_board_park(self):
        self.assertEqual(self.go([(1, "a", 0, 0, False), (2, "a", 0, 0, False), (2, "a", 0, 0, False)]), [False, True, True])

    def test_a_changed_board_between_does_not(self):
        self.assertEqual(self.go([(1, "a", 0, 0, False), (2, "b", 0, 0, False)]), [False, False])
        self.assertEqual(self.go([(1, "a", 0, 0, False), (2, "b", 0, 0, False), (3, "b", 0, 0, False)]), [False, False, True])

    def test_done_or_blocked_clears_the_count(self):
        self.assertEqual(self.go([(1, "a", 0, 0, False), (0, "a", 0, 0, False), (1, "a", 0, 0, False)]), [False, False, False])

    def test_each_wake_cause_unparks_and_the_count_starts_again(self):
        park = [(1, "a", 1, 0, False), (2, "a", 1, 0, False)]
        for wake in [(2, "b", 1, 0, False), (2, "a", 0, 0, False), (2, "a", 1, 5000, False), (2, "a", 1, 0, True)]:
            self.assertEqual(self.go(park + [wake]), [False, True, False], wake)
            self.assertEqual(self.go(park + [wake, (3, wake[1], wake[2], 0, False)]), [False, True, False, False], wake)
            self.assertEqual(self.go(park + [wake, (3, wake[1], wake[2], 0, False), (4, wake[1], wake[2], 0, False)])[-1], True)

    def test_working_never_parks(self):
        self.assertEqual(self.go([(1, "a", 0, 0, True), (2, "a", 0, 0, True)]), [False, False])


class Files(unittest.TestCase):
    def test_update_parks_from_two_idle_reports_and_wakes_on_a_human_message(self):
        with tempfile.TemporaryDirectory() as d:
            state, inbox = Path(d, "state"), Path(d, "inbox")
            for minute in (1, 2):
                history.add("f", "manager", "idle", "nothing", now=NOW.replace(minute=minute), state=state)
            self.assertTrue(parking.update(state, inbox, "f", "x", 0, False, T))
            self.assertIn("wakes", (state / "f" / "parked.json").read_text())
            self.assertTrue(parking.update(state, inbox, "f", "x", 0, False, T + 60))
            (inbox / "f").mkdir(parents=True)
            (inbox / "f" / "m.md").write_text("hi")
            os.utime(inbox / "f" / "m.md", (T + 30, T + 30))
            self.assertFalse(parking.update(state, inbox, "f", "x", 0, False, T + 60))
            history.add("f", "manager", "done", "work", now=NOW.replace(minute=5), state=state)
            self.assertFalse(parking.update(state, inbox, "f", "x", 0, False, T + 120))
            self.assertFalse((state / "f" / "parked.json").exists())


if __name__ == "__main__":
    unittest.main()
