import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk
import proxy
import report

# the budget-tracker's budget questions, reworded and renumbered (built here, not read from factory/state)
BUDGET = [
    "How should the budget categories, the amount and the split be set up?",
    "7. Budget categories, amount and split: which way?",
    "Which categories and monthly amount should the budget split use?",
]


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.factory = Path(self.dir.name)

    def questions(self, *lines):
        path = self.factory / "state" / "lamp" / "questions.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f"{line}\n" for line in lines))

    def answer_file(self, stamp, question, answer):
        inbox = self.factory / "inbox" / "lamp"
        inbox.mkdir(parents=True, exist_ok=True)
        (inbox / f"{stamp}-answer.md").write_text(f"---\nfloor: lamp\nstatus: replied\n---\n\nQuestion from ba: {question}\n\nAnswer: {answer}\n")


class LogAndShow(Base):
    def test_log_appends_and_show_prints_the_page_and_the_decisions(self):
        proxy.page(self.factory, "lamp").parent.mkdir(parents=True)
        proxy.page(self.factory, "lamp").write_text("# lamp\n## Goal\nA lamp.\n")
        proxy.log(self.factory, "lamp", "Which database?", "SQLite", "one file", now=0)
        proxy.log(self.factory, "lamp", "Which login?", "Email link", "nothing to remember", now=86400)
        out = proxy.show(self.factory, "lamp")
        self.assertIn("A lamp.", out)
        self.assertIn("1970-01-01: Which database? -> SQLite (why: one file)", out)
        self.assertLess(out.index("database"), out.index("login"))

    def test_the_same_answer_is_not_logged_twice(self):
        self.assertTrue(proxy.log(self.factory, "lamp", "Which database?", "SQLite", "one file", now=0))
        self.assertFalse(proxy.log(self.factory, "lamp", "Which database?", "SQLite", "one file", now=5))
        self.assertEqual(len(proxy.entries(self.factory, "lamp")), 1)

    def test_show_prints_only_the_last_twenty(self):
        for i in range(25):
            proxy.log(self.factory, "lamp", f"Question {i}?", "yes", "because", now=0)
        out = proxy.show(self.factory, "lamp")
        self.assertIn("Question 24?", out)
        self.assertNotIn("Question 4?", out)

    def test_a_pipe_in_an_answer_does_not_break_the_entry(self):
        proxy.log(self.factory, "lamp", "A | B?", "C | D", "why | x", now=0)
        self.assertEqual(len(proxy.entries(self.factory, "lamp")), 1)

    def test_without_a_page_show_says_how_to_make_one(self):
        self.assertIn("proxy.py seed lamp", proxy.show(self.factory, "lamp"))


class Gate(unittest.TestCase):
    def test_money_security_privacy_and_irreversible_questions_go_to_the_human(self):
        for text in ("Can we spend on a paid plan?", "Should the API token live in the repo?", "Do we store personal data?",
                     "Is it fine to delete the old tickets?", "Migrate the data to the new schema?", "Deploy it to the home server?",
                     "Which password rules apply?", "Is the privacy policy needed?", "What costs money here?",
                     "Drop the transactions table?", "Remove old CSV importer?", "Rewrite git history?", "Rename main branch?",
                     "Store user email addresses?", "Truncate the log?", "Reset the database?", "Keep user data after sign-out?"):
            self.assertEqual(proxy.gate(text), "human", text)

    def test_a_database_or_ui_library_question_stays_on_the_floor(self):
        for text in ("Which database, if we build? | why: it shapes the model | Postgres: fast | SQLite: simple",
                     "Which UI library should the web page use?", "Which test runner?", "Go or Python for the importer?"):
            self.assertEqual(proxy.gate(text), "floor", text)


class Seed(Base):
    def setUp(self):
        super().setUp()
        for i in range(12):
            self.answer_file(f"2026-12-0{i % 9 + 1}T10-00-{i:02d}-ab{i:02d}", f"{i + 1}. Question number {i} about thing{i}? | why: it matters | A | B", f"choice {i}")
        self.answer_file("2026-12-09T20-00-00-zz", "Which database, if we build? | why: shapes the model | Postgres | SQLite", "Postgres")
        self.questions("- [x] ba: Which database, if we build? | Postgres | SQLite", "- [ ] ba: Open one? | yes | no")

    def test_it_writes_a_draft_with_the_answered_questions_as_decisions(self):
        n = proxy.seed(self.factory, "lamp", brief="private/lamp.md")
        self.assertGreaterEqual(n, 10)
        self.assertEqual(len(proxy.entries(self.factory, "lamp")), n)
        text = proxy.page(self.factory, "lamp").read_text()
        self.assertLess(len(text.splitlines()), 60)
        for part in ("Who it is for", "Goal", "v1 scope", "Non-goals", "Principles", "Hard limits", "Defaults for common choices", "private/lamp.md"):
            self.assertIn(part, text)
        self.assertIn("- Database: Postgres", text)
        self.assertIn("- UI library: ?", text)

    def test_it_refuses_to_run_twice(self):
        proxy.seed(self.factory, "lamp")
        before = proxy.page(self.factory, "lamp").read_text()
        with self.assertRaises(FileExistsError):
            proxy.seed(self.factory, "lamp")
        self.assertEqual(proxy.page(self.factory, "lamp").read_text(), before)

    def test_a_later_answer_to_the_same_question_replaces_the_earlier(self):
        self.answer_file("2026-12-10T10-00-00-new", "Which database, if we build? | why: x | Postgres | SQLite", "SQLite after all")
        proxy.seed(self.factory, "lamp")
        rows = [r for r in proxy.entries(self.factory, "lamp") if "database" in r[1]]
        self.assertEqual([r[2] for r in rows], ["SQLite after all"])


