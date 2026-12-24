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


class CountTest(unittest.TestCase):
    def test_zero_n_and_down_after_send(self):
        d = floor_dir({})
        self.assertEqual(community.count(d), 0)
        d = floor_dir({"a.md": f"{LINK}\nhi", "b.md": f"{LINK}\nyo", "c.md": "no link\nx"})
        self.assertEqual(community.count(d), 2)
        (d / "community" / "sent").mkdir()
        (d / "community" / "a.md").rename(d / "community" / "sent" / "a.md")
        self.assertEqual(community.count(d), 1)

    def test_waiting_names_floors_with_drafts_only(self):
        state = Path(tempfile.mkdtemp())
        for floor, n in (("lamp", 2), ("shop", 0), ("bakery", 1)):
            (state / floor / "community").mkdir(parents=True)
            for i in range(n):
                (state / floor / "community" / f"{i}.md").write_text(f"{LINK}\nhi")
        self.assertEqual(community.waiting(state), {"bakery": 1, "lamp": 2})
        self.assertEqual(community.waiting(state, {"lamp"}), {"lamp": 2})


class OrderTest(unittest.TestCase):
    def test_only_floors_with_cm_carry_a_count(self):
        import desk
        root = Path(tempfile.mkdtemp())
        (root / "my").mkdir()
        (root / "my" / "floors.json").write_text(json.dumps({"floors": [{"id": "lamp", "roles": ["DEV", "CM"]}, {"id": "shop", "roles": ["DEV"]}]}))
        for floor in ("lamp", "shop"):
            (root / "state" / floor / "community").mkdir(parents=True)
            (root / "state" / floor / "community" / "a.md").write_text(f"{LINK}\nhi")
        self.assertEqual(desk.drafts_waiting(root, ["lamp", "shop"]), {"lamp": 1})
        community.audit(root / "state" / "lamp", 1, "add", "bug", "ok")
        community.audit(root / "state" / "shop", 1, "add", "bug", "ok")
        self.assertEqual(desk.labels_today(root, ["lamp", "shop"]), {"lamp": 1})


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


class LabelsTest(unittest.TestCase):
    def setUp(self):
        self.fd = Path(tempfile.mkdtemp())
        self.calls = []
        self.have = [{"name": "bug"}, {"name": "needs info"}, {"name": "help-wanted"}]

    def api(self, method, path, token, body=None):
        self.calls.append((method, path, body))
        return (self.have if method == "GET" else None), ""

    def log(self):
        return (self.fd / "community" / "audit.log").read_text().splitlines()

    def test_add_posts_to_the_issue(self):
        ok, msg = community.label(self.fd, "a/b", "7", "add", "bug", SECRET, self.api)
        self.assertTrue(ok, msg)
        self.assertEqual(self.calls[-1], ("POST", "/repos/a/b/issues/7/labels", {"labels": ["bug"]}))
        self.assertNotIn(SECRET, msg)

    def test_remove_deletes_the_label(self):
        ok, _ = community.label(self.fd, "a/b", "7", "remove", "help-wanted", SECRET, self.api)
        self.assertTrue(ok)
        self.assertEqual(self.calls[-1][:2], ("DELETE", "/repos/a/b/issues/7/labels/help-wanted"))

    def test_unknown_label_is_refused_with_no_write(self):
        ok, msg = community.label(self.fd, "a/b", "7", "add", "nope", SECRET, self.api)
        self.assertFalse(ok)
        self.assertEqual([c[0] for c in self.calls], ["GET"])
        self.assertIn("refused: ", self.log()[0])

    def test_bad_arguments_call_nothing(self):
        for number, action, name in (("x", "add", "bug"), ("7", "set", "bug"), ("7", "add", "a b"), ("7", "add", "a/b"), ("7", "add", ".x"), ("7", "add", "x" * 51), ("7", "add", "")):
            self.assertFalse(community.label(self.fd, "a/b", number, action, name, SECRET, self.api)[0], (number, action, name))
        self.assertEqual(self.calls, [])
        self.assertEqual(len(self.log()), 7)

    def test_github_error_is_a_short_reason_without_the_token(self):
        ok, msg = community.label(self.fd, "a/b", "7", "add", "bug", SECRET, lambda *a, **k: (None, f"GitHub refused (HTTP 403) {SECRET}"))
        self.assertFalse(ok)
        self.assertNotIn(SECRET, msg)
        self.assertNotIn(SECRET, "".join(self.log()))

    def test_create_posts_once_and_refuses_an_existing_or_bad_name(self):
        ok, _ = community.create_label(self.fd, "a/b", "triaged", "ABCDEF", SECRET, self.api)
        self.assertTrue(ok)
        self.assertEqual(self.calls[-1], ("POST", "/repos/a/b/labels", {"name": "triaged", "color": "abcdef"}))
        n = len(self.calls)
        for name, color in (("Bug", ""), ("a b", ""), ("../x", ""), ("new", "zzz")):
            self.assertFalse(community.create_label(self.fd, "a/b", name, color, SECRET, self.api)[0], name)
        self.assertEqual([c for c in self.calls[n:] if c[0] != "GET"], [])

    def test_list_labels(self):
        self.assertEqual(community.list_labels("a/b", SECRET, self.api), (True, "bug\nneeds info\nhelp-wanted"))

    def test_every_call_is_audited_and_only_today_counts(self):
        day = 86400 * 3
        community.label(self.fd, "a/b", "7", "add", "bug", SECRET, self.api, now=day)
        community.label(self.fd, "a/b", "8", "add", "nope", SECRET, self.api, now=day * 2)
        community.label(self.fd, "a/b", "9", "remove", "bug", SECRET, self.api, now=day * 2 + 60)
        community.label(self.fd, "a/b", "9", "add", "bug", SECRET, self.api, now=day * 2 + 120)
        self.assertEqual(len(self.log()), 4)
        self.assertEqual(community.labels_today(self.fd, day * 2 + 200), 2)  # the refusal is not counted
        self.assertEqual(community.labels_today(self.fd, day), 1)
        self.assertEqual(community.labels_waiting(self.fd.parent, [self.fd.name], day), {self.fd.name: 1})

    def test_repo_comes_from_the_floor_config_only(self):
        f = Path(tempfile.mkdtemp()) / "floors.json"
        f.write_text(json.dumps({"floors": [{"id": "lamp", "gh_repo": "acme/widgets"}, {"id": "shop"}]}))
        self.assertEqual(community.floor_repo("lamp", f), "acme/widgets")
        self.assertEqual(community.floor_repo("shop", f), "")
        self.assertEqual(community.floor_repo("../x", f), "")

    def test_bad_floor_is_refused(self):
        self.assertEqual(community.main(["label", "../x", "1", "add", "bug"]), 2)


