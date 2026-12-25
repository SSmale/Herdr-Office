"""FA-063: make-token.sh stores a credential in the keychain and 1Password, never in argv or output; health warns on a missing 1Password item."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import health

FACTORY = Path(__file__).resolve().parent
SECRET = "tok" + "en-value-1234"


class MakeToken(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.bin = Path(self.tmp.name)
        log = self.bin / "argv.log"
        for name, body in {
            "open": f'echo "open $*" >> {log}',
            "security": f'echo "security $*" >> {log}; cat >> {self.bin}/security.in',
            "op": f'echo "op $*" >> {log}; cat >> {self.bin}/op.in',
        }.items():
            (self.bin / name).write_text(f"#!/bin/sh\n{body}\n")
            (self.bin / name).chmod(0o755)

    def tearDown(self):
        self.tmp.cleanup()

    def run_it(self, *args, token=SECRET + "\n"):
        env = dict(os.environ, PATH=f"{self.bin}:{os.environ['PATH']}")
        return subprocess.run(["sh", str(FACTORY / "make-token.sh"), *args], input=token, capture_output=True, text=True, env=env)

    def test_each_service_opens_its_page_and_stores_twice(self):
        for service, host in (("gitlab", "gitlab.com"), ("cloudflare", "cloudflare.com"), ("github", "github.com")):
            with self.subTest(service=service):
                for f in self.bin.glob("*.in"), self.bin.glob("argv.log"):
                    for p in f:
                        p.unlink()
                done = self.run_it(service, "lamp")
                self.assertEqual(done.returncode, 0, done.stderr)
                argv = (self.bin / "argv.log").read_text()
                self.assertIn(host, argv.splitlines()[0])
                self.assertIn("security -i", argv)
                self.assertIn("op item create", argv)
                self.assertNotIn(SECRET, argv)
                self.assertIn(SECRET.encode().hex(), (self.bin / "security.in").read_text())
                self.assertIn(SECRET, (self.bin / "op.in").read_text())
                self.assertIn(f"herdr-{service}-lamp", (self.bin / "security.in").read_text())
                self.assertNotIn(SECRET, done.stdout + done.stderr)
                self.assertIn(f"herdr-{service}-lamp", done.stdout)

    def test_unknown_service_or_missing_floor_is_refused(self):
        self.assertNotEqual(self.run_it("aws", "lamp").returncode, 0)
        self.assertNotEqual(self.run_it("gitlab").returncode, 0)
        self.assertNotEqual(self.run_it().returncode, 0)
        self.assertFalse((self.bin / "argv.log").exists())

    def test_no_token_stores_nothing(self):
        done = self.run_it("gitlab", "lamp", token="\n")
        self.assertNotEqual(done.returncode, 0)
        self.assertFalse((self.bin / "security.in").exists())


class No1Password(unittest.TestCase):
    FLOORS = [{"id": "a", "glab_token": "keychain:herdr-gitlab-a"}, {"id": "b", "gh_token": "op://v/i/f"}, {"id": "c"},
              {"id": "d", "gh_token": "keychain:herdr-github-d"}]

    def test_missing_item_warns_present_is_quiet(self):
        seen = []

        def op(argv):
            seen.append(argv)
            return 1 if "herdr-gitlab-a" in argv else 0
        found = health.no_1password(self.FLOORS, op)
        self.assertEqual(len(found), 1)
        self.assertIn("herdr-gitlab-a", found[0])
        self.assertTrue(all(a[:3] == ["op", "item", "get"] and "--fields" in a for a in seen if a[1] != "whoami"))

    def test_op_missing_or_locked_is_one_cannot_check_line(self):
        def gone(argv):
            raise FileNotFoundError
        found = health.no_1password(self.FLOORS, gone)
        self.assertEqual(len(found), 1)
        self.assertIn("cannot check", found[0])
        found = health.no_1password(self.FLOORS, lambda argv: 125)
        self.assertEqual(len(found), 1)
        self.assertIn("cannot check", found[0])

    def test_no_secret_in_output(self):
        found = health.no_1password(self.FLOORS, lambda argv: 1)
        self.assertNotIn(SECRET, "".join(found))


if __name__ == "__main__":
    unittest.main()
