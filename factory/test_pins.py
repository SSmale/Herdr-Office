import subprocess
import tempfile
import unittest
from pathlib import Path

import pins

ROOT = Path(__file__).resolve().parent.parent


class Pins(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())

    def test_star_adds_and_unstar_removes(self):
        self.assertEqual(pins.toggle("answer", "lamp", "10:00", "yes", self.d, now=1), "starred")
        self.assertTrue(pins.starred("answer", "lamp", "10:00", "yes", self.d))
        self.assertEqual(pins.toggle("answer", "lamp", "10:00", "yes", self.d), "unstarred")
        self.assertEqual(pins.show(self.d), [])

    def test_reply_is_stored_when_given(self):
        pins.toggle("answer", "lamp", "10:00", "yes", self.d, reply="done", now=1)
        self.assertEqual(pins.show(self.d)[0]["reply"], "done")
        pins.toggle("answer", "lamp", "11:00", "no", self.d, now=2)
        self.assertNotIn("reply", [p for p in pins.show(self.d) if p["when"] == "11:00"][0])

    def test_reply_is_not_in_the_id(self):
        pins.toggle("answer", "lamp", "10:00", "yes", self.d, reply="done", now=1)
        self.assertTrue(pins.starred("answer", "lamp", "10:00", "yes", self.d))
        self.assertEqual(pins.toggle("answer", "lamp", "10:00", "yes", self.d, reply="other"), "unstarred")
        self.assertEqual(pins.show(self.d), [])

    def test_old_pin_without_reply_loads(self):
        (self.d / "pins.json").write_text('[{"id": "x", "kind": "answer", "floor": "a", "when": "1", "text": "t", "at": 1}]')
        self.assertEqual(pins.show(self.d)[0]["text"], "t")

    def test_newest_first(self):
        pins.toggle("report", "a", "1", "old", self.d, now=1)
        pins.toggle("report", "a", "2", "new", self.d, now=2)
        self.assertEqual([p["text"] for p in pins.show(self.d)], ["new", "old"])

    def test_bad_kind_refused(self):
        with self.assertRaises(ValueError):
            pins.toggle("ticket", "a", "1", "x", self.d)

    def test_unreadable_file_is_empty(self):
        (self.d / "pins.json").write_text("not json")
        self.assertEqual(pins.show(self.d), [])

    def test_never_reaches_the_repository(self):
        # the file lives under factory/state/, which git ignores and check.sh refuses if committed
        rel = str(pins.STATE.relative_to(ROOT) / "pins.json")
        self.assertEqual(subprocess.run(["git", "check-ignore", "-q", rel], cwd=ROOT).returncode, 0)
        self.assertEqual(subprocess.run(["git", "ls-files", "factory/state"], cwd=ROOT, capture_output=True, text=True).stdout, "")
        self.assertIn('git ls-files factory/state', (ROOT / "factory/check.sh").read_text())


if __name__ == "__main__":
    unittest.main()
