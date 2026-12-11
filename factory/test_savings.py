import json
import tempfile
import unittest
from pathlib import Path

import board
import fresh
import guard
import say
import timer


def got(state, since):
    return {"status": {"state": state}, "status_ms": since * 1000}


class Savings(unittest.TestCase):
    def test_idle_long_enough(self):
        self.assertTrue(fresh.free(got("done", 0), now=3600, idle=3600))
        self.assertFalse(fresh.free(got("done", 10), now=3600, idle=3600))
        self.assertFalse(fresh.free(got("working", 0), now=9999, idle=0))
        self.assertFalse(fresh.free(got("blocked", 0), now=9999, idle=0))

    def test_waiter_clears_after_quiet_and_waits_again_after_a_new_turn(self):
        def run(seen):
            cleared, clock = [], [0]
            def look():
                return seen.pop(0) if len(seen) > 1 else seen[0]
            def sleep(s):
                clock[0] += s
            fresh.when_idle(look, lambda: cleared.append(1), sleep, lambda: clock[0], quiet=600)
            return len(cleared)
        self.assertEqual(run([got("working", 0), got("done", 0)]), 1)
        self.assertEqual(run([got("done", 0), got("working", 5), got("done", 9)]), 1)  # another turn restarts the wait

    def test_a_floor_with_nothing_ready_is_not_nudged(self):
        self.assertTrue(timer.has_work(None))
        self.assertTrue(timer.has_work({"known": 0, "ready": 0}))
        self.assertFalse(timer.has_work({"known": 4, "ready": 0}))
        self.assertTrue(timer.has_work({"known": 4, "ready": 1}))
        items = [{"status": s} for s in ("idea", "blocked: art", "human", "refine", "done")]
        self.assertEqual(board.ready(items), 0)
        self.assertEqual(board.ready(items + [{"status": "ready"}, {"status": "review"}]), 2)

    def test_a_check_for_a_busy_checker_is_kept_for_a_fresh_context(self):
        self.assertEqual(guard.check_message('hc send f-qa "TEST !4 now"'), ("f-qa", "TEST !4 now"))
        self.assertIsNone(guard.check_message('hc send f-qa "TEST !4" && echo x'))
        self.assertIsNone(guard.check_message('hc send f-dev "TASK T-1"'))
        with tempfile.TemporaryDirectory() as tmp:
            box, sent, cleared = Path(tmp) / "box.json", [], []
            say.keep("f-qa", "TEST 4", box)
            for state in ("working", "done"):
                say.flush(lambda n: state, lambda n, m: sent.append(m) or True, box, cleared.append)
                self.assertEqual((len(sent), len(cleared)), (0, 0) if state == "working" else (1, 1))
            self.assertEqual(json.loads(box.read_text()), [])


if __name__ == "__main__":
    unittest.main()
