"""The README names only files, commands and links that exist (FA-138)."""
import pathlib, re, unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
TEXT = (REPO / "README.md").read_text()
GENERATED = {"factory/layouts/factory.json", "factory/mods/factory"}


class ReadmeTest(unittest.TestCase):
    def test_short(self):
        self.assertLessEqual(len(TEXT.splitlines()), 80)

    def test_links_open(self):
        for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", TEXT):
            if not target.startswith("http"):
                self.assertTrue((REPO / target).exists(), target)

    def test_paths_and_commands_exist(self):
        for token in re.findall(r"`([^`]+)`", TEXT):
            for word in token.split():
                if re.match(r"^(factory|docs)/[\w./-]+$", word) and word not in GENERATED:
                    self.assertTrue((REPO / word).exists(), word)

    def test_tables_at_most_8_rows(self):
        for table in re.findall(r"(?:^\|.*\n)+", TEXT, re.M):
            self.assertLessEqual(len(table.splitlines()) - 2, 8)

    def test_moved_section_exists(self):
        self.assertIn("## Day to day: what looks after itself", (REPO / "docs/running-agents.md").read_text())


if __name__ == "__main__":
    unittest.main()
