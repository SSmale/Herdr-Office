import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk


def run(state, send_code=0):
    """type_to with a terminal in this state; returns (result, what hc was run with)."""
    calls = []

    def fake(cmd, **kw):
        calls.append(cmd)
        out = json.dumps({"status": {"state": state}}) if cmd[1] == "get" else ""
        return mock.Mock(returncode=send_code if cmd[1] == "send" else 0, stdout=out, stderr="")

    with mock.patch.object(desk.subprocess, "run", fake), mock.patch.object(desk.fresh, "clear"):
        return desk.type_to("lamp-dev", "hello\nthere"), calls


class TypeTo(unittest.TestCase):
    def test_sent_to_the_agent_named(self):
        (ok, why), calls = run("idle")
        self.assertTrue(ok)
        self.assertEqual(calls[-1][1:], ["send", "lamp-dev", "hello there"])

    def test_nothing_sent_at_a_prompt(self):
        (ok, why), calls = run("blocked")
        self.assertFalse(ok)
        self.assertIn("prompt", why)
        self.assertFalse([c for c in calls if c[1] == "send"])

    def test_a_failed_send_says_so(self):
        (ok, why), _ = run("idle", send_code=1)
        self.assertFalse(ok)
        self.assertIn("not sent", why)

    def test_empty_text_is_refused(self):
        self.assertFalse(desk.type_to("lamp-dev", "  ")[0])


if __name__ == "__main__":
    unittest.main()
