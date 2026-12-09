import datetime
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import history
import redact
import say

SENTINEL = "ghp_" + "SENTINELsentinelSENTINEL0123456789"
PAT = "github_pat_" + "11ABCDEFG0abcdefghij_klmnopqrstuvwxyz0123456789"


class Redact(unittest.TestCase):
    def test_token_shapes_go(self):
        for token in (SENTINEL, PAT, "gho_" + "a" * 36):
            with self.subTest(token=token[:8]):
                self.assertNotIn(token, redact.clean(f"found {token} in the log"))
        self.assertEqual(redact.clean("ghp_short and a plain sentence"), "ghp_short and a plain sentence")

    def test_the_held_token_goes_whatever_its_shape(self):
        with mock.patch.dict(os.environ, {"GH_TOKEN": "opaque-value-123"}):
            self.assertEqual(redact.clean("x opaque-value-123 y"), "x [token removed] y")

    def test_history_never_keeps_one(self):
        with tempfile.TemporaryDirectory() as d:
            history.add("lamp", "manager", "done", f"leaked {SENTINEL}", datetime.datetime(2026, 12, 9, 7, 5), Path(d))
            written = "".join(p.read_text() for p in Path(d).rglob("*.md"))
        self.assertIn("[token removed]", written)
        self.assertNotIn(SENTINEL, written)

    def test_messages_never_carry_one(self):
        sent = []
        say.send("lamp-manager", f"REPORT dev done: {SENTINEL}", state=lambda n: "idle", put=lambda n, m: sent.append(m) or True)
        self.assertNotIn(SENTINEL, sent[0])

    def test_report_notes_and_asks(self):
        import report
        self.assertNotIn(SENTINEL, report.one_line(f"note {SENTINEL}", 110))


if __name__ == "__main__":
    unittest.main()
