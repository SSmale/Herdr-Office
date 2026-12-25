import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "demo/nodes-demo/scripts/claude-trust.py"
spec = importlib.util.spec_from_file_location("claude_trust", SCRIPT)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)


class ClaudeTrust(unittest.TestCase):
    def run_main(self, before, folders):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".claude.json"
            if before is not None:
                p.write_text(before)
            ct.main(["x", str(p)] + folders)
            return json.loads(p.read_text())

    def test_fresh_image_trusts_the_checkout_and_sets_autocompact(self):
        c = self.run_main(None, ["/home/herdr/work/alpha"])
        self.assertTrue(c["autoCompactEnabled"])
        self.assertTrue(c["hasCompletedOnboarding"])
        p = c["projects"]["/home/herdr/work/alpha"]
        self.assertTrue(p["hasTrustDialogAccepted"])
        self.assertTrue(p["hasCompletedProjectOnboarding"])

    def test_keeps_existing_settings_and_other_projects(self):
        before = json.dumps({"theme": "dark", "projects": {"/x": {"allowedTools": ["a"]}}})
        c = self.run_main(before, ["/x", "/y"])
        self.assertEqual(c["theme"], "dark")
        self.assertEqual(c["projects"]["/x"]["allowedTools"], ["a"])
        self.assertTrue(c["projects"]["/y"]["hasTrustDialogAccepted"])

    def test_sets_a_theme_but_keeps_a_chosen_one_and_a_second_run_changes_nothing(self):
        c = self.run_main(None, ["/a"])
        self.assertEqual(c["theme"], "dark")
        self.assertEqual(self.run_main(json.dumps({"theme": "light"}), ["/a"])["theme"], "light")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".claude.json"
            ct.main(["x", str(p), "/a"])
            first = p.read_text()
            ct.main(["x", str(p), "/a"])
            self.assertEqual(p.read_text(), first)

    def test_a_broken_file_is_replaced(self):
        c = self.run_main("{not json", ["/z"])
        self.assertTrue(c["projects"]["/z"]["hasTrustDialogAccepted"])


if __name__ == "__main__":
    unittest.main()
