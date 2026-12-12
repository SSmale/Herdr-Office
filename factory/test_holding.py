import json
import tempfile
import unittest
from pathlib import Path

import holding as mailbox
import desk


class Mailbox(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.f = Path(self.dir.name)
        (self.f / "state").mkdir()
        self.told = []

    def tearDown(self):
        self.dir.cleanup()

    def tell(self, name, message):
        self.told.append((name, message))
        return True

    def limits(self, pct):
        (self.f / "state" / "limits.json").write_text(json.dumps({"five_hour": {"used_percentage": pct}}))

    def test_off_floor_holds_and_wakes_nobody(self):
        ok = desk.post(self.f, "a", "hi", self.tell, 0, running=set())
        self.assertTrue(ok)
        self.assertEqual(self.told, [])
        self.assertEqual([h["id"].split("/")[0] for h in mailbox.listing(self.f, ["a"])], ["a"])

    def test_over_the_limit_holds_a_running_floor_and_timer_releases_when_under(self):
        self.limits(80)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        self.assertEqual(self.told, [])
        self.assertEqual(mailbox.sweep(self.f, {"a"}, self.tell), [])
        self.limits(50)
        self.assertEqual(len(mailbox.sweep(self.f, {"a"}, self.tell)), 1)
        self.assertEqual(self.told[0][0], "a-manager")
        self.assertEqual(mailbox.listing(self.f, ["a"]), [])

    def test_send_now_delivers_at_once(self):
        self.limits(99)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        item = mailbox.listing(self.f, ["a"])[0]["id"]
        self.assertTrue(mailbox.release(self.f, item, self.tell))
        self.assertEqual(len(self.told), 1)

    def test_not_held_when_floor_runs_and_usage_is_low(self):
        self.limits(10)
        desk.post(self.f, "a", "hi", self.tell, 0, running={"a"})
        self.assertEqual(len(self.told), 1)
        self.assertEqual(mailbox.listing(self.f, ["a"]), [])


if __name__ == "__main__":
    unittest.main()
