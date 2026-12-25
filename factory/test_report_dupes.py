import tempfile
import unittest
from pathlib import Path

import report


def floors(**lines):
    root = Path(tempfile.mkdtemp())
    for floor, text in lines.items():
        (root / "state" / floor).mkdir(parents=True)
        (root / "state" / floor / "todos.md").write_text(text)
    return root


OPEN = "- [ ] manager: Install the .NET 10 SDK on the Mac | why | steps | done\n"


class AlreadyAsked(unittest.TestCase):
    def test_same_item_on_another_floor_is_refused(self):
        root = floors(alpha=OPEN, beta="")
        said = report.already_asked(root, "beta", "dev", ["Install the .NET 10 SDK on the Mac so tests run | why | s | d"], [])
        self.assertEqual(len(said), 1)
        self.assertTrue(said[0].startswith("already asked: "))
        self.assertIn("(alpha)", said[0])

    def test_a_changed_seventh_word_still_matches(self):
        root = floors(alpha=OPEN)
        self.assertTrue(report.already_asked(root, "beta", "manager", ["Install the .NET 10 SDK on the Windows | w | s | d"], []))

    def test_a_different_item_passes(self):
        root = floors(alpha=OPEN)
        self.assertFalse(report.already_asked(root, "beta", "manager", ["Approve the release | w | s | d"], []))

    def test_reword_of_and_drop_let_it_through(self):
        root = floors(alpha=OPEN)
        item = ["Install the .NET 10 SDK on the Mac | w | s | d"]
        self.assertFalse(report.already_asked(root, "beta", "manager", item, ["install manager"]))

    def test_answered_or_closed_does_not_block(self):
        root = floors(alpha=OPEN.replace("[ ]", "[x]"))
        self.assertFalse(report.already_asked(root, "beta", "manager", ["Install the .NET 10 SDK on the Mac | w | s | d"], []))

    def test_questions_count_too(self):
        root = floors(alpha="")
        (root / "state" / "alpha" / "questions.md").write_text("- [ ] manager: Which login? | why: x | A: y\n")
        self.assertTrue(report.already_asked(root, "beta", "manager", ["which login | why: z | B: q"], []))

    def test_own_open_item_is_not_a_duplicate(self):
        root = floors(beta=OPEN)
        self.assertFalse(report.already_asked(root, "beta", "manager", ["Install the .NET 10 SDK on the Mac | w | s | d"], []))


class Routing(unittest.TestCase):
    def test_workers_go_to_their_manager_managers_to_the_human(self):
        for role in ("dev", "qa", "ux", "docs", "ba", "res", "sec", "pkg", "infra", "sup"):
            self.assertTrue(report.is_worker(role))
        self.assertFalse(report.is_worker("manager"))


if __name__ == "__main__":
    unittest.main()
