import os
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import viapath  # noqa: E402


class ViaPath(unittest.TestCase):
    def test_the_usual_places_are_added_once_at_the_end(self):
        self.assertEqual(viapath.extended("/usr/bin:/bin").split(":")[:2], ["/usr/bin", "/bin"])
        self.assertIn("/usr/local/bin", viapath.extended("/usr/bin"))
        self.assertEqual(viapath.extended("/usr/local/bin").count("/usr/local/bin"), 1)
        self.assertIn("/usr/local/bin", viapath.extended(""))

    def test_chat_and_desk_find_a_via_the_panels_path_lacks(self):
        for module in ("chat", "desk", "remote"):
            env = {**os.environ, "PATH": "/nonexistent"}
            out = subprocess.run([sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {str(HERE)!r}); import {module}, os; print(os.environ['PATH'])"],
                                 capture_output=True, text=True, env=env)
            self.assertIn("/usr/local/bin", out.stdout, module + out.stderr)


if __name__ == "__main__":
    unittest.main()
