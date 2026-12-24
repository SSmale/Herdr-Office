import pathlib, re, subprocess, sys, unittest

REPO = pathlib.Path(__file__).resolve().parent.parent


class Shots(unittest.TestCase):
    def test_readme_images_exist(self):
        text = (REPO / "README.md").read_text()
        names = re.findall(r"\]\((screenshots/[^)]+)\)", text)
        self.assertTrue(names)
        for n in names:
            self.assertTrue((REPO / n).is_file(), f"README names {n}, which is not in screenshots/")

    def test_list_has_new_views_and_readme_uses_them(self):
        out = subprocess.run([sys.executable, str(REPO / "factory/shots.py"), "--list"], capture_output=True, text=True).stdout.split()
        text = (REPO / "README.md").read_text()
        for n in ("remote-floor", "settings"):
            self.assertIn(n, out)
            self.assertIn(f"screenshots/{n}.jpg", text)


if __name__ == "__main__":
    unittest.main()
