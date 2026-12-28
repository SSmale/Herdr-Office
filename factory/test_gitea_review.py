import json
import tempfile
import unittest
from pathlib import Path

import gitea_review as r

DEVS = ["DEV", "DEV2"]


class Routing(unittest.TestCase):
    def test_the_author_gets_the_review(self):
        self.assertEqual(r.author_dev({"body": "Fixes it.\nAuthor: DEV2"}, DEVS), "DEV2")
        self.assertEqual(r.author_dev({"body": "no marker"}, DEVS), "DEV")  # the first dev when unmarked
        self.assertEqual(r.author_dev({"body": "Author: DEV9"}, DEVS), "DEV")  # unknown dev: the first

    def test_a_tag_sends_it_to_the_tagged_dev(self):
        self.assertEqual(r.tagged("please look @dev2", DEVS), "DEV2")
        self.assertEqual(r.tagged("@demo-dev2 take it", DEVS, floor="demo"), "DEV2")
        self.assertIsNone(r.tagged("@dev3 hm", DEVS))
        self.assertIsNone(r.tagged("email me@dev2.example", DEVS))

    def test_target_prefers_the_tag_then_the_author(self):
        pr = {"body": "Author: DEV"}
        self.assertEqual(r.target(pr, "plain", DEVS), "DEV")
        self.assertEqual(r.target(pr, "@dev2 you", DEVS), "DEV2")

    def test_a_mention_names_any_role(self):
        roles = ["MGR", "DEV", "QA"]
        self.assertEqual(r.mentioned("@qa please check", roles), "QA")
        self.assertEqual(r.mentioned("@demo-qa please", roles, "demo"), "QA")
        self.assertIsNone(r.mentioned("no tag, mail qa@x.io", roles))
        self.assertIsNone(r.mentioned("@ux hi", roles))

    def test_route_unmentioned_issue_comment_wakes_nobody(self):
        pr = {"body": "Author: DEV"}
        self.assertIsNone(r.route(pr, "looks fine", ["DEV", "QA"], thread=False))
        self.assertEqual(r.route(pr, "@qa look", ["DEV", "QA"], thread=False), "QA")
        self.assertEqual(r.route(pr, "@dev2 look", ["DEV", "DEV2"], thread=False), "DEV2")

    def test_route_review_thread_reaches_the_author(self):
        pr = {"body": "Author: DEV2"}
        self.assertEqual(r.route(pr, "rename", ["DEV", "DEV2"], thread=True), "DEV2")
        self.assertEqual(r.route(pr, "@qa too", ["DEV", "DEV2", "QA"], thread=True), "QA")


class Approval(unittest.TestCase):
    def test_nobody_approves_their_own_code(self):
        self.assertFalse(r.may_approve("demo-dev", "DEV", "demo"))
        self.assertFalse(r.may_approve("DEMO-DEV2", "DEV2", "demo"))
        self.assertTrue(r.may_approve("demo-qa", "DEV", "demo"))
        self.assertTrue(r.may_approve("demo-dev2", "DEV", "demo"))  # another dev may review


class Fresh(unittest.TestCase):
    def test_only_new_human_comments_count(self):
        comments = [{"id": 1, "user": {"login": "human"}, "body": "a"}, {"id": 2, "user": {"login": "human"}, "body": "b"},
                    {"id": 3, "user": {"login": "bot"}, "body": "c"}, {"id": 4, "user": {"login": "human"}, "body": "[agent] summary"}]
        out = r.fresh(comments, seen={1}, agents={"bot"})
        self.assertEqual([c["id"] for c in out], [2])


class Payload(unittest.TestCase):
    def test_a_review_is_line_comments_and_one_summary(self):
        p = r.review_payload([{"path": "a.py", "line": 3, "body": "bug"}], "One bug.")
        self.assertEqual(p["event"], "COMMENT")  # never an approval from here
        self.assertEqual(p["comments"], [{"path": "a.py", "new_position": 3, "body": "bug"}])
        self.assertTrue(p["body"].startswith("[agent]"))

    def test_a_finding_without_a_line_is_dropped_into_the_summary(self):
        p = r.review_payload([{"path": "a.py", "body": "general"}], "S")
        self.assertEqual(p["comments"], [])
        self.assertIn("a.py: general", p["body"])


class Poll(unittest.TestCase):
    def run_poll(self, root, pulls, comments, threads=(), floor=None):
        sent = []
        def run(argv):
            url = argv[-1]
            if url.endswith("/reviews"):
                return json.dumps([{"id": 7}] if threads else [])
            if "/reviews/" in url:
                return json.dumps(list(threads))
            return json.dumps(comments if url.endswith("/comments") else pulls)
        floor = floor or {"id": "demo", "roles": ["MGR", "DEV", "DEV2", "QA"], "repo": "o/r"}
        r.poll(floor, run, lambda role, text: sent.append((role, text)), Path(root))
        return sent

    def test_an_unmentioned_comment_wakes_nobody(self):
        pulls = [{"number": 5, "html_url": "u", "body": "Author: DEV2"}]
        comments = [{"id": 11, "user": {"login": "human"}, "body": "rename this", "html_url": "u#c11"}]
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_poll(d, pulls, comments), [])

    def test_a_mention_wakes_only_that_role_once(self):
        pulls = [{"number": 5, "html_url": "http://g/o/r/pulls/5", "body": "Author: DEV2"}]
        comments = [{"id": 11, "user": {"login": "human"}, "body": "@qa rename this", "html_url": "http://g/o/r/pulls/5#c11"}]
        with tempfile.TemporaryDirectory() as d:
            sent = self.run_poll(d, pulls, comments)
            self.assertEqual([s[0] for s in sent], ["QA"])
            self.assertIn("http://g/o/r/pulls/5", sent[0][1])
            self.assertIn("rename this", sent[0][1])
            self.assertEqual(self.run_poll(d, pulls, comments), [])  # not again

    def test_a_review_thread_comment_reaches_the_author(self):
        pulls = [{"number": 5, "html_url": "u", "body": "Author: DEV2"}]
        threads = [{"id": 31, "user": {"login": "human"}, "body": "rename this", "html_url": "u#t31"}]
        with tempfile.TemporaryDirectory() as d:
            sent = self.run_poll(d, pulls, [], threads)
            self.assertEqual([s[0] for s in sent], ["DEV2"])
            self.assertEqual(self.run_poll(d, pulls, [], threads), [])

    def test_a_thread_mention_goes_to_the_mentioned_role(self):
        pulls = [{"number": 5, "html_url": "u", "body": "Author: DEV"}]
        threads = [{"id": 32, "user": {"login": "human"}, "body": "@dev2 yours", "html_url": "u#t"}]
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_poll(d, pulls, [], threads)[0][0], "DEV2")


class Wired(unittest.TestCase):
    def test_only_gitea_floors_are_polled(self):
        self.assertEqual(r.gitea_floors([{"id": "a", "gitea": True}, {"id": "b"}, {"id": "c", "gitea": "yes"}]), ["a"])

    def test_the_timer_runs_poll_all(self):
        src = (Path(__file__).resolve().parent / "timer.py").read_text()
        self.assertIn('"gitea_review.py", ("poll-all",)', src)


if __name__ == "__main__":
    unittest.main()
