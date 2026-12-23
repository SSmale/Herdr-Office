import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import codex_outbox


class Command(unittest.TestCase):
    def test_a_report_becomes_report_py_arguments(self):
        argv = codex_outbox.command({"state": "done", "result": "ok", "note": ["a", "b"], "re": ["f"]})
        self.assertEqual(argv[3:], ["done", "ok", "--note", "a", "--note", "b", "--re", "f"])

    def test_an_unknown_state_or_a_missing_result_is_refused(self):
        for bad in ({"state": "fine", "result": "x"}, {"state": "done"}, ["done"]):
            with self.assertRaises(ValueError):
                codex_outbox.command(bad)

    def test_a_list_of_the_wrong_kind_is_refused(self):
        with self.assertRaises(ValueError):
            codex_outbox.command({"state": "done", "result": "x", "ask": "one string"})

    def test_text_is_passed_as_one_argument_never_through_a_shell(self):
        argv = codex_outbox.command({"state": "done", "result": "a; rm -rf / $(x)"})
        self.assertEqual(argv[4], "a; rm -rf / $(x)")


class Handle(unittest.TestCase):
    def test_the_answer_is_written_and_the_file_is_marked_handled(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "r1.json"
            path.write_text(json.dumps({"state": "done", "result": "ok"}))
            ran = mock.Mock(stdout="reported\n", stderr="", returncode=0)
            with mock.patch("codex_outbox.subprocess.run", return_value=ran) as run:
                codex_outbox.handle(path, "t9")
            self.assertEqual(run.call_args.kwargs["env"]["HC_TERMINAL_ID"], "t9")
            self.assertEqual((Path(d) / "r1.out").read_text(), "reported\n")
            self.assertTrue((Path(d) / "r1.done").exists() and not path.exists())

    def test_a_file_that_is_not_json_is_answered_not_crashed_on(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "r2.json"
            path.write_text("{")
            codex_outbox.handle(path, "t9")
            self.assertIn("not reported", (Path(d) / "r2.out").read_text())
