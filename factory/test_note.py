import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk


class Note(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.factory = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def test_typed_text_is_saved_and_listed_as_sent(self):
        file = desk.note(self.factory, "lamp", "add a cat", 1000)
        self.assertIn("add a cat", file.read_text())
        self.assertTrue(list((self.factory / "state" / "lamp" / "sent").glob("*.json")))

    def test_machine_text_and_commands_are_not_tracked(self):
        for text in ("INBOX /x/y.md", "ANSWER a", "<hc from=\"a\">hi</hc>", "/clear", "  ", "DIGEST: x"):
            self.assertIsNone(desk.note(self.factory, "lamp", text, 1000), text)
        self.assertFalse((self.factory / "inbox").exists())


if __name__ == "__main__":
    unittest.main()
