import json
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = json.loads((HERE / "role_names.json").read_text())
MAIN = (HERE / "mods" / "factory" / "main.js").read_text()


class RoleNames(unittest.TestCase):
    def test_every_role_text_has_a_full_name(self):
        for f in (HERE / "roles").glob("*.md"):
            if not f.name.startswith("_"):
                self.assertIn(f.stem, NAMES, f.stem)

    def test_codes_in_the_panel_have_a_full_name(self):
        codes = re.search(r"const ROLES = \[(.*?)\]", MAIN).group(1)
        for code in re.findall(r'"(\w+)"', codes):
            self.assertIn(code.lower(), NAMES, code)

    def test_a_full_name_is_longer_than_its_code(self):
        for code, name in NAMES.items():
            if code != "ci" and name != code and "-" not in code and len(code) < 6:
                self.assertGreater(len(name), len(code), code)

    def test_panel_falls_back_to_the_raw_name(self):
        self.assertRegex(MAIN, r'const roleName = \(code\) => \{ const n = ROLE_NAMES\[String\(code\)\.toLowerCase\(\)\]; return n \? .*: String\(code \?\? \"Agent\"\); \}')

    def test_building_staff_codes_have_a_full_name(self):
        for code in ("boss", "care", "desk"):
            self.assertIn(code, NAMES)


if __name__ == "__main__":
    unittest.main()
