import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import audit

T0 = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)


def said(text, at):
    return {"type": "user", "timestamp": at.isoformat(), "message": {"content": text}}


def reply(ident, at, read=0, write=0, out=0):
    usage = {"cache_read_input_tokens": read, "cache_creation_input_tokens": write, "output_tokens": out}
    return {"timestamp": at.isoformat(), "requestId": ident,
            "message": {"id": ident, "model": "claude-sonnet", "usage": usage}}


class Audit(unittest.TestCase):
    def log(self, *entries):
        folder = Path(tempfile.mkdtemp())
        (folder / "a.jsonl").write_text("".join(json.dumps(e) + "\n" for e in entries) + "not json\n")
        return audit.read({folder: ("lamp", "dev")}, T0 - timedelta(days=1))

    def test_a_reply_logged_twice_counts_once_and_old_ones_not_at_all(self):
        rows = self.log(reply("1", T0, read=100), reply("1", T0, read=100, out=10),
                        reply("0", T0 - timedelta(days=3), read=100))
        self.assertEqual([audit.weight(r.usage) for r in rows], [60])

    def test_figures(self):
        rows = self.log(said('<hc from="t1">TASK build it</hc>', T0), reply("1", T0, write=40_000),
                        reply("2", T0 + timedelta(hours=2), write=240_000))
        self.assertEqual([(r.trigger, r.first) for r in rows], [("TASK", True), ("TASK", False)])
        got = audit.figures(rows)
        self.assertEqual(got["replies"], 2)
        self.assertEqual(got["floors"], {"lamp": 100.0})
        self.assertAlmostEqual(got["over_200k"], 85.7, 1)
        self.assertAlmostEqual(got["cold"], 85.7, 1)
        self.assertEqual(got["start"], 40_000)

    def test_report_shows_change_and_flags(self):
        now = audit.figures(self.log(reply("1", T0, write=240_000)))
        text = audit.report(now, {**now, "over_200k": 10.0}, 7, T0)
        self.assertIn("(was 10.0%)", text)
        self.assertIn("Context over 200k", text)


if __name__ == "__main__":
    unittest.main()
