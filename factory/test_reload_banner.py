import json, pathlib, tempfile, unittest, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import types
HERE_REPO = pathlib.Path('.')
sys.modules.setdefault('public', types.SimpleNamespace(PUBLIC=HERE_REPO, REPO=HERE_REPO))  # the real one is personal
import land

HERE = pathlib.Path(__file__).resolve().parent


class ReloadBanner(unittest.TestCase):
    def test_land_never_switches_the_layout(self):
        self.assertNotIn("layout.switch", (HERE / "land.py").read_text().replace("never switches the layout", ""))

    def test_shots_has_no_switch_outside_the_sandbox(self):
        src = (HERE / "shots.py").read_text()
        self.assertEqual(src.count("layout.switch"), 2)  # both inside the sandbox loop
        self.assertIn("sys.exit", src.split("def main")[1].split("sandbox.open_sandbox")[0])

    def ask(self, answer, at_offset=0):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "reload.json"
            def app():
                f.write_text(json.dumps({"answer": answer, "at": 1000 + at_offset}))
            return land.ask_reload(f, wait=3, run_app=app, sleep=lambda s: None, clock=lambda: 1000)

    def test_go_carries_on(self):
        self.assertEqual(self.ask("go"), "")

    def test_counting_that_never_ends_is_pending(self):
        self.assertEqual(self.ask("counting"), "reload pending (counting)")

    def test_refused_is_pending(self):
        self.assertEqual(self.ask("refused"), "reload pending (refused)")

    def test_an_old_answer_is_ignored(self):
        self.assertEqual(self.ask("go", -5), "reload pending (no answer)")


if __name__ == "__main__":
    unittest.main()
