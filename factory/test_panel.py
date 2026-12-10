"""The panel's pure helpers (factory/mods/factory/text.js), run with node."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

SOURCE = Path(__file__).parent / "mods" / "factory" / "text.js"


def before_enter(was, last, now):
    # run as a plain script, which any node can do
    script = SOURCE.read_text().replace("export ", "") + f"\nconsole.log(JSON.stringify(beforeEnter(...{json.dumps([was, last, now])})));"
    out = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class BeforeEnter(unittest.TestCase):
    """What the box held before Enter, which a text area may answer with a line break of its own."""

    def test_a_break_at_the_end_is_taken_out(self):
        self.assertEqual(before_enter("ab", "abc", "abc\n"), {"text": "abc", "at": 3})

    def test_a_break_in_the_middle_with_its_indent(self):
        self.assertEqual(before_enter("", "  one two", "  one\n   two"), {"text": "  one two", "at": 5})

    def test_the_change_was_already_seen(self):
        self.assertEqual(before_enter("abc", "abc\n", "abc\n"), {"text": "abc", "at": 3})

    def test_enter_that_added_nothing_keeps_the_typed_breaks(self):
        self.assertIsNone(before_enter("a\n", "a\nb", "a\nb"))
        self.assertIsNone(before_enter("a", "ab", "ab"))

    def test_a_selection_replaced_by_the_break_comes_back(self):
        self.assertEqual(before_enter("", "one two three", "one \n three"), {"text": "one two three", "at": 7})


if __name__ == "__main__":
    unittest.main()
