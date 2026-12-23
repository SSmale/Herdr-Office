import unittest

import timer


class Retry(unittest.TestCase):
    def test_error_gets_a_retry_then_waits(self):
        h = {}
        self.assertTrue(timer.retry("error", h, 1000))
        self.assertFalse(timer.retry("error", h, 1030))
        self.assertTrue(timer.retry("error", h, 1061))

    def test_gives_up_after_three(self):
        h, now = {}, 1000
        sent = 0
        for _ in range(10):
            sent += timer.retry("error", h, now)
            now += 100
        self.assertEqual(sent, timer.RETRIES)

    def test_recovery_resets(self):
        h = {}
        timer.retry("error", h, 1000)
        self.assertFalse(timer.retry("working", h, 1100))
        self.assertTrue(timer.retry("error", h, 1101))

    def test_other_states_are_left_alone(self):
        for state in ("idle", "working", "done", "blocked"):
            self.assertFalse(timer.retry(state, {}, 1000))


if __name__ == "__main__":
    unittest.main()
