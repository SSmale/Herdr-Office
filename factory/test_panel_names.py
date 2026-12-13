import re
import unittest
from pathlib import Path

MAIN = Path(__file__).resolve().parent / "mods" / "factory" / "main.js"


class Names(unittest.TestCase):
    def test_no_state_property_shares_a_name_with_a_method(self):
        """`this.x = ...` over a method `x()` breaks every `this.x()` call at draw time ("not a function")."""
        text = MAIN.read_text()
        body = text[text.index("class Factory "):]
        methods = set(re.findall(r"^  (?:async )?(\w+)\(.*\) \{$", body, re.M)) - {"if", "for", "while", "switch"}
        props = set(re.findall(r"this\.(\w+) = [^=]", body))
        self.assertEqual(sorted(methods & props), [])


if __name__ == "__main__":
    unittest.main()
