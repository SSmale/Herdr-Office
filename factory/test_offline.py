import unittest

import offline


class Working(unittest.TestCase):
    def test_lists_only_agents_that_are_not_quiet(self):
        states = {"a-dev": "working", "a-manager": "idle", "b-qa": "error", "b-dev": "waiting"}
        ls = lambda *_: {"terminals": [{"name": n} for n in states]}
        get = lambda _c, n: {"status": {"state": states[n]}}
        self.assertEqual(offline.working(ls, get), ["a-dev", "b-dev"])

    def test_nobody_running_is_safe(self):
        self.assertEqual(offline.working(lambda *_: {}, lambda *_: {}), [])


if __name__ == "__main__":
    unittest.main()
