import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sshkey


def floors(d, *items):
    path = f"{d}/floors.json"
    with open(path, "w") as f:
        json.dump({"floors": list(items)}, f)
    return path


class Resolve(unittest.TestCase):
    def test_key_present(self):
        with tempfile.TemporaryDirectory() as d:
            key = f"{d}/id key"
            Path(key).write_text("not a real key")
            command, warning = sshkey.resolve(key)
        self.assertEqual(warning, "")
        self.assertEqual(command, f"ssh -i '{key}' -o IdentitiesOnly=yes -o IdentityAgent=none")

    def test_key_missing_never_falls_back(self):
        command, warning = sshkey.resolve("/nonexistent/key")
        self.assertEqual(command, "false")  # ssh is not run at all, so the human's key is never offered
        self.assertIn("/nonexistent/key", warning)

    def test_no_key_set(self):
        self.assertEqual(sshkey.resolve(""), ("", ""))

    def test_key_content_never_in_output(self):
        with tempfile.TemporaryDirectory() as d:
            key = f"{d}/k"
            Path(key).write_text("SENTINEL-KEY-MATERIAL")
            command, warning = sshkey.resolve(key)
        self.assertNotIn("SENTINEL", command + warning)


class Public(unittest.TestCase):
    def test_public_floor_needs_a_key(self):
        with tempfile.TemporaryDirectory() as d:
            path = floors(d, {"id": "a", "public": True}, {"id": "b", "public": True, "ssh_key": "/k"}, {"id": "c"})
            self.assertIn("public", sshkey.problem("a", path))
            self.assertEqual(sshkey.problem("b", path), "")
            self.assertEqual(sshkey.problem("c", path), "")  # not public: keeps today's behaviour


if __name__ == "__main__":
    unittest.main()
