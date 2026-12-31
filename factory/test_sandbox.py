import json, os, tempfile, unittest
from pathlib import Path
from unittest import mock

import sandbox

REPO = Path(__file__).resolve().parent.parent


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"

    def test_home_holds_only_the_demo_panel(self):
        sandbox.build(REPO, self.home)
        self.assertEqual(sorted(p.name for p in (self.home / "mods").iterdir()), ["factory"])
        props = json.loads((self.home / "layouts/factory.json").read_text())["children"][0]["content"]["props"]
        self.assertTrue(props["demo"] and props["sandbox"])
        self.assertEqual(props["root"], str(REPO))
        text = "".join(p.read_text() for p in self.home.rglob("*.json"))
        self.assertNotIn("floors.json", text)
        self.assertFalse((self.home / "factory").exists())

    def test_launch_is_in_the_background_and_never_activates(self):
        with tempfile.TemporaryDirectory() as d:
            bundle = Path(d) / "Herdr.app"
            bundle.mkdir()
            for app, first in ((bundle, "open"), (Path(d) / "none.app", "herdr-app")):
                cmd = sandbox.launch_command(self.home, app)
                self.assertEqual(cmd[0], first)
                text = " ".join(cmd)
                self.assertNotIn("osascript", text)
                self.assertNotIn("activate", text)
                if first == "open":
                    self.assertIn("-g", cmd)
                    self.assertIn("-n", cmd)
                    self.assertIn(f"HERDR_APP_HOME={self.home}", cmd)

    def test_focus_check_reports_a_changed_or_unchanged_front_app(self):
        calls = []
        for fronts, want in ((["A", "A"], 0), (["A", "B"], 1), ([None], 2)):
            it = iter(fronts)
            with mock.patch.object(sandbox.time, "sleep"), mock.patch("builtins.print"):
                got = sandbox.focus_check("x", front=lambda: next(it), opener=lambda r: calls.append(r) or 0, closer=lambda: calls.append("close"))
            self.assertEqual(got, want)
        self.assertEqual(calls.count("close"), 2)  # closed once opened; not opened when the front app is unreadable

    def test_environment_carries_no_token_and_points_at_the_sandbox(self):
        with mock.patch.dict(os.environ, {"GH_TOKEN": "x", "GITEA_TOKEN": "y", "ANTHROPIC_API_KEY": "z", "HERDR_FLOOR": "f", "PATH": "/bin"}):
            e = sandbox.env(self.home)
        self.assertEqual(e["HERDR_APP_HOME"], str(self.home))
        self.assertEqual([k for k in e if k not in sandbox.KEEP_ENV and k != "HERDR_APP_HOME"], [])

    def test_two_gate_runs_get_different_short_homes(self):
        a = sandbox.gate_home(os.getpid(), self.home.parent)
        b = sandbox.gate_home(os.getpid(), self.home.parent)
        self.assertNotEqual(a, b)
        self.assertTrue(a.is_dir() and b.is_dir())
        sandbox.build(REPO, a)  # both build at once: no FileExistsError
        sandbox.build(REPO, b)
        self.assertLess(len(str(Path("/tmp") / a.name / "herdr-app.sock")), 90)  # a unix socket path is limited (104 on macOS)

    def test_a_home_of_a_dead_run_is_cleaned_the_next_time(self):
        dead = self.home.parent / "hsg999999999-abc"
        dead.mkdir()
        mine = sandbox.gate_home(os.getpid(), self.home.parent)
        self.assertFalse(dead.exists())
        self.assertTrue(mine.exists())

    def test_check_sh_gives_each_run_a_home_and_removes_it(self):
        text = (REPO / "factory/check.sh").read_text()
        self.assertIn("gate-home $$", text)
        self.assertIn("trap 'rm -rf \"$HERDR_SANDBOX_HOME\"' EXIT", text)

    def test_an_unknown_branch_or_folder_is_refused(self):
        with self.assertRaises(SystemExit):
            sandbox.tree_of("no-such-branch-xyz")

    def test_a_folder_without_the_panel_is_refused(self):
        with self.assertRaises(SystemExit):
            sandbox.tree_of(self.home.parent)

    def test_the_panel_source_never_reads_real_floors_in_sandbox_mode(self):
        src = (REPO / "factory/mods/factory/main.js").read_text()
        self.assertIn("this.sandbox = !!p.demo && !!p.sandbox", src)
        self.assertIn('this.demo ? JSON.stringify({ floors: this.sandbox', src)


if __name__ == "__main__":
    unittest.main()
