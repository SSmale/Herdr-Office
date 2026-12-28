import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk


class Box(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.factory = Path(self.dir.name)
        (self.factory / "state" / "lamp").mkdir(parents=True)
        self.file = self.factory / "state" / "lamp" / "questions.md"
        self.file.write_text("- [ ] dev: Delete the beta bucket? | Yes | No\n")
        self.said = []

    def tearDown(self):
        self.dir.cleanup()

    def tell(self, name, message):
        self.said.append(name)
        return True

    def q(self):
        return desk.questions(self.factory, ["lamp"])[0]

    def test_the_boxs_escalate_choice_tells_both_managers_and_stays_open(self):
        q = self.q()
        ok, why = desk.from_box(self.factory, ["lamp"], q, "Escalate", self.tell, 1000)
        self.assertTrue(ok)
        self.assertEqual(self.said, ["lamp-manager", "building-manager"])
        self.assertEqual(len(desk.questions(self.factory, ["lamp"])), 1)

    def test_an_ordinary_answer_is_not_a_box_command(self):
        self.assertIsNone(desk.from_box(self.factory, ["lamp"], self.q(), "Yes", self.tell, 1000))
        self.assertEqual(self.said, [])

    def test_escalate_by_an_agent_is_refused(self):
        import io
        from contextlib import redirect_stdout
        from unittest import mock
        with mock.patch.object(desk.permit, "terminal", return_value="lamp-dev"), \
                mock.patch.object(desk, "FACTORY", self.factory), redirect_stdout(io.StringIO()) as out:
            (self.factory / "my").mkdir()
            (self.factory / "my" / "floors.json").write_text(json.dumps({"floors": [{"id": "lamp"}]}))
            self.assertEqual(desk.main(["escalate", self.q()["id"]]), 1)
        self.assertIn("only the human", out.getvalue())
        self.assertEqual(self.said, [])

    def test_the_human_closes_a_moot_question_and_it_is_recorded(self):
        q = self.q()
        ok, _ = desk.from_box(self.factory, ["lamp"], q, "Close: already deleted by hand", self.tell, 1000)
        self.assertTrue(ok)
        self.assertEqual(desk.questions(self.factory, ["lamp"]), [])
        row = json.loads((self.factory / "state" / "closed.jsonl").read_text().splitlines()[0])
        self.assertEqual((row["by"], row["why"], row["floor"]), ("the human", "already deleted by hand", "lamp"))

    def test_the_asker_may_close_its_own_but_nobody_else(self):
        q = self.q()
        self.assertFalse(desk.moot(self.factory, q, "lamp-qa", "gone", 1000)[0])
        self.assertEqual(len(desk.questions(self.factory, ["lamp"])), 1)
        self.assertTrue(desk.moot(self.factory, q, "lamp-dev", "gone", 1000)[0])
        self.assertEqual(desk.questions(self.factory, ["lamp"]), [])
        self.assertIn("lamp-dev", (self.factory / "state" / "closed.jsonl").read_text())

    def test_next_lists_each_id_once_even_with_a_duplicated_queue_entry(self):
        line = "- [ ] dev: Delete the beta bucket? | Yes | No\n"
        self.file.write_text(line + line)
        found = desk.questions(self.factory, ["lamp"])
        self.assertEqual(len(found), 1)
        self.assertEqual(len(desk.pick(found + found, set())), 1)
        desk.tick(self.factory, found[0], "questions.md")  # a park or answer closes both copies
        self.assertEqual(desk.questions(self.factory, ["lamp"]), [])


if __name__ == "__main__":
    unittest.main()
