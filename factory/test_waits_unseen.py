"""FA-123: a floor manager's report that work waits on the owner, with nothing open for them, is flagged."""
import datetime
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import health  # noqa: E402
import history  # noqa: E402

CLAIM = "FA-1 and FA-2 wait on the owner; nothing else to do."


class WaitsUnseen(unittest.TestCase):
    def test_a_claim_with_nothing_open_is_flagged(self):
        self.assertEqual(len(health.waits_unseen("lamp", CLAIM, 0)), 1)
        self.assertIn("lamp: waits unseen", health.waits_unseen("lamp", "waiting on the human for FA-3", 0)[0])

    def test_a_claim_with_an_open_item_is_not(self):
        self.assertEqual(health.waits_unseen("lamp", CLAIM, 1), [])

    def test_a_report_without_the_claim_is_not(self):
        self.assertEqual(health.waits_unseen("lamp", "merged FA-4; idle", 0), [])
        self.assertEqual(health.waits_unseen("lamp", "", 0), [])

    def test_the_floors_files_feed_it(self):
        with tempfile.TemporaryDirectory() as d:
            state = Path(d)
            history.add("lamp", "manager", "done", CLAIM, now=datetime.datetime(2026, 12, 24, 9, 0), state=state)
            self.assertEqual(health.latest_manager_report(state, "lamp"), CLAIM)
            self.assertEqual(health.open_for_human(state, "lamp"), 0)
            (state / "lamp" / "todos.md").write_text("- [ ] manager: do x\n- [x] manager: old\n")
            (state / "lamp" / "questions.md").write_text("- [ ] manager: May I?\n")
            self.assertEqual(health.open_for_human(state, "lamp"), 2)


if __name__ == "__main__":
    unittest.main()
