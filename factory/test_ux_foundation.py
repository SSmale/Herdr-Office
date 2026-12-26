import os
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = "private/ui-design-foundation.md"


class UxFoundation(unittest.TestCase):
    def test_role_names_file_and_rules(self):
        text = open(os.path.join(ROOT, "factory/roles/ux-designer.md")).read()
        self.assertIn(PATH, text)
        self.assertIn("foundation wins", text)
        self.assertIn("never commit", text)

    def test_path_is_ignored_by_git(self):
        r = subprocess.run(["git", "check-ignore", "-q", PATH], cwd=ROOT)
        self.assertEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
