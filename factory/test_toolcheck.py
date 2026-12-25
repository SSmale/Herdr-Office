"""UX-101: toolcheck.py reads tools.json and says what is missing."""
import json
import os
import tempfile
import unittest
from pathlib import Path

import toolcheck


class ToolCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.home = self.tmp / "home"
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.home.mkdir()

    def listing(self, tools):
        path = self.tmp / "tools.json"
        path.write_text(json.dumps({"tools": tools}))
        return path

    def run_check(self, tools):
        return toolcheck.check(toolcheck.load(self.listing(tools)), home=self.home, path=str(self.bin))

    def test_command_present_and_missing(self):
        exe = self.bin / "present-tool"
        exe.write_text("#!/bin/sh\n")
        exe.chmod(0o755)
        found = self.run_check([
            {"name": "a", "used_by": ["dev"], "command": "present-tool", "install": "x"},
            {"name": "b", "used_by": ["qa"], "command": "no-such-tool", "install": "get b"}])
        self.assertEqual([(t["name"], ok) for t, ok in found], [("a", True), ("b", False)])

    def test_any_of_several_commands(self):
        exe = self.bin / "second"
        exe.write_text("#!/bin/sh\n")
        exe.chmod(0o755)
        found = self.run_check([{"name": "c", "used_by": [], "command": ["first", "second"], "install": "x"}])
        self.assertTrue(found[0][1])

    def test_skill_in_skills_folder_and_in_plugin(self):
        (self.home / ".claude" / "skills" / "mine").mkdir(parents=True)
        (self.home / ".claude" / "plugins" / "cache" / "p" / "1.0" / "skills" / "plug").mkdir(parents=True)
        found = self.run_check([
            {"name": "mine", "used_by": [], "skill": "mine", "install": "x"},
            {"name": "plug", "used_by": [], "skill": "plug", "install": "x"},
            {"name": "gone", "used_by": [], "skill": "gone", "install": "x"}])
        self.assertEqual([ok for _, ok in found], [True, True, False])

    def test_bad_list(self):
        for text in ("not json", json.dumps({"tools": "x"}), json.dumps({"tools": [{"name": "a"}]}),
                     json.dumps({"tools": [{"name": "a", "install": "x"}]})):
            path = self.tmp / "bad.json"
            path.write_text(text)
            with self.assertRaises(ValueError):
                toolcheck.load(path)

    def test_report_and_note(self):
        found = self.run_check([{"name": "b", "used_by": ["qa"], "command": "no-such-tool", "install": "get b"}])
        lines = toolcheck.report(found)
        self.assertIn("missing: b (qa) - get b", lines[0])
        notes = self.tmp / "notes.md"
        notes.write_text("- other: keep\n- toolcheck: old\n")
        toolcheck.leave_note(found, notes)
        self.assertEqual(notes.read_text(), "- other: keep\n- toolcheck: missing b - run factory/toolcheck.py\n")

    def test_complete_machine_leaves_no_note(self):
        notes = self.tmp / "notes.md"
        notes.write_text("- other: keep\n- toolcheck: old\n")
        toolcheck.leave_note([({"name": "a"}, True)], notes)
        self.assertEqual(notes.read_text(), "- other: keep\n")
        self.assertEqual(toolcheck.report([({"name": "a"}, True)]), ["all 1 tools present"])


if __name__ == "__main__":
    unittest.main()
