import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk
import question
import report

FULL = "Which login? | why: operators cannot sign in until chosen | Email link (recommended): nothing to remember | Password: works offline"


class Parse(unittest.TestCase):
    def test_the_parts_of_a_question(self):
        q = question.parse(FULL + " | pick: any")
        self.assertEqual((q["question"], q["why"], q["any"]), ("Which login?", "operators cannot sign in until chosen", True))
        self.assertEqual(q["choices"], [{"label": "Email link", "consequence": "nothing to remember", "recommended": True},
                                        {"label": "Password", "consequence": "works offline", "recommended": False}])

    def test_pick_one_is_the_default_and_a_recommendation_is_optional(self):
        q = question.parse("Which? | why: it blocks | A: fast | B: slow")
        self.assertFalse(q["any"])
        self.assertEqual([c["recommended"] for c in q["choices"]], [False, False])
        self.assertEqual(question.missing("Which? | why: it blocks | A: fast | B: slow"), [])

    def test_the_mark_may_follow_the_consequence(self):
        [c] = question.parse("Which? | A: fast (Recommended)")["choices"]
        self.assertEqual((c["label"], c["consequence"], c["recommended"]), ("A", "fast", True))

    def test_what_is_missing_is_named(self):
        said = " ".join(question.missing("Which login? | Email link | Password: works offline"))
        self.assertIn("why", said)
        self.assertIn('"Email link"', said)
        self.assertNotIn('"Password"', said)
        self.assertEqual(question.missing("What name? | why: the release waits"), [])


class Report(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.factory = Path(self.dir.name)
        self.state = self.factory / "state" / "lamp"

    def run_report(self, *asks, extra=()):
        argv = ["report.py", "needs-you", "waiting", *extra]
        for ask in asks:
            argv += ["--ask", ask]
        got = mock.Mock(stdout=json.dumps({"name": "lamp-manager"}))
        with mock.patch.object(report, "__file__", str(self.factory / "report.py")), mock.patch.object(sys, "argv", argv), \
                mock.patch.dict("os.environ", {"HC_TERMINAL_ID": "t1"}), mock.patch.object(report.subprocess, "run", return_value=got), \
                mock.patch.object(report.say, "send"), mock.patch("sys.stdout"), mock.patch("sys.stderr") as err:
            try:
                report.main()
                code = 0
            except SystemExit as e:
                code = e.code
        return code, "".join(c.args[0] for c in err.write.call_args_list)

    def asked(self):
        path = self.state / "questions.md"
        return path.read_text() if path.exists() else ""

    def test_a_todo_on_the_same_branch_as_an_open_one_is_refused_once(self):
        first = "Merge the PR for fix/skip-ci | releases skip CI | 1) merge | merged"
        second = "Close the old PR branch | we decided to keep it | 1) do not merge fix/skip-ci | closed"
        report_it = lambda *extra: self.run_report(extra=list(extra))
        self.assertEqual(report_it("--todo", first)[0], 0)
        code, said = report_it("--todo", second)
        self.assertEqual(code, 2)
        self.assertIn("Merge the PR for fix/skip-ci", said)
        self.assertEqual(report_it("--todo", second)[0], 0)  # both stand
        third = "Delete fix/skip-ci | superseded | 1) delete it | gone"
        self.assertEqual(report_it("--drop", "skip-ci", "--todo", third)[0], 0)  # replaced in the same report

    def test_an_incomplete_question_is_refused_once_and_nothing_is_written(self):
        code, said = self.run_report("Which login? | Email link | Password")
        self.assertEqual(code, 2)
        self.assertIn("why", said)
        self.assertIn('"Email link"', said)
        self.assertEqual(self.asked(), "")
        self.assertFalse((self.state / "notes.md").exists())
        self.assertEqual(self.run_report("Which login? | Email link | Password")[0], 0)
        self.assertIn("Which login?", self.asked())

    def test_a_complete_question_is_accepted_first_time(self):
        self.assertEqual(self.run_report(FULL)[0], 0)
        self.assertIn(FULL, self.asked())

    def test_a_long_question_keeps_all_its_choices(self):
        long = "Which? | why: " + "w" * 200 + "".join(f" | C{i}: " + "c" * 150 for i in range(4))
        self.assertEqual(self.run_report(long)[0], 0)
        self.assertIn("C3: " + "c" * 150, self.asked())


class Desk(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.factory = Path(self.dir.name)
        (self.factory / "my").mkdir()
        (self.factory / "my" / "floors.json").write_text(json.dumps({"floors": [{"id": "lamp", "name": "Lamp"}]}))
        (self.factory / "state" / "lamp").mkdir(parents=True)

    def box(self, line):
        (self.factory / "state" / "lamp" / "questions.md").write_text(f"- [ ] dev: {line}\n")
        return desk.named(desk.questions(self.factory, ["lamp"])[0], self.factory)

    def test_the_app_box_shows_why_consequences_recommendation_and_how_many(self):
        q = self.box(FULL + " | pick: any")
        self.assertEqual(q["question"], "Lamp: Which login?\nWhy: operators cannot sign in until chosen")
        self.assertEqual(q["options"], [{"label": "Email link (Recommended)", "description": "nothing to remember"},
                                        {"label": "Password", "description": "works offline"}])
        self.assertTrue(q["multiSelect"])

    def test_a_question_without_the_parts_is_shown_as_before(self):
        q = self.box("merge? | yes | no")
        self.assertEqual((q["question"], q["multiSelect"]), ("Lamp: merge?", False))
        self.assertEqual(q["options"][0], {"label": "yes", "description": "yes"})

    def test_an_unanswered_question_stays_waiting(self):
        self.box(FULL)
        found = desk.questions(self.factory, ["lamp"])
        desk.pick(found, set())
        desk.order(found, {"lamp"})
        self.assertEqual(len(desk.questions(self.factory, ["lamp"])), 1)

    def test_a_parked_question_keeps_its_why_and_choices(self):
        self.box(FULL)
        desk.park(self.factory, desk.questions(self.factory, ["lamp"])[0])
        what, why, steps, done = desk.todos(self.factory, ["lamp"])[0]["text"].split(" | ")
        self.assertIn("operators cannot sign in", why)
        self.assertIn("Email link (recommended): nothing to remember", steps)


if __name__ == "__main__":
    unittest.main()
