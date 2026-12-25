import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import nodever

CHECK = Path(__file__).with_name("check.sh")


class NodeVersion(unittest.TestCase):
    def test_major(self):
        self.assertEqual(nodever.major("v10.15.3\n"), 10)
        self.assertEqual(nodever.major("v22.1.0"), 22)
        self.assertEqual(nodever.major(""), 0)
        self.assertEqual(nodever.major("garbage"), 0)

    def snippet(self, home):
        text = CHECK.read_text()
        part = text[text.index("# node path begin"):text.index("# node path end")]
        script = Path(home, "snippet.sh")
        script.write_text(part)
        return subprocess.run(["sh", "-c", f'. "{script}"; echo "$PATH"'], capture_output=True, text=True,
                              env={**os.environ, "HOME": home}).stdout.strip()

    def test_check_puts_newest_nvm_node_first(self):
        with tempfile.TemporaryDirectory() as home:
            for v in ("v10.1.0", "v18.2.0", "v22.3.0"):
                Path(home, ".nvm", "versions", "node", v, "bin").mkdir(parents=True)
            self.assertTrue(self.snippet(home).split(":")[0].endswith("/v22.3.0/bin"))

    def test_check_without_nvm_leaves_path(self):
        with tempfile.TemporaryDirectory() as home:
            self.assertEqual(self.snippet(home), os.environ["PATH"])


if __name__ == "__main__":
    unittest.main()
