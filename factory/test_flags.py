import json
import tempfile
import time
import unittest
from pathlib import Path

import flags
import history
import timer


class Flags(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.at = time.mktime(time.strptime("2026-12-24 10:00", "%Y-%m-%d %H:%M"))

    def read(self):
        return json.loads((self.dir / "lamp" / "flagged.json").read_text())

    def test_record_written_when_chased_and_cleared_on_leaving_blocked(self):
        h = {}
        timer.chase_blocked("lamp", {"lamp-dev": "blocked"}, set(), h, self.at, lambda n, m: True, False)
        self.assertEqual(h["_blocked"]["lamp-dev"]["to"], "lamp-manager")
        flags.write(self.dir, "lamp", {"lamp-dev": "blocked"}, h["_blocked"])
        self.assertEqual(self.read()["lamp-dev"]["line"], "flagged to lamp-manager at 10:00")
        timer.chase_blocked("lamp", {"lamp-dev": "working"}, set(), h, self.at + 60, lambda n, m: True, False)
        flags.write(self.dir, "lamp", {"lamp-dev": "working"}, h["_blocked"])
        self.assertEqual(self.read(), {})

    def test_not_flagged_yet_is_red(self):
        flags.write(self.dir, "lamp", {"lamp-dev": "blocked"}, {})
        self.assertEqual(self.read()["lamp-dev"], {"line": "not flagged yet", "red": True})

    def test_manager_is_on_it_after_a_later_report_naming_the_agent(self):
        spells = {"lamp-dev": {"n": 1, "at": self.at, "to": "lamp-manager"}}
        history.add("lamp", "manager", "done", "lamp-dev is waiting on a token", now=__import__("datetime").datetime.fromtimestamp(self.at - 120), state=self.dir)
        flags.write(self.dir, "lamp", {"lamp-dev": "blocked"}, spells)
        self.assertIn("flagged to", self.read()["lamp-dev"]["line"])  # an earlier report does not count
        history.add("lamp", "manager", "done", "lamp-dev unblocked", now=__import__("datetime").datetime.fromtimestamp(self.at + 120), state=self.dir)
        flags.write(self.dir, "lamp", {"lamp-dev": "blocked"}, spells)
        self.assertEqual(self.read()["lamp-dev"], {"line": "manager is on it", "red": False})


if __name__ == "__main__":
    unittest.main()