class Similar(Base):
    def test_the_reworded_budget_questions_are_found_open_or_answered(self):
        self.questions(f"- [x] ba: {BUDGET[0]} | Monthly | Weekly", "- [ ] ba: Which database, if we build? | Postgres | SQLite")
        for reworded in BUDGET[1:]:
            self.assertEqual(len(proxy.similar(self.factory, "lamp", reworded)), 1, reworded)
        self.questions(f"- [ ] ba: {BUDGET[1]} | Monthly | Weekly")
        self.assertEqual(len(proxy.similar(self.factory, "lamp", BUDGET[2])), 1)

    def test_a_different_topic_finds_nothing(self):
        self.questions(f"- [x] ba: {BUDGET[0]} | Monthly | Weekly")
        self.assertEqual(proxy.similar(self.factory, "lamp", "Which login should operators use?"), [])
        self.assertEqual(proxy.similar(self.factory, "lamp", "Which database, if we build?"), [])

    def test_different_questions_that_share_a_few_words_are_not_repeats(self):
        for old, new in (("Budget page monthly totals?", "Budget page chart?"), ("Import from CSV files?", "Export to CSV files?"),
                         ("Which budget page layout should the report use?", "Which budget export format should the report use?")):
            self.questions(f"- [x] ba: {old} | a | b")
            self.assertEqual(proxy.similar(self.factory, "lamp", new), [], new)

    def test_a_drop_or_reword_names_at_least_two_whole_words(self):
        line = f"- [x] ba: {BUDGET[0]} | Monthly | Weekly"
        self.assertTrue(proxy.names("budget categories", line))
        self.assertFalse(proxy.names("the", line))
        self.assertFalse(proxy.names("budget", line))
        self.assertFalse(proxy.names("budgets categorise", line))  # whole words only

    def test_a_logged_decision_counts(self):
        proxy.log(self.factory, "lamp", BUDGET[0], "Monthly", "simple", now=0)
        self.assertEqual(len(proxy.similar(self.factory, "lamp", BUDGET[2])), 1)


class ReportRefusesAReask(Base):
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

    def ask(self, text):
        return f"{text} | why: it sizes the plan | Monthly (recommended): simple | Weekly: finer"

    def setUp(self):
        super().setUp()
        self.questions(f"- [x] ba: {BUDGET[0]} | Monthly | Weekly")

    def test_a_reworded_reask_is_refused_naming_the_line(self):
        code, said = self.run_report(self.ask(BUDGET[2]))
        self.assertEqual(code, 2)
        self.assertIn(BUDGET[0], said)
        self.assertNotIn(BUDGET[2], (self.factory / "state" / "lamp" / "questions.md").read_text())

    def test_it_goes_through_with_reword_of_or_when_the_old_one_is_dropped(self):
        self.assertEqual(self.run_report(self.ask(BUDGET[2]), extra=["--reword-of", "budget categories, the amount"])[0], 0)
        self.questions(f"- [ ] ba: {BUDGET[0]} | Monthly | Weekly")
        self.assertEqual(self.run_report(self.ask(BUDGET[1]), extra=["--drop", "the amount and the split"])[0], 0)

    def test_a_one_word_or_filler_reword_of_does_not_let_it_through(self):
        for words in ("the", "budget"):
            self.assertEqual(self.run_report(self.ask(BUDGET[2]), extra=["--reword-of", words])[0], 2, words)

    def test_a_new_topic_is_asked(self):
        self.assertEqual(self.run_report(self.ask("Which login should operators use?"))[0], 0)


class AnswerIsLogged(Base):
    def test_an_answer_from_the_panel_appends_a_decision(self):
        (self.factory / "state" / "lamp").mkdir(parents=True)
        line = "ba: Which database, if we build? | why: it shapes the model | Postgres (recommended): fast | SQLite: simple"
        (self.factory / "state" / "lamp" / "questions.md").write_text(f"- [ ] {line}\n")
        (self.factory / "my").mkdir()
        (self.factory / "my" / "floors.json").write_text(json.dumps({"floors": [{"id": "lamp", "name": "Lamp"}]}))
        q = desk.questions(self.factory, ["lamp"])[0]
        self.assertTrue(desk.answer(self.factory, q, "Postgres", lambda *_: True, 0, panel=True))
        self.assertEqual(proxy.entries(self.factory, "lamp"), [["1970-01-01", "Which database, if we build?", "Postgres", "it shapes the model"]])


if __name__ == "__main__":
    unittest.main()
