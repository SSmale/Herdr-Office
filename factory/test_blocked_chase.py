import unittest

import replies
import timer


class BlockedChase(unittest.TestCase):
    def go(self, h, state, now, opens=(), held=False):
        said = []
        timer.chase_blocked("lamp", {"lamp-dev": state}, set(opens), h, now, lambda n, m: said.append((n, m)) or True, held)
        return said

    def test_once_per_wait_at_most_twice(self):
        h, w = {}, replies.WAIT
        self.assertEqual(len(self.go(h, "blocked", 1000)), 1)
        self.assertEqual(self.go(h, "blocked", 1000 + w - 1), [])
        self.assertEqual(len(self.go(h, "blocked", 1000 + w)), 1)
        self.assertEqual(self.go(h, "blocked", 1000 + w * 5), [])

    def test_message_goes_to_the_manager_with_names_only(self):
        name, text = self.go({}, "blocked", 1000)[0]
        self.assertEqual(name, "lamp-manager")
        self.assertIn("lamp-dev", text)

    def test_an_open_ask_is_not_chased(self):
        self.assertEqual(self.go({}, "blocked", 1000, opens={"lamp-dev"}), [])

    def test_leaving_blocked_resets(self):
        h, w = {}, replies.WAIT
        self.go(h, "blocked", 1000)
        self.go(h, "blocked", 1000 + w)
        self.go(h, "working", 1000 + w * 2)
        self.assertEqual(len(self.go(h, "blocked", 1000 + w * 3)), 1)

    def test_a_held_floor_gets_nothing(self):
        self.assertEqual(self.go({}, "blocked", 1000, held=True), [])


if __name__ == "__main__":
    unittest.main()
