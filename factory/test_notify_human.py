import tempfile
import unittest
from pathlib import Path

import notify_human


class Notify(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "state" / "a").mkdir(parents=True)
        self.shown = []

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, *lines):
        (self.root / "state" / "a" / "questions.md").write_text("\n".join(lines) + "\n")

    def check(self):
        return notify_human.check(self.root, self.shown.append)

    def test_tells_once_when_the_count_grows(self):
        self.write("- [ ] manager: one?")
        self.assertEqual(self.check(), "1 waiting for you: a 1")
        self.assertIsNone(self.check())
        self.write("- [ ] manager: one?", "- [ ] manager: two?")
        self.assertEqual(self.check(), "2 waiting for you: a 2")
        self.assertEqual(len(self.shown), 2)

    def test_answers_are_silent_and_closed_ones_not_counted(self):
        self.write("- [ ] manager: one?", "- [x] manager: done?")
        self.check()
        self.write("- [x] manager: one?")
        self.assertIsNone(self.check())
        self.assertEqual(len(self.shown), 1)


if __name__ == "__main__":
    unittest.main()
