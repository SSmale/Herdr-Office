import json
import tempfile
import unittest
from pathlib import Path

import promptlog


class Shape(unittest.TestCase):
    def test_keeps_program_and_subcommand_only(self):
        self.assertEqual(promptlog.shape("Bash", {"command": "git -C /x/y push --force origin main"}), "Bash git push")
        self.assertEqual(promptlog.shape("Bash", {"command": "FOO=secret curl -H 'Authorization: x' http://h"}), "Bash curl")
        self.assertEqual(promptlog.shape("Bash", {"command": "/usr/bin/ls -la"}), "Bash ls")
        self.assertEqual(promptlog.shape("Edit", {"file_path": "/a"}), "Edit")

    def test_odd_program_is_not_kept(self):
        self.assertEqual(promptlog.shape("Bash", {"command": "$(cat key) x"}), "Bash other")


class Entry(unittest.TestCase):
    def test_reads_last_call_from_session_log(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "s.jsonl"
            call = {"message": {"content": [{"type": "tool_use", "id": "tu1", "name": "Bash",
                                             "input": {"command": "gh pr view 5 --token abc"}}]}}
            log.write_text(json.dumps(call) + "\n")
            row = promptlog.entry({"message": "Claude needs your permission to use Bash", "transcript_path": str(log)},
                                  100.0, "herdr", "DEV")
        self.assertEqual((row["tool"], row["shape"], row["id"], row["floor"]), ("Bash", "Bash gh pr", "tu1", "herdr"))
        self.assertNotIn("abc", json.dumps(row))

    def test_falls_back_to_message(self):
        row = promptlog.entry({"message": "Claude needs your permission to use WebFetch"}, 1.0, "", "")
        self.assertEqual((row["tool"], row["shape"]), ("WebFetch", "WebFetch"))


class Report(unittest.TestCase):
    def test_counts_and_repeats(self):
        rows = [{"t": 1e9 + i, "floor": "a", "role": "DEV", "tool": "Bash", "shape": "Bash git push", "id": "", "log": ""}
                for i in range(3)] + [{"t": 1e9, "floor": "b", "role": "QA", "tool": "Edit", "shape": "Edit", "id": "", "log": ""}]
        out = promptlog.report(rows, 14)
        self.assertIn("4 prompt stops", out)
        self.assertIn("- Bash git push: 3", out)
        self.assertIn("- a: 3", out)

    def test_wait_from_result(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "s.jsonl"
            log.write_text(json.dumps({"timestamp": "1970-01-01T00:01:40.000Z", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "tu1"}]}}) + "\n")
            self.assertEqual(promptlog.waits([{"t": 70, "id": "tu1", "log": str(log)}]), [30])

    def test_empty(self):
        self.assertIn("No permission prompts", promptlog.report([], 14))


if __name__ == "__main__":
    unittest.main()
