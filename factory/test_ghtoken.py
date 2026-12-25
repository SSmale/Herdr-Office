import subprocess
import unittest
from pathlib import Path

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


class MainTest(unittest.TestCase):
    def test_each_floor_gets_its_own_reference(self):
        import contextlib
        import io
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/floors.json"
            json.dump({"floors": [{"id": "a", "gh_token": "keychain:one"}, {"id": "b", "gh_token": "op://v/i/f"},
                                  {"id": "c"}]}, open(path, "w"))
            seen = []
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                ghtoken.main("a", path, runner("tok-a", seen=seen))
                ghtoken.main("b", path, runner("tok-b", seen=seen))
                ghtoken.main("c", path, runner("tok-c", seen=seen))
            self.assertEqual(seen, [["security", "find-generic-password", "-w", "-s", "one"], ["op", "read", "op://v/i/f"]])
            self.assertEqual(out.getvalue(), "tok-atok-b")
            self.assertEqual(ghtoken.reference("c", path), "")




PEM = "-----" + "BEGIN RSA PRIVATE " + "KEY-----\nAAAA\n-----END RSA PRIVATE " + "KEY-----\n"


class MintTest(unittest.TestCase):
    def fake(self, seen):
        def signer(pem, data):
            seen["pem"], seen["data"] = pem, data
            return b"\x01\x02sig"

        def fetch(url, jwt):
            seen["url"], seen["jwt"] = url, jwt
            return "ghs_FRESH", ""
        return signer, fetch

    def test_signs_a_short_jwt_and_asks_for_an_installation_token(self):
        import base64
        import json
        seen = {}
        signer, fetch = self.fake(seen)
        token, warn = ghtoken.mint("123", "456", PEM, signer, fetch, now=1000)
        self.assertEqual((token, warn), ("ghs_FRESH", ""))
        self.assertEqual(seen["url"], "https://api.github.com/app/installations/456/access_tokens")
        head, payload, sig = seen["jwt"].split(".")
        pad = lambda s: s + "=" * (-len(s) % 4)
        self.assertEqual(json.loads(base64.urlsafe_b64decode(pad(head))), {"alg": "RS256", "typ": "JWT"})
        self.assertEqual(json.loads(base64.urlsafe_b64decode(pad(payload))), {"iat": 940, "exp": 1540, "iss": "123"})
        self.assertEqual(base64.urlsafe_b64decode(pad(sig)), b"\x01\x02sig")
        self.assertEqual(seen["data"], f"{head}.{payload}".encode())

    def test_failure_never_shows_the_key(self):
        def signer(pem, data):
            raise OSError(PEM)
        token, warn = ghtoken.mint("1", "2", PEM, signer, lambda u, j: self.fail("called"))
        self.assertEqual(token, "")
        self.assertTrue(warn)
        self.assertNotIn("AAAA", warn)

    def test_rejects_ids_that_are_not_numbers(self):
        token, warn = ghtoken.mint("1/../x", "2", PEM, lambda p, d: b"", lambda u, j: ("t", ""))
        self.assertEqual(token, "")
        self.assertTrue(warn)

    def test_key_stored_as_hex_by_the_keychain_is_decoded(self):
        token, _ = ghtoken.read_key("keychain:k", runner(PEM.encode().hex() + "\n"))
        self.assertEqual(token, PEM)

    def test_app_token_for_a_floor_mints_when_it_has_an_app_key_else_reads_the_reference(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/floors.json"
            json.dump({"floors": [
                {"id": "a", "app_id": "1", "app_installation": "2", "app_key": "keychain:k"},
                {"id": "b", "app_token": "keychain:t"}, {"id": "c"}]}, open(path, "w"))
            seen = {}
            signer, fetch = self.fake(seen)
            self.assertEqual(ghtoken.app_token("a", path, runner(PEM), signer, fetch), ("ghs_FRESH", ""))
            self.assertEqual(ghtoken.app_token("b", path, runner("pasted")), ("pasted", ""))
            self.assertEqual(ghtoken.app_token("c", path, runner("x")), ("", ""))

    def test_half_set_app_key_says_what_is_missing(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/floors.json"
            json.dump({"floors": [{"id": "a", "app_key": "keychain:k"}]}, open(path, "w"))
            token, warn = ghtoken.app_token("a", path, runner(PEM))
            self.assertEqual(token, "")
            self.assertIn("app_id", warn)


class CacheTest(unittest.TestCase):
    def setUp(self):
        import json
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = f"{self.tmp.name}/floors.json"
        self.cache = Path(self.tmp.name) / "state"
        json.dump({"floors": [{"id": "a", "app_id": "1", "app_installation": "2", "app_key": "keychain:k"},
                              {"id": "b", "app_token": "keychain:t"}]}, open(self.path, "w"))
        self.calls = 0

    def fetch(self, url, jwt):
        self.calls += 1
        return f"ghs_T{self.calls}", ""

    def get(self, floor, now):
        return ghtoken.app_token(floor, self.path, runner(PEM), lambda p, d: b"sig", self.fetch,
                                 cache_dir=self.cache, now=now)

    def test_reuses_under_fifty_minutes_and_mints_again_after(self):
        self.assertEqual(self.get("a", 1000), ("ghs_T1", ""))
        self.assertEqual(self.get("a", 1000 + 49 * 60), ("ghs_T1", ""))
        self.assertEqual(self.calls, 1)
        self.assertEqual(self.get("a", 1000 + 50 * 60), ("ghs_T2", ""))
        self.assertEqual(self.calls, 2)

    def test_cache_file_is_private_and_outside_the_repository(self):
        self.get("a", 1000)
        files = list(self.cache.iterdir())
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].stat().st_mode & 0o777, 0o600)
        self.assertNotIn("AAAA", files[0].read_text())

    def test_the_pasted_app_token_is_not_cached(self):
        self.assertEqual(ghtoken.app_token("b", self.path, runner("pasted"), cache_dir=self.cache, now=1), ("pasted", ""))
        self.assertFalse(self.cache.exists() and list(self.cache.iterdir()))

    def test_a_changed_installation_drops_the_cache(self):
        import json
        self.get("a", 1000)
        json.dump({"floors": [{"id": "a", "app_id": "1", "app_installation": "3", "app_key": "keychain:k"}]},
                  open(self.path, "w"))
        self.assertEqual(self.get("a", 1001), ("ghs_T2", ""))

    def test_a_broken_cache_is_ignored(self):
        self.get("a", 1000)
        for f in self.cache.iterdir():
            f.write_text("not json")
        self.assertEqual(self.get("a", 1001), ("ghs_T2", ""))

    def test_status_names_what_is_missing_and_the_expiry_never_the_key(self):
        st = ghtoken.status("a", self.path, cache_dir=self.cache, now=1000)
        self.assertIn("app_id 1", st)
        self.assertIn("installation 2", st)
        self.assertIn("no cached token", st)
        self.get("a", 1000)
        self.assertIn("cached token expires in 50 minutes", ghtoken.status("a", self.path, cache_dir=self.cache, now=1000))
        self.assertNotIn("keychain:k", st)
        import json
        json.dump({"floors": [{"id": "a", "app_key": "keychain:k"}]}, open(self.path, "w"))
        st = ghtoken.status("a", self.path, cache_dir=self.cache, now=1000)
        self.assertIn("missing: app_id, app_installation", st)

    def test_the_request_asks_only_for_issue_and_pull_request_rights(self):
        self.assertEqual(ghtoken.RIGHTS, {"issues": "write", "pull_requests": "write"})


if __name__ == "__main__":
    unittest.main()
