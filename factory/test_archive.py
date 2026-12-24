import os
import tempfile
import unittest
from pathlib import Path

import archive


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())

    def put(self, floor, name, text, at):
        p = self.d / "archive" / floor / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        os.utime(p, (at, at))

    def test_empty_when_nothing_is_stored(self):
        self.assertEqual(archive.show(self.d), [])

    def test_newest_first_and_only_text_files(self):
        self.put("lamp", "2026-01-01.md", "old", 1)
        self.put("lamp", "2026-02-01.md", "new", 2)
        self.put("lamp", "shot.png", "x", 3)
        got = archive.show(self.d)
        self.assertEqual([i["text"] for i in got], ["new", "old"])
        self.assertEqual(got[0]["floor"], "lamp")
        self.assertEqual(got[0]["when"], "2026-02-01")

    def test_reading_changes_nothing(self):
        self.put("lamp", "a.md", "t", 1)
        archive.show(self.d)
        self.assertEqual(len(list((self.d / "archive" / "lamp").iterdir())), 1)


if __name__ == "__main__":
    unittest.main()
