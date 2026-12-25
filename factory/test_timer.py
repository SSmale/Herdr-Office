import unittest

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
