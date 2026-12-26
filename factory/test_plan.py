import tempfile
import unittest
from pathlib import Path

import plan

PLAN = "---\nplan_for: {id}\nstatus: {status}\n---\n## Outcome\nx\n## Steps\n- y\n{ex}## Not done\n- z\n"


def ticket(id, status="doing", category="flow"):
    return f"---\nid: {id}\ntitle: t\nstatus: {status}\ncategory: {category}\n---\nbody\n"


def make(tickets, plans=()):
    root = Path(tempfile.mkdtemp())
    for id, text in tickets:
        (root / f"{id}.md").write_text(text)
    for id, text in plans:
        (root / f"{id}.plan.md").write_text(text)
    return root


class Check(unittest.TestCase):
    def test_behaviour_ticket_in_doing_without_a_plan_fails(self):
        self.assertIn("A-1", " ".join(plan.problems(make([("A-1", ticket("A-1"))]))))

    def test_plan_without_exercise_fails(self):
        root = make([("A-1", ticket("A-1"))], [("A-1", PLAN.format(id="A-1", status="approved", ex=""))])
        self.assertIn("Exercise", " ".join(plan.problems(root)))

    def test_plan_with_exercise_passes(self):
        root = make([("A-1", ticket("A-1"))], [("A-1", PLAN.format(id="A-1", status="approved", ex="## Exercise\n`herdr-app do x`\n"))])
        self.assertEqual(plan.problems(root), [])

    def test_docs_and_chore_skip_the_plan(self):
        root = make([("A-1", ticket("A-1", category="docs")), ("A-2", ticket("A-2", "review", "chore"))])
        self.assertEqual(plan.problems(root), [])

    def test_ready_and_done_need_no_plan(self):
        root = make([("A-1", ticket("A-1", "ready")), ("A-2", ticket("A-2", "done"))])
        self.assertEqual(plan.problems(root), [])

    def test_plan_none_exempts(self):
        root = make([("A-1", ticket("A-1").replace("category: flow", "category: flow\nplan: none"))])
        self.assertEqual(plan.problems(root), [])

    def test_a_plan_file_is_not_a_ticket(self):
        import board
        self.assertIsNone(board.ticket(PLAN.format(id="A-1", status="planned", ex="")))


class Review(unittest.TestCase):
    def file(self, status="planned"):
        root = make([], [("A-1", PLAN.format(id="A-1", status=status, ex="## Exercise\nx\n"))])
        return root / "A-1.plan.md"

    def test_approve_sets_status_and_words_the_message(self):
        f = self.file()
        ok, msg = plan.review(f, "approve", "looks fine")
        self.assertTrue(ok)
        self.assertEqual(msg, "PLAN REVIEW A-1: approve\nlooks fine")
        self.assertIn("status: approved", f.read_text())

    def test_changes_keeps_status_and_counts_the_round(self):
        f = self.file()
        ok, msg = plan.review(f, "changes", "split step 2")
        self.assertTrue(ok)
        self.assertTrue(msg.startswith("PLAN REVIEW A-1: changes\nsplit step 2"))
        self.assertIn("status: planned", f.read_text())
        self.assertIn("round: 1", f.read_text())

    def test_second_changes_refused_unless_asked(self):
        f = self.file()
        plan.review(f, "changes", "one")
        ok, why = plan.review(f, "changes", "two")
        self.assertFalse(ok)
        self.assertIn("one round", why)
        self.assertTrue(plan.review(f, "changes", "two", again=True)[0])

    def test_changes_needs_words(self):
        self.assertFalse(plan.review(self.file(), "changes", "")[0])


class Locate(unittest.TestCase):
    def test_plan_of_finds_the_floor_holding_the_file(self):
        import desk
        root = make([], [("A-1", PLAN.format(id="A-1", status="planned", ex="## Exercise\nx\n"))])
        floors = [{"id": "x", "path": str(root.parent / "none")}, {"id": "y", "path": str(root.parent), "tickets": root.name}]
        self.assertEqual(desk.plan_of("A-1", floors), ("y", root / "A-1.plan.md"))
        self.assertEqual(desk.plan_of("A-2", floors), (None, None))


if __name__ == "__main__":
    unittest.main()
