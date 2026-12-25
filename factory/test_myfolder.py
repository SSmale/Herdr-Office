"""FA-038: factory/my/ ignores itself; the gate refuses tracked my/ files in a public clone."""
import subprocess
import tempfile
import unittest
from pathlib import Path

import myfolder


def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout


def scratch(origin=None):
    root = Path(tempfile.mkdtemp())
    git(root, "init", "-q")
    if origin:
        git(root, "remote", "add", "origin", origin)
    (root / "factory" / "my").mkdir(parents=True)
    (root / "factory" / "my" / "floors.json").write_text("{}")
    return root


class MyFolder(unittest.TestCase):
    def test_writes_once_never_overwrites(self):
        root = scratch()
        my = root / "factory" / "my"
        myfolder.ensure(my)
        self.assertEqual((my / ".gitignore").read_text(), "*\n")
        (my / ".gitignore").write_text("mine\n")
        myfolder.ensure(my)
        self.assertEqual((my / ".gitignore").read_text(), "mine\n")

    def test_creates_the_folder(self):
        root = Path(tempfile.mkdtemp())
        myfolder.ensure(root / "my")
        self.assertTrue((root / "my" / ".gitignore").is_file())

    def test_gate_fixes_a_folder_made_by_hand(self):
        root = scratch("https://github.com/x/y.git")
        self.assertEqual(myfolder.gate(root), [])
        self.assertEqual(git(root, "status", "--porcelain", "-uall").count("my/"), 0)

    def test_tracked_file_fails_public_without_marker(self):
        root = scratch("git@github.com:x/y.git")
        git(root, "add", "-f", "factory/my/floors.json")
        self.assertEqual(len(myfolder.gate(root)), 1)

    def test_marker_passes_and_add_needs_no_force(self):
        root = scratch("https://github.com/x/y.git")
        my = root / "factory" / "my"
        (my / "private-repo").write_text("")
        self.assertEqual(myfolder.gate(root), [])
        myfolder.ensure(my)
        self.assertFalse((my / ".gitignore").exists())
        git(root, "add", "factory/my")
        self.assertIn("floors.json", git(root, "ls-files", "factory/my"))
        self.assertEqual(myfolder.gate(root), [])

    def test_tracked_file_ok_when_origin_is_not_public(self):
        root = scratch("ssh://git@backup.local/x.git")
        git(root, "add", "-f", "factory/my/floors.json")
        self.assertEqual(myfolder.gate(root), [])


if __name__ == "__main__":
    unittest.main()
