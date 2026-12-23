import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import notes
import settings


class Notes(unittest.TestCase):
    def test_a_star_marks_a_key_note(self):
        self.assertEqual(notes.starred("* ship it"), ("ship it", True))
        self.assertEqual(notes.starred("★ ship it"), ("ship it", True))
        self.assertEqual(notes.starred("*bold* text"), ("*bold* text", False))
        self.assertEqual(notes.starred("plain"), ("plain", False))

    def test_parse_reads_notes_and_stars_only(self):
        got = notes.parse("# x\n- dev: one\n- ★ manager: two\nnot a note\n")
        self.assertEqual(got, [{"text": "dev: one", "star": False}, {"text": "manager: two", "star": True}])

    def test_only_the_last_n_are_listed(self):
        text = "".join(f"- dev: n{i}\n" for i in range(150))
        got = notes.last(text, 100)
        self.assertEqual((len(got), got[0]["text"], got[-1]["text"]), (100, "dev: n50", "dev: n149"))
        self.assertEqual(len(notes.parse(text)), 150)  # the file is untouched

    def test_the_cap_comes_from_budget_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "budget.json"
            self.assertEqual(notes.cap(p), 100)
            for value, want in ((30, 30), (0, 100), ("x", 100), (True, 100)):
                p.write_text(json.dumps({"notes": {"cap": value}}))
                self.assertEqual(notes.cap(p), want)

    def test_settings_can_set_the_cap(self):
        with tempfile.TemporaryDirectory() as d:
            p, st = Path(d) / "budget.json", Path(d) / "state"
            p.write_text(json.dumps({"paces": {}, "floors": {}, "week": {}}))
            self.assertTrue(settings.change(p, "notes.cap", "40", 0, None, st))
            self.assertEqual(notes.cap(p), 40)
            self.assertEqual(settings.view(json.loads(p.read_text()), {}, 0)["notes_cap"], 40)
            for bad in ("0", "5000", "x", "2.5"):
                with self.assertRaises(settings.Refused):
                    settings.change(p, "notes.cap", bad, 0, None, st)


if __name__ == "__main__":
    unittest.main()
