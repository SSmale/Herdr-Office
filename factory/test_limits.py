import unittest

import limits

W = lambda pct, reset=100: {"used_percentage": pct, "resets_at": reset}  # noqa: E731


def week(state, sid, pct, now):
    return limits.merge(state, {"seven_day": W(pct)}, now, sid)


class MergeLimits(unittest.TestCase):
    def test_the_figure_that_changed_last_wins_so_an_early_reset_shows(self):
        state = week({}, "a", 95, 0)
        state = week(state, "b", 95, 10)
        state = week(state, "a", 3, 500)  # a made a request after the reset; b repeats its old figure
        state = week(state, "b", 95, 510)
        self.assertEqual(state["seven_day"]["used_percentage"], 3)

    def test_a_session_repeating_an_old_lower_figure_does_not_lower_usage(self):
        state = week({}, "a", 27, 0)
        state = week(state, "b", 16, 5)  # b has not made a request since it saw 16
        state = week(state, "a", 27, 60)
        self.assertEqual(state["seven_day"]["used_percentage"], 27)

    def test_a_new_session_does_not_win_on_its_first_report(self):
        state = week({}, "a", 3, 1000)
        state = week(state, "new", 95, 1100)
        self.assertEqual(state["seven_day"]["used_percentage"], 3)

    def test_a_lone_first_report_is_taken(self):
        self.assertEqual(week({}, "a", 40, 0)["seven_day"]["used_percentage"], 40)


if __name__ == "__main__":
    unittest.main()
