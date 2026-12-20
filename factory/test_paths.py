import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths


class Missing(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.repo = self.tmp / "repo"
        (self.repo / "docs").mkdir(parents=True)
        (self.repo / "docs" / "here.md").write_text("x")
        self.state = self.tmp / "state"

    def said(self, text):
        return paths.refused_once(self.state, [text], [self.repo])

    def test_an_existing_relative_path_passes(self):
        self.assertEqual(self.said("Read docs/here.md first"), [])

    def test_a_missing_relative_path_is_refused_once_by_name(self):
        self.assertEqual(self.said("Read docs/operations.md first"), ["write the full path of docs/operations.md"])
        self.assertEqual(self.said("Read docs/operations.md first"), [])

    def test_a_missing_path_with_a_folder_and_extension_is_refused(self):
        self.assertEqual(self.said("see src/app/main.py."), ["write the full path of src/app/main.py"])

    def test_absolute_paths_and_urls_are_never_refused(self):
        self.assertEqual(self.said("open /nowhere/docs/x.md and https://example.com/docs/x.md and ~/a/b.md"), [])

    def test_prose_with_a_slash_is_not_a_path(self):
        self.assertEqual(self.said("and/or either/or, 1.5/2"), [])

    def test_either_root_counts(self):
        other = self.tmp / "other"
        (other / "docs").mkdir(parents=True)
        (other / "docs" / "there.md").write_text("x")
        self.assertEqual(paths.refused_once(self.state, ["docs/there.md"], [self.repo, other]), [])


if __name__ == "__main__":
    unittest.main()
