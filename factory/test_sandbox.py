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

    def test_environment_carries_no_token_and_points_at_the_sandbox(self):
        with mock.patch.dict(os.environ, {"GH_TOKEN": "x", "GITEA_TOKEN": "y", "ANTHROPIC_API_KEY": "z", "HERDR_FLOOR": "f", "PATH": "/bin"}):
            e = sandbox.env(self.home)
        self.assertEqual(e["HERDR_APP_HOME"], str(self.home))
        self.assertEqual([k for k in e if k not in sandbox.KEEP_ENV and k != "HERDR_APP_HOME"], [])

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
