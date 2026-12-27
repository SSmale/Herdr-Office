"""End to end: the real panel in the design sandbox, driven with `herdr-app do` (UX-093).
Skipped when there is no herdr-app or no display. Reads results off the clipboard, as the panel's check commands do."""
import shutil, subprocess, time, unittest
from pathlib import Path

import sandbox

REPO = Path(__file__).resolve().parent.parent


@unittest.skipUnless(shutil.which("herdr-app") and shutil.which("pbpaste") and not sandbox.running(), "needs herdr-app on a Mac with no sandbox open")
class DialogClickOff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sandbox.open_sandbox(str(REPO)):
            raise unittest.SkipTest("the sandbox window did not open")
        cls.addClassCleanup(sandbox.close)

    def do(self, cmd):
        r = sandbox.app("do", f"factory.{cmd}")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        time.sleep(0.6)

    def state(self):
        self.do("dialog-state")
        return subprocess.run(["pbpaste"], capture_output=True, text=True).stdout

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


@unittest.skipUnless(shutil.which("herdr-app") and shutil.which("pbpaste") and not sandbox.running(), "needs herdr-app on a Mac with no sandbox open")
class NewAndUpdatedMarks(unittest.TestCase):  # UX-094
    @classmethod
    def setUpClass(cls):
        if sandbox.open_sandbox(str(REPO)):
            raise unittest.SkipTest("the sandbox window did not open")
        cls.addClassCleanup(sandbox.close)

    do = DialogClickOff.do

    def setUp(self):
        self.do("marks-forget")  # nothing seen yet, as on a first start

    def marks(self):
        self.do("marks-state")
        return subprocess.run(["pbpaste"], capture_output=True, text=True).stdout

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


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(shutil.which("herdr-app") and shutil.which("pbpaste") and not sandbox.running(), "needs herdr-app on a Mac with no sandbox open")
class SettingsDraws(unittest.TestCase):  # UX-166: a Settings page that throws while drawing shows no rows
    @classmethod
    def setUpClass(cls):
        if sandbox.open_sandbox(str(REPO)):
            raise unittest.SkipTest("the sandbox window did not open")
        cls.addClassCleanup(sandbox.close)

    do = DialogClickOff.do

    def paste(self):
        return subprocess.run(["pbpaste"], capture_output=True, text=True).stdout

    def test_settings_draws_the_floor_rules_and_scrolls_to_them(self):
        self.do("building")
        self.do("settings")
        time.sleep(1.5)
        self.do("settings-state")
        out = self.paste()
        self.assertRegex(out, r"^settings: drawn rules-rows: \d+$")  # "failed: ..." names what threw
        self.do("scroll-settings bottom")
        time.sleep(1.5)
        self.assertIn("settings bottom | before:", self.paste())
