import json
import tempfile
import unittest
from pathlib import Path

import conventions

GH = conventions.defaults("github")
GOOD = "## Summary\nDoes it.\n\nCloses #12\n"


class RuleTest(unittest.TestCase):
    def test_table(self):
        cases = [
            ("pr", "feat: add x", GOOD, [], ""),
            ("pr", "feat: add x", "## Summary\nx\n", [], "closing"),
            ("pr", "feat: add x", "Closes #1\n", [], "Summary"),
            ("pr", "add x", GOOD, [], "title"),
            ("pr", "fix(panel): y", "## Summary\nx\nFixes #3", [], ""),
            ("pr", "docs: z", "## Summary\nx\nResolves #3", [], ""),
            ("issue", "", "## Summary\nx", [], ""),
            ("issue", "", "just text", [], "Summary"),
        ]
        for kind, title, body, labels, want in cases:
            with self.subTest(title=title, body=body):
                got = conventions.check_item(GH, kind, title, body, labels)
                self.assertEqual(any(want in f for f in got), bool(want), got)
                if not want:
                    self.assertEqual(got, [])

    def test_required_label_and_override(self):
        rules = conventions.merge(GH, {"labels": {"required_one_of": ["bug", "feature"]}, "pr": {"closing_keyword_required": False}})
        self.assertTrue(conventions.check_item(rules, "issue", "", "## Summary\nx", ["docs"]))
        self.assertEqual(conventions.check_item(rules, "issue", "", "## Summary\nx", ["bug"]), [])
        self.assertEqual(conventions.check_item(rules, "pr", "fix: a", "## Summary\nx", ["bug"]), [])
        self.assertTrue(conventions.check_item(GH, "pr", "fix: a", "## Summary\nx", []))

    def test_floor_file_beats_default(self):
        d = Path(tempfile.mkdtemp())
        self.assertEqual(conventions.rules_for("github", d), GH)
        (d / ".herdr").mkdir()
        (d / ".herdr" / "conventions.json").write_text(json.dumps({"pr": {"required_sections": ["Why"]}}))
        r = conventions.rules_for("github", d)
        self.assertEqual(r["pr"]["required_sections"], ["Why"])
        self.assertTrue(r["pr"]["closing_keyword_required"])

    def test_bad_floor_file_is_ignored_with_default(self):
        d = Path(tempfile.mkdtemp())
        (d / ".herdr").mkdir()
        (d / ".herdr" / "conventions.json").write_text("{nope")
        self.assertEqual(conventions.rules_for("github", d), GH)


class SweepTest(unittest.TestCase):
    def test_finds_stale(self):
        merged = [{"number": 5, "body": "Closes #9", "labels": []}, {"number": 6, "body": "Fixes #10", "labels": []}, {"number": 7, "body": "no link", "labels": []}]
        state = {9: ("open", []), 10: ("closed", [])}
        closed = [{"number": 11, "labels": ["in-progress", "bug"]}, {"number": 12, "labels": ["bug"]}]
        out = conventions.sweep(GH, merged, lambda n: state[n], closed)
        self.assertEqual(len(out), 2)
        self.assertTrue(any("#5" in l and "#9" in l for l in out))
        self.assertTrue(any("#11" in l and "in-progress" in l for l in out))

    def test_clean(self):
        self.assertEqual(conventions.sweep(GH, [], lambda n: ("open", []), []), [])


class TemplatesTest(unittest.TestCase):
    def test_writes_inside_tree_only(self):
        d = Path(tempfile.mkdtemp())
        files = conventions.write_templates(GH, d)
        self.assertIn(".github/PULL_REQUEST_TEMPLATE.md", files)
        self.assertTrue((d / ".github" / "PULL_REQUEST_TEMPLATE.md").is_file())

    def test_refuses_outside_path(self):
        d = Path(tempfile.mkdtemp())
        bad = conventions.merge(GH, {"templates": {"pr": {"../evil.md": "x"}}})
        self.assertRaises(ValueError, conventions.write_templates, bad, d)
        self.assertFalse((d.parent / "evil.md").exists())


class CliTest(unittest.TestCase):
    def test_body_file(self):
        d = Path(tempfile.mkdtemp())
        f = d / "b.md"
        f.write_text("nothing")
        code, out = conventions.cli_body("github", d, "pr", "bad title", f)
        self.assertEqual(code, 1)
        self.assertIn("closing", out)
        f.write_text(GOOD)
        self.assertEqual(conventions.cli_body("github", d, "pr", "feat: a", f), (0, "ok"))


if __name__ == "__main__":
    unittest.main()


class DraftTest(unittest.TestCase):  # FA-174
    ITEM = {"kind": "issue", "number": 7, "title": "bug", "body": "it breaks", "labels": [], "author_association": "NONE"}

    def test_outside_item_without_sections_gets_one_draft_once(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(conventions.draft_outside(d, "a/b", GH, [self.ITEM]), ["conv-7.md"])
            text = (Path(d) / "community" / "conv-7.md").read_text()
            self.assertTrue(text.startswith("https://github.com/a/b/issues/7\n"))
            self.assertIn("please fill the template", text)
            self.assertEqual(conventions.draft_outside(d, "a/b", GH, [self.ITEM]), [])
            (Path(d) / "community" / "sent").mkdir()
            (Path(d) / "community" / "conv-7.md").rename(Path(d) / "community" / "sent" / "conv-7.md")
            self.assertEqual(conventions.draft_outside(d, "a/b", GH, [self.ITEM]), [])

    def test_owner_items_and_clean_items_get_none(self):
        with tempfile.TemporaryDirectory() as d:
            own = dict(self.ITEM, author_association="OWNER")
            self.assertEqual(conventions.draft_outside(d, "a/b", GH, [own]), [])

    def test_draft_is_a_parsed_community_draft(self):
        import community
        with tempfile.TemporaryDirectory() as d:
            conventions.draft_outside(d, "a/b", GH, [self.ITEM])
            self.assertEqual(community.count(d), 1)


class LabelCommandsTest(unittest.TestCase):  # FA-174
    def test_one_line_per_stale_label(self):
        rules = {"labels": {"remove_when_closed": ["needs-triage"]}}
        out = conventions.label_commands(rules, "lamp", [{"number": 4, "labels": ["needs-triage", "bug"]}, {"number": 5, "labels": ["bug"]}])
        self.assertEqual(len(out), 1)
        self.assertTrue(out[0].endswith("community.py label lamp 4 remove needs-triage"))
