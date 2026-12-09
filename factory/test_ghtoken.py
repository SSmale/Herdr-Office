import subprocess
import unittest

import ghtoken

SECRET = "github_pat_SECRET123"


def runner(out="", code=0, seen=None):
    def run(argv):
        if seen is not None:
            seen.append(argv)
        return subprocess.CompletedProcess(argv, code, stdout=out, stderr="")
    return run


class ResolveTest(unittest.TestCase):
    def test_keychain(self):
        seen = []
        token, warn = ghtoken.resolve("keychain:my-svc", runner(SECRET + "\n", seen=seen))
        self.assertEqual((token, warn), (SECRET, ""))
        self.assertEqual(seen[0], ["security", "find-generic-password", "-w", "-s", "my-svc"])

    def test_one_password(self):
        seen = []
        token, _ = ghtoken.resolve("op://v/i/f", runner(SECRET, seen=seen))
        self.assertEqual(token, SECRET)
        self.assertEqual(seen[0], ["op", "read", "op://v/i/f"])

    def test_missing_key_means_no_token_and_no_warning(self):
        self.assertEqual(ghtoken.resolve("", runner(SECRET)), ("", ""))
        self.assertEqual(ghtoken.resolve(None, runner(SECRET)), ("", ""))

    def test_failing_command_warns(self):
        token, warn = ghtoken.resolve("keychain:x", runner(SECRET, code=44))
        self.assertEqual(token, "")
        self.assertTrue(warn)
        self.assertNotIn(SECRET, warn)

    def test_missing_program_warns(self):
        def run(argv):
            raise FileNotFoundError(SECRET)
        token, warn = ghtoken.resolve("op://a/b/c", run)
        self.assertEqual(token, "")
        self.assertNotIn(SECRET, warn)

    def test_empty_output_and_unknown_reference_warn(self):
        self.assertTrue(ghtoken.resolve("keychain:x", runner("  \n"))[1])
        token, warn = ghtoken.resolve("bogus", runner(SECRET))
        self.assertEqual(token, "")
        self.assertTrue(warn)
        self.assertNotIn(SECRET, warn)


if __name__ == "__main__":
    unittest.main()
