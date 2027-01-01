"""End to end: the real panel in the design sandbox, driven with `herdr-app do` (UX-093).
Skipped when there is no herdr-app or no display. Answers come through a report file in the sandbox home (FA-203), never the clipboard, and each command is waited for."""
import json, shutil, tempfile, threading, time, unittest
from pathlib import Path

import sandbox

REPO = Path(__file__).resolve().parent.parent




class Panel:
    """Sends a command and waits for the panel's report of that command. The report is one JSON record a line:
    {"ready": true}, then per command {"n", "cmd", "text"} for each answer and {"n", "cmd", "done": true}."""

    def __init__(self, report, send, limit=30, every=0.05):
        self.report, self.send, self.limit, self.every = Path(report), send, limit, every

    def records(self):
        try:
            text = self.report.read_text()
        except FileNotFoundError:
            return []
        return [json.loads(line) for line in text.split("\n")[:-1]]  # the last piece is empty or half written

    def until(self, what, find):
        end = time.monotonic() + self.limit
        while True:
            found = find(self.records())
            if found is not None:
                return found
            if time.monotonic() > end:
                raise AssertionError(f"no answer to {what!r} after {self.limit} s")
            time.sleep(self.every)

    def ready(self):
        self.until("ready", lambda rs: next((r for r in rs if r.get("ready")), None))

    def do(self, cmd):
        """The command's number and what it answered at once (None: nothing)."""
        last = max((r.get("n", 0) for r in self.records()), default=0)
        self.send(cmd)
        n = self.until(cmd, lambda rs: next((r["n"] for r in rs if r.get("done") and r["cmd"] == cmd and r["n"] > last), None))
        return n, next((r["text"] for r in self.records() if r.get("n") == n and "text" in r), None)

    def late(self, n, cmd):
        """The answer a command gives after it is done (a scroll's new position)."""
        return self.until(cmd, lambda rs: next((r["text"] for r in rs if r.get("n") == n and "text" in r), None))

    def repeat(self, cmd, accept):
        end = time.monotonic() + self.limit
        while True:
            text = self.do(cmd)[1]
            if text is not None and accept(text):
                return text
            if time.monotonic() > end:
                raise AssertionError(f"{cmd!r} still answers {text!r} after {self.limit} s")
            time.sleep(self.every)


class Waiting(unittest.TestCase):  # the helper itself, against a fake panel
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.report = Path(tmp.name) / "report.jsonl"

    def write(self, *records):
        with self.report.open("a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))

    def panel(self, send, limit=5):
        return Panel(self.report, send, limit=limit, every=0.01)

    def test_a_late_answer_passes(self):
        answer = threading.Timer(0.1, self.write, ({"n": 1, "cmd": "x", "text": "yes"}, {"n": 1, "cmd": "x", "done": True}))
        self.addCleanup(answer.join)
        self.assertEqual(self.panel(lambda cmd: answer.start()).do("x"), (1, "yes"))

    def test_no_answer_fails_naming_the_command(self):
        with self.assertRaisesRegex(AssertionError, "'dialog-state'"):
            self.panel(lambda cmd: None, limit=0.05).do("dialog-state")

    def test_an_earlier_commands_answer_is_not_taken(self):
        self.write({"n": 1, "cmd": "x", "text": "old"}, {"n": 1, "cmd": "x", "done": True})
        with self.assertRaises(AssertionError):
            self.panel(lambda cmd: None, limit=0.05).do("x")
        self.assertEqual(self.panel(lambda cmd: self.write({"n": 2, "cmd": "x", "done": True})).do("x"), (2, None))

    def test_a_half_written_line_is_left_for_the_next_look(self):
        self.report.write_text('{"ready": true}\n{"n": 1, "cm')
        self.assertEqual(self.panel(None).records(), [{"ready": True}])


@unittest.skipUnless(shutil.which("herdr-app") and not sandbox.running(), "needs herdr-app on a Mac with no sandbox open")
class SandboxCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sandbox.open_sandbox(str(REPO), report=True):
            raise unittest.SkipTest("the sandbox window did not open")
        cls.addClassCleanup(sandbox.close)

        def send(cmd):
            r = sandbox.app("do", f"factory.{cmd}")
            assert r.returncode == 0, f"{cmd}: {r.stdout}{r.stderr}"

        cls.panel = Panel(sandbox.HOME / "report.jsonl", send)
        cls.panel.ready()

    def do(self, cmd):
        return self.panel.do(cmd)


class DialogClickOff(SandboxCase):
    def state(self):
        return self.do("dialog-state")[1]

    def test_click_off_closes_the_dialog_and_keeps_what_was_typed(self):
        self.do("building")
        self.do("ages-sample")  # sample questions
        self.do("top")
        self.assertTrue(self.state().startswith("open: yes; stack: yes"))
        self.do("dialog-type half an answer")
        self.assertIn("reply: half an answer", self.state())
        self.do("dialog-clickoff")
        self.assertTrue(self.state().startswith("open: no; stack: no"))
        self.do("top")  # reopen: the draft is still there
        self.assertIn("reply: half an answer", self.state())


class NewAndUpdatedMarks(SandboxCase):  # UX-094
    def setUp(self):
        self.do("marks-forget")  # nothing seen yet, as on a first start

    def marks(self):
        return self.do("marks-state")[1]

    def test_new_then_updated_then_cleared_by_opening(self):
        self.do("building")
        self.do("ages-sample")  # 3 questions and 3 to-dos, all new
        self.assertEqual(self.marks(), "new: 6; updated: 0")
        self.do("marks-open-first")
        self.assertEqual(self.marks(), "new: 5; updated: 0")
        self.do("marks-reword")  # the seen question's text changes
        self.assertEqual(self.marks(), "new: 5; updated: 1")
        self.do("marks-open-first")  # the first marked one is the reworded question
        self.assertEqual(self.marks(), "new: 5; updated: 0")

    def test_marks_do_not_return_after_a_restart(self):
        self.do("building")
        self.do("ages-sample")
        for _ in range(6):
            self.do("marks-open-first")
        self.assertEqual(self.marks(), "new: 0; updated: 0")
        self.do("marks-restart")  # seen state dropped and read back as a start would
        self.assertEqual(self.marks(), "new: 0; updated: 0")


class SettingsDraws(SandboxCase):  # UX-166: a Settings page that throws while drawing shows no rows
    def test_settings_draws_the_floor_rules_and_scrolls_to_them(self):
        self.do("building")
        self.do("settings")
        out = self.panel.repeat("settings-state", lambda t: "not open or not read yet" not in t)
        self.assertRegex(out, r"^settings: drawn rules-rows: \d+$")  # "failed: ..." names what threw
        n, _ = self.do("scroll-settings bottom")
        self.assertIn("settings bottom | before:", self.panel.late(n, "scroll-settings bottom"))


if __name__ == "__main__":
    unittest.main()
