import importlib.util
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("stop_check", HERE / "stop-check.py")
stop_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stop_check)


class StopCheck(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.factory = Path(self.dir.name)
        (self.factory / "state" / "fl").mkdir(parents=True)
        self.addCleanup(self.dir.cleanup)

    def sent(self, reply=""):
        file = self.factory / "state" / "fl" / "sent" / "m1.json"
        file.parent.mkdir(exist_ok=True)
        file.write_text(json.dumps({"to": "dev", "text": "do it", "reply": reply, "at": 1}))

    def run_hook(self, stdin, name="fl-dev", labels=None):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {"HC_TERMINAL_ID": "t1"}), \
                mock.patch.object(stop_check, "terminal", return_value=(name, labels or {})), \
                mock.patch("sys.stdin", io.StringIO(stdin)), redirect_stdout(out):
            code = stop_check.main(self.factory)
        return code, out.getvalue()

    def test_unreplied_blocks(self):
        self.sent()
        code, out = self.run_hook("{}")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["decision"], "block")
        self.assertIn("m1.md", data["reason"])
        self.assertIn("report.py", data["reason"])

    def test_loop_guard(self):
        self.sent()
        self.assertEqual(self.run_hook('{"stop_hook_active": true}'), (0, ""))

    def test_nothing_unreplied(self):
        self.sent(reply="dev: ok")
        self.assertEqual(self.run_hook("{}"), (0, ""))

    def test_blocked_with_open_ask(self):
        (self.factory / "state" / "fl" / "questions.md").write_text("- [ ] dev: which one?\n")
        self.assertEqual(self.run_hook("{}", labels={"state": "blocked"}), (0, ""))

    def test_blocked_with_nothing_open(self):
        code, out = self.run_hook("{}", labels={"state": "blocked"})
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["decision"], "block")

    def test_manager_ignored(self):
        self.sent()
        self.assertEqual(self.run_hook("{}", name="fl-manager"), (0, ""))

    def test_no_terminal(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch("sys.stdin", io.StringIO("{}")):
            self.assertEqual(stop_check.main(self.factory), 0)

    def test_bad_json_and_errors(self):
        self.assertEqual(self.run_hook("not json"), (0, ""))
        with mock.patch.object(stop_check, "terminal", side_effect=RuntimeError), \
                mock.patch.dict(os.environ, {"HC_TERMINAL_ID": "t1"}), mock.patch("sys.stdin", io.StringIO("{}")):
            self.assertEqual(stop_check.main(self.factory), 0)


if __name__ == "__main__":
    unittest.main()
