import tempfile
import unittest
from pathlib import Path

import startup_weight as sw


class Weights(unittest.TestCase):
    def setUp(self):
        t = Path(tempfile.mkdtemp())
        self.factory, self.repo = t / "factory", t / "repo"
        (self.factory / "roles").mkdir(parents=True)
        self.repo.mkdir()
        (self.factory / "roles" / "_floor-rules.md").write_text("a" * 400)
        (self.factory / "roles" / "dev.md").write_text("b" * 800 + "\nRead `docs/guide.md` first.\n")
        (self.factory / "roles" / "qa.md").write_text("c" * 40)
        (self.repo / "CLAUDE.md").write_text("d" * 1200)
        (self.repo / "docs").mkdir()
        (self.repo / "docs" / "guide.md").write_text("g" * 100)

    def test_files_heaviest_first_with_shares_and_absent_listed(self):
        got = sw.role_weight(self.factory, self.repo, "dev", "dev", "notes/handover.md")
        names = [f["name"] for f in got["files"]]
        self.assertEqual(names, ["CLAUDE.md", "roles/dev.md", "roles/_floor-rules.md", "docs/guide.md", "notes/handover.md"])
        self.assertEqual(got["files"][0]["bytes"], 1200)
        self.assertEqual(got["files"][0]["tokens"], 300)
        self.assertEqual(got["files"][-1]["bytes"], None)  # absent, not an error
        self.assertEqual(got["bytes"], 1200 + len("b" * 800 + "\nRead `docs/guide.md` first.\n") + 400 + 100)
        self.assertEqual(got["files"][0]["share"], round(100 * 1200 / got["bytes"]))

    def test_roles_listed_heaviest_first_and_numbered_dev_uses_dev_sheet(self):
        rows = sw.floor_weights(self.factory, self.repo, ["dev", "qa", "dev2"], None)
        self.assertEqual([r["role"] for r in rows], ["dev", "dev2", "qa"])
        self.assertEqual(rows[0]["bytes"], rows[1]["bytes"])

    def test_line_says_estimate(self):
        self.assertIn("estimate", sw.lines(sw.floor_weights(self.factory, self.repo, ["qa"], None))[0])


if __name__ == "__main__":
    unittest.main()
