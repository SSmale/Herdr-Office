import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import cabinets


class CabinetsTest(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())

    def test_new_makes_a_folder_with_a_memory(self):
        cid = cabinets.make(self.d, "Home Automation!")
        self.assertEqual(cid, "home-automation")
        self.assertIn("Home Automation", (self.d / "cabinets" / cid / "memory.md").read_text())

    def test_new_refuses_a_clash_an_empty_name_and_the_archive(self):
        cabinets.make(self.d, "Lamp")
        for bad in ("lamp", "!!", "Archive"):
            with self.assertRaises(ValueError):
                cabinets.make(self.d, bad)

    def test_list_shows_notes_memory_transcript_and_the_archive_last(self):
        cid = cabinets.make(self.d, "Garden")
        f = self.d / "cabinets" / cid
        (f / "beds.md").write_text("beds")
        (f / "photo.png").write_text("x")
        (f / "transcript.md").write_text("said")
        got = cabinets.listing(self.d, self.d / "nostate")
        self.assertEqual([c["label"] for c in got], ["garden", "Archive"])
        self.assertEqual([n["name"] for n in got[0]["notes"]], ["beds.md"])
        self.assertEqual(got[0]["transcript"], "said")
        self.assertTrue(got[1]["archive"])

    def test_start_is_one_agent_in_the_cabinet_folder_and_listing_starts_nothing(self):
        cid = cabinets.make(self.d, "Garden")
        argv = cabinets.start_argv(self.d, cid)
        self.assertEqual(argv[argv.index("--cwd") + 1], str(self.d / "cabinets" / cid))
        self.assertEqual(argv.count("claude"), 1)
        with self.assertRaises(ValueError):
            cabinets.start_argv(self.d, "nope")

    def test_it_runs_the_way_the_panel_runs_it(self):  # UX-158: `python3 -I` from another folder; the import of archive failed once
        out = subprocess.run([sys.executable, "-I", str(Path(cabinets.__file__)), "list"], cwd="/", capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        import json
        self.assertEqual(json.loads(out.stdout)[-1]["label"], "Archive")


if __name__ == "__main__":
    unittest.main()
