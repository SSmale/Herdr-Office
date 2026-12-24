import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import release

os.environ.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")  # a CI runner has no git identity


class Rules(unittest.TestCase):
    def test_bump_follows_the_commit_types(self):
        self.assertEqual(release.bump("1.2.3", ["fix(x): a", "docs: b"]), "1.2.4")
        self.assertEqual(release.bump("1.2.3", ["fix: a", "feat(panel): b"]), "1.3.0")
        self.assertEqual(release.bump("1.2.3", ["feat!: a", "fix: b"]), "2.0.0")
        self.assertEqual(release.bump("1.2.3", ["fix: a\n\nBREAKING CHANGE: gone"]), "2.0.0")
        self.assertEqual(release.bump("1.2.3", ["docs: only", "chore: x"]), "1.2.4")  # something shipped: patch

    def test_notes_group_and_leave_out_release_commits(self):
        text = release.notes(["feat(panel): History", "fix(guard): a bug", "docs: words", "chore(release): v0.1.0"])
        self.assertIn("### Features", text)
        self.assertIn("- panel: History", text)
        self.assertIn("### Fixes", text)
        self.assertIn("- guard: a bug", text)
        self.assertIn("### Other", text)
        self.assertNotIn("v0.1.0", text)

    def test_a_bad_version_is_refused(self):
        for bad in ("1.2", "v1.2.3", "1.2.3-rc1", ""):
            self.assertFalse(release.valid(bad))
        self.assertTrue(release.valid("0.1.0"))


class Release(unittest.TestCase):
    def repo(self, d):
        def git(*a):
            return subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True, text=True).stdout
        git("init", "-q", "-b", "main")
        (Path(d) / "a").write_text("1")
        git("add", "-A")
        git("commit", "-qm", "feat: start")
        return git

    def test_first_release_then_the_next_from_commits(self):
        with tempfile.TemporaryDirectory() as d:
            git = self.repo(d)
            self.assertEqual(release.release(Path(d), "0.1.0"), "0.1.0")
            self.assertEqual((Path(d) / "VERSION").read_text().strip(), "0.1.0")
            self.assertIn("v0.1.0", git("tag"))
            self.assertIn("First tagged version", (Path(d) / "CHANGELOG.md").read_text())
            with self.assertRaises(SystemExit):  # nothing new
                release.release(Path(d))
            self.assertIsNone(release.release(Path(d), if_new=True))  # the workflow's call: quiet when nothing is new
            (Path(d) / "a").write_text("2")
            git("commit", "-qam", "fix(guard): closes a hole")
            self.assertEqual(release.release(Path(d)), "0.1.1")
            log = (Path(d) / "CHANGELOG.md").read_text()
            self.assertLess(log.index("0.1.1"), log.index("0.1.0"))  # newest first
            self.assertIn("guard: closes a hole", log)

    def test_a_dirty_tree_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            self.repo(d)
            (Path(d) / "a").write_text("changed")
            with self.assertRaises(SystemExit):
                release.release(Path(d), "0.1.0")


class Shots(unittest.TestCase):
    def tree(self, d, listed, present):
        (Path(d) / "docs/screenshots/release").mkdir(parents=True)
        for name in present:
            (Path(d) / "docs/screenshots" / name).parent.mkdir(parents=True, exist_ok=True)
            (Path(d) / "docs/screenshots" / name).write_bytes(b"x")
        if listed is not None:
            (Path(d) / "docs/screenshots/release/1.2.0.txt").write_text("\n".join(f"screenshots/{n}" for n in listed) + "\n")

    def test_listed_files_become_image_links(self):
        with tempfile.TemporaryDirectory() as d:
            self.tree(d, ["a.png", "b.png"], ["a.png", "b.png"])
            text = release.images(Path(d), "1.2.0", "https://x/raw/v1.2.0/")
            self.assertIn("![a.png](https://x/raw/v1.2.0/docs/screenshots/a.png)", text)
            self.assertIn("b.png", text)

    def test_no_list_means_no_images(self):
        with tempfile.TemporaryDirectory() as d:
            self.tree(d, None, [])
            self.assertEqual(release.images(Path(d), "1.2.0"), "")

    def test_a_missing_file_fails_naming_it(self):
        with tempfile.TemporaryDirectory() as d:
            self.tree(d, ["a.png", "gone.png"], ["a.png"])
            with self.assertRaises(SystemExit) as err:
                release.images(Path(d), "1.2.0")
            self.assertIn("gone.png", str(err.exception))

    def test_more_than_three_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            names = [f"{i}.png" for i in range(4)]
            self.tree(d, names, names)
            with self.assertRaises(SystemExit):
                release.images(Path(d), "1.2.0")

    def test_dry_run_prints_the_body_with_images_and_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            git = Release.repo(self, d)
            release.release(Path(d), "1.1.0")
            (Path(d) / "a").write_text("2")
            git("commit", "-qam", "feat: new thing")
            self.tree(d, ["a.png"], ["a.png"])
            git("add", "-A")
            git("commit", "-qm", "docs: shot")
            text = release.release(Path(d), dry_run=True)
            self.assertIn("new thing", text)
            self.assertIn("a.png", text)
            self.assertNotIn("v1.2.0", git("tag"))
            self.assertEqual((Path(d) / "VERSION").read_text().strip(), "1.1.0")


class ShippedVersion(unittest.TestCase):
    def test_version_matches_the_changelog(self):
        root = Path(__file__).resolve().parent.parent
        if not (root / "VERSION").exists():
            self.skipTest("no release cut yet")
        v = (root / "VERSION").read_text().strip()
        self.assertTrue(release.valid(v))
        first = next(l for l in (root / "CHANGELOG.md").read_text().splitlines() if l.startswith("## "))
        self.assertEqual(first.split()[1], v)


if __name__ == "__main__":
    unittest.main()
