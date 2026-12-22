import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import community

SECRET = "ghs_" + "SECRET123"
LINK = "https://github.com/acme/widgets/issues/7"


def floor_dir(drafts):
    d = Path(tempfile.mkdtemp())
    (d / "community").mkdir()
    for name, text in drafts.items():
        (d / "community" / name).write_text(text)
    return d


class ListTest(unittest.TestCase):
    def test_lists_drafts_with_link_and_reply(self):
        d = floor_dir({"1-widgets-7.md": f"{LINK}\nThanks! Which version?\n", "notes.txt": "x"})
        got = community.drafts(d)
        self.assertEqual(got, [{"file": "1-widgets-7.md", "hash": community.digest("Thanks! Which version?"), "link": LINK, "reply": "Thanks! Which version?", "repo": "acme/widgets", "number": 7, "kind": "issue"}])

    def test_skips_drafts_without_a_github_link(self):
        d = floor_dir({"a.md": "no link here\nhello", "b.md": "https://evil.example/acme/widgets/issues/1\nhi"})
        self.assertEqual(community.drafts(d), [])

    def test_no_folder_is_no_drafts(self):
        self.assertEqual(community.drafts(Path(tempfile.mkdtemp())), [])

    def test_pull_link(self):
        d = floor_dir({"a.md": "https://github.com/acme/widgets/pull/12\nNice"})
        self.assertEqual(community.drafts(d)[0]["number"], 12)
        self.assertEqual(community.drafts(d)[0]["kind"], "pull request")


class HardeningTest(unittest.TestCase):
    def test_edited_since_read_is_refused(self):
        d = floor_dir({"a.md": f"{LINK}\nHello"})
        seen = community.drafts(d)[0]["hash"]
        (d / "community" / "a.md").write_text(f"{LINK}\nSomething else")
        posted = []
        ok, _ = community.send(d, "a.md", lambda: (SECRET, ""), lambda *a: posted.append(a) or "", seen=seen)
        self.assertFalse(ok)
        self.assertEqual(posted, [])

    def test_unchanged_draft_posts(self):
        d = floor_dir({"a.md": f"{LINK}\nHello"})
        ok, _ = community.send(d, "a.md", lambda: (SECRET, ""), lambda *a: "", seen=community.drafts(d)[0]["hash"])
        self.assertTrue(ok)

    def test_dot_repo_refused(self):
        d = floor_dir({"a.md": "https://github.com/../x/issues/1\nhi"})
        self.assertEqual(community.drafts(d), [])

    def test_draft_is_already_moved_while_posting(self):
        d = floor_dir({"a.md": f"{LINK}\nHello"})
        during = []
        community.send(d, "a.md", lambda: (SECRET, ""), lambda *a: during.append((d / "community" / "a.md").exists()) or "")
        self.assertEqual(during, [False])

    def test_redirects_are_not_followed(self):
        self.assertIsNone(community._NoRedirect().redirect_request(None, None, 302, "", {}, "https://x"))


class IsolatedRunTest(unittest.TestCase):
    def test_send_runs_under_python_dash_I(self):
        out = subprocess.run([sys.executable, "-I", str(Path(community.__file__)), "send", "nofloor", "a.md"], capture_output=True, text=True)
        self.assertNotIn("Traceback", out.stderr)
        self.assertEqual(out.returncode, 1)


class SendTest(unittest.TestCase):
    def test_posts_with_the_app_token_then_moves_the_draft(self):
        d = floor_dir({"a.md": f"{LINK}\nHello there\n"})
        seen = []
        ok, msg = community.send(d, "a.md", lambda: (SECRET, ""), lambda repo, n, body, token: seen.append((repo, n, body, token)) or "")
        self.assertTrue(ok, msg)
        self.assertEqual(seen, [("acme/widgets", 7, "Hello there", SECRET)])
        self.assertFalse((d / "community" / "a.md").exists())
        self.assertTrue((d / "community" / "sent" / "a.md").exists())
        self.assertNotIn(SECRET, msg)

    def test_no_app_token_posts_nothing(self):
        d = floor_dir({"a.md": f"{LINK}\nHello"})
        seen = []
        ok, msg = community.send(d, "a.md", lambda: ("", "no token"), lambda *a: seen.append(a) or "")
        self.assertFalse(ok)
        self.assertIn("app", msg.lower())
        self.assertEqual(seen, [])
        self.assertTrue((d / "community" / "a.md").exists())

    def test_failed_post_keeps_the_draft(self):
        d = floor_dir({"a.md": f"{LINK}\nHello"})
        ok, msg = community.send(d, "a.md", lambda: (SECRET, ""), lambda *a: "HTTP 403")
        self.assertFalse(ok)
        self.assertIn("403", msg)
        self.assertNotIn(SECRET, msg)
        self.assertTrue((d / "community" / "a.md").exists())

    def test_path_tricks_refused(self):
        d = floor_dir({"a.md": f"{LINK}\nHello"})
        for name in ("../a.md", "sub/a.md", "missing.md"):
            ok, _ = community.send(d, name, lambda: (SECRET, ""), lambda *a: "")
            self.assertFalse(ok)

    def test_empty_reply_refused(self):
        d = floor_dir({"a.md": f"{LINK}\n\n"})
        ok, _ = community.send(d, "a.md", lambda: (SECRET, ""), lambda *a: "")
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()


class CheckTest(unittest.TestCase):
    def test_check_names_repos_and_never_the_token(self):
        ok, msg = community.check(lambda: (SECRET, ""), lambda token: (["acme/widgets"], ""))
        self.assertTrue(ok)
        self.assertIn("acme/widgets", msg)
        self.assertNotIn(SECRET, msg)

    def test_check_without_token_says_so(self):
        ok, msg = community.check(lambda: ("", "no app_token reference"), lambda token: self.fail("called"))
        self.assertFalse(ok)
        self.assertIn("app_token", msg)

    def test_check_failure_hides_token(self):
        ok, msg = community.check(lambda: (SECRET, ""), lambda token: ([], f"HTTP 401 {SECRET}"))
        self.assertFalse(ok)
        self.assertNotIn(SECRET, msg)

    def test_check_command_is_known(self):
        self.assertEqual(community.main(["check", "../x"]), 2)


class CutShortTest(unittest.TestCase):
    HINT = 'token is exactly 128 characters, probably cut short: store it with -w "$(pbpaste)"'

    def run_check(self, n, err=""):
        fake = "x" * n
        return fake, community.check(lambda: (fake, ""), lambda t: ([], err) if err else (["a/b"], ""))

    def test_128_warns_on_failure_without_the_token(self):
        fake, (ok, msg) = self.run_check(128, "GitHub refused the token (HTTP 401)")
        self.assertFalse(ok)
        self.assertIn(self.HINT, msg)
        self.assertNotIn(fake, msg)

    def test_128_warns_even_when_it_works(self):
        fake, (ok, msg) = self.run_check(128)
        self.assertTrue(ok)
        self.assertIn(self.HINT, msg)
        self.assertNotIn(fake, msg)

    def test_other_lengths_stay_quiet(self):
        for n in (127, 129, 200):
            _, (ok, msg) = self.run_check(n, "GitHub refused the token (HTTP 401)")
            self.assertNotIn("128", msg)
