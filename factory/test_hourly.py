import tempfile
import time
import unittest
from pathlib import Path

import hourly


class Hourly(unittest.TestCase):
    def test_why_idle_says_why(self):
        self.assertIsNone(hourly.why_idle({"working": 1, "total": 3}, "hold: x", True, 30))
        self.assertIn("no agents", hourly.why_idle({"total": 0}, None, True, 30))
        self.assertIn("manual", hourly.why_idle({"total": 3}, "hold: x", True, None))
        self.assertEqual(hourly.why_idle({"total": 3}, "hold: 5-hour limit 70% used", True, 30), "hold: 5-hour limit 70% used")
        self.assertIn("nothing ready", hourly.why_idle({"total": 3}, None, False, 30))

    def test_report_lists_each_floor_with_what_the_timer_did(self):
        now = time.time()
        floors = {"a": {"counts": {"total": 2, "idle": 2}, "verdict": "hold: limit", "has_work": True, "nudge_minutes": 30},
                  "b": {"counts": {"total": 2, "working": 1, "idle": 1}, "verdict": None, "has_work": True, "nudge_minutes": 30}}
        text = hourly.report(floors, [{"at": now, "floor": "b", "text": "nudged the manager"}], now)
        self.assertIn("- a: 0 working, 2 idle. Idle: hold: limit", text)
        self.assertIn("- b: 1 working, 1 idle. Timer:", text)
        self.assertIn("nudged the manager", text)

    def test_events_are_kept_and_old_ones_left_out(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "e.jsonl"
            hourly.log("a", "old", now=1000, path=path)
            hourly.log("a", "new", now=time.time(), path=path)
            self.assertEqual([e["text"] for e in hourly.events_since(time.time() - 3600, path)], ["new"])


if __name__ == "__main__":
    unittest.main()
