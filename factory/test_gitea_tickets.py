import json
import unittest

import gitea_tickets as g

TICKET = "---\nid: T-1\ntitle: Add search\nstatus: ready\npriority: 2\nepic: E\n---\n## Why\nBecause.\n"


class Round(unittest.TestCase):
    def test_a_ticket_becomes_an_issue_and_comes_back_the_same(self):
        issue = g.to_issue(TICKET)
        self.assertEqual(issue["title"], "T-1: Add search")
        self.assertEqual(issue["labels"], ["status/ready", "priority/2"])
        back = g.from_issue({"index": 7, "title": issue["title"], "body": issue["body"], "labels": issue["labels"], "assignees": [], "state": "open"})
        self.assertEqual(back, TICKET)

    def test_labels_win_over_the_body_so_a_label_change_is_a_status_change(self):
        issue = {"index": 7, "title": "T-1: Add search", "body": g.to_issue(TICKET)["body"], "labels": ["status/doing", "priority/1"], "assignees": [], "state": "open"}
        text = g.from_issue(issue)
        self.assertIn("status: doing", text)
        self.assertIn("priority: 1", text)
        self.assertNotIn("status: ready", text)

    def test_a_closed_issue_is_done(self):
        issue = {"index": 7, "title": "T-1: Add search", "body": g.to_issue(TICKET)["body"], "labels": ["status/doing"], "assignees": [], "state": "closed"}
        self.assertIn("status: done", g.from_issue(issue))

    def test_an_issue_with_no_ticket_body_still_shows_on_the_board(self):
        text = g.from_issue({"index": 9, "title": "Fix the thing", "body": "plain words", "labels": "", "assignees": "", "state": "open"})
        self.assertIn("id: I-9", text)
        self.assertIn("title: Fix the thing", text)
        self.assertIn("status: todo", text)
        self.assertTrue(text.endswith("plain words\n"))

    def test_tea_may_give_labels_and_assignees_as_text_lists_or_objects(self):
        self.assertEqual(g.names("status/ready, priority/2"), ["status/ready", "priority/2"])
        self.assertEqual(g.names([{"name": "a"}, "b"]), ["a", "b"])
        self.assertEqual(g.names([{"login": "dev1"}]), ["dev1"])
        self.assertEqual(g.names(None), [])


class Assignment(unittest.TestCase):
    ISSUES = [{"index": 1, "title": "A-1: x", "assignees": ["dev1"], "state": "open"},
              {"index": 2, "title": "A-2: y", "assignees": [], "state": "open"},
              {"index": 3, "title": "A-3: z", "assignees": "dev1,qa", "state": "closed"},
              {"index": 4, "title": "A-4: w", "assignees": [{"login": "dev1"}], "state": "open"}]

    def test_the_dev_gets_only_open_issues_assigned_to_it(self):
        self.assertEqual([i["index"] for i in g.assigned(self.ISSUES, "dev1")], [1, 4])
        self.assertEqual(g.assigned(self.ISSUES, "nobody"), [])


class Pull(unittest.TestCase):
    def test_tickets_from_the_nodes_issue_list_are_named_by_ticket_id(self):
        out = json.dumps([{"index": 7, "title": "T-1: Add search", "body": g.to_issue(TICKET)["body"], "labels": "status/ready,priority/2", "assignees": "", "state": "open"},
                          {"index": 9, "title": "Fix", "body": "", "labels": "", "assignees": "", "state": "open"}])
        files = g.tickets_from(out)
        self.assertEqual([n for n, _ in files], ["T-1.md", "I-9.md"])

    def test_garbage_from_the_node_gives_nothing(self):
        self.assertEqual(g.tickets_from("not json"), [])
        self.assertEqual(g.tickets_from(None), [])
        self.assertEqual(g.tickets_from('{"a": 1}'), [])


if __name__ == "__main__":
    unittest.main()