class AutopostTest(unittest.TestCase):
    def setUp(self):
        self.posts = []

    def poster(self, repo, number, body, token):
        self.posts.append((repo, number, body))
        return ""

    def run_it(self, d, on, poster=None):
        return community.autopost(d, on, lambda: (SECRET, ""), poster or self.poster)

    def test_off_posts_nothing_and_keeps_the_draft(self):
        d = floor_dir({"a.md": f"{LINK}\nHello\n"})
        self.assertEqual(self.run_it(d, False), [])
        self.assertEqual(self.posts, [])
        self.assertTrue((d / "community" / "a.md").exists())

    def test_on_posts_once_and_moves_to_sent(self):
        d = floor_dir({"a.md": f"{LINK}\nHello\n"})
        self.assertEqual(self.run_it(d, True), [("a.md", True, "Posted to acme/widgets#7")])
        self.assertEqual(self.posts, [("acme/widgets", 7, "Hello")])
        self.assertTrue((d / "community" / "sent" / "a.md").exists())
        self.assertEqual(self.run_it(d, True), [])
        self.assertEqual(len(self.posts), 1)

    def test_failed_post_leaves_the_draft(self):
        d = floor_dir({"a.md": f"{LINK}\nHello\n"})
        got = self.run_it(d, True, lambda *a: "GitHub refused the post (HTTP 403)")
        self.assertFalse(got[0][1])
        self.assertTrue((d / "community" / "a.md").exists())

    def test_setting_is_read_from_the_floor_config(self):
        f = Path(tempfile.mkdtemp()) / "floors.json"
        f.write_text(json.dumps({"floors": [{"id": "lamp", "community_autopost": True}, {"id": "shop"}, {"id": "odd", "community_autopost": "yes"}]}))
        self.assertTrue(community.autopost_on("lamp", f))
        self.assertFalse(community.autopost_on("shop", f))
        self.assertFalse(community.autopost_on("odd", f))
        self.assertFalse(community.autopost_on("../x", f))


class CloseTest(unittest.TestCase):
    def setUp(self):
        self.fd = Path(tempfile.mkdtemp())
        self.calls = []
        self.item = {"state": "open"}

    def api(self, method, path, token, body=None):
        self.calls.append((method, path, body))
        return (self.item if method == "GET" else None), ""

    def close(self, on=True, repo="a/b", reason="Fixed in 1.2", number="7"):
        return community.close(self.fd, repo, number, reason, SECRET, on, self.api, lambda r, n, b, t: self.calls.append(("COMMENT", r, n, b)) or "")

    def log(self):
        return (self.fd / "community" / "audit.log").read_text().splitlines()

    def test_closes_an_open_issue_after_commenting(self):
        ok, msg = self.close()
        self.assertTrue(ok, msg)
        self.assertEqual(self.calls[1], ("COMMENT", "a/b", 7, "Fixed in 1.2"))
        self.assertEqual(self.calls[2], ("PATCH", "/repos/a/b/issues/7", {"state": "closed", "state_reason": "completed"}))
        self.assertTrue(self.log()[0].endswith(" 7 close - ok"))

    def test_refusals_call_nothing_and_are_logged(self):
        for on, item, number, reason in [(False, {"state": "open"}, "7", "x"), (True, {"state": "open", "pull_request": {}}, "7", "x"),
                                         (True, {"state": "closed"}, "7", "x"), (True, {"state": "open"}, "7", " "), (True, {"state": "open"}, "x7", "x")]:
            self.calls.clear()
            self.item = item
            ok, msg = self.close(on, number=number, reason=reason)
            self.assertFalse(ok)
            self.assertFalse([c for c in self.calls if c[0] in ("COMMENT", "PATCH")], msg)
        self.assertEqual(len(self.log()), 5)
        self.assertTrue(all("refused" in l for l in self.log()))

    def test_close_lines_are_not_label_calls(self):
        self.close()
        self.assertEqual(community.labels_today(self.fd), 0)

    def test_cli_refuses_without_the_setting(self):
        self.assertEqual(community.main(["close", "../x", "1", "--reason", "x"]), 2)
