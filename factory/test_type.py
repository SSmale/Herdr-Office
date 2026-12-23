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


class Remote(unittest.TestCase):
    def test_a_node_address_goes_through_that_floors_hc(self):
        floors = [{"machine": "node1", "via": ["docker", "exec", "hub"]}]
        self.assertEqual(desk.hc_for("node1/t4", floors), ["docker", "exec", "hub", "hc"])
        self.assertEqual(desk.hc_for("lamp-dev", floors), [desk.HC])

    def test_remote_type_runs_the_nodes_hc(self):
        calls = []

        def fake(cmd, **kw):
            calls.append(cmd)
            return mock.Mock(returncode=0, stdout=json.dumps({"status": {"state": "idle"}}), stderr="")

        with mock.patch.object(desk.subprocess, "run", fake), mock.patch.object(desk, "hc_for", lambda t: ["hub", "hc"]):
            self.assertTrue(desk.type_to("node1/t4", "hi")[0])
        self.assertEqual(calls[-1], ["hub", "hc", "send", "node1/t4", "hi"])


if __name__ == "__main__":
    unittest.main()


class RemoteTell(unittest.TestCase):
    def test_copies_the_named_file_to_the_node_and_sends_its_path(self):
        import tempfile
        floor = {"id": "alpha", "machine": "node1", "node_factory": "/f/factory"}
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "inbox" / "alpha").mkdir(parents=True)
            f = root / "inbox" / "alpha" / "a.md"
            f.write_text("hi")
            calls = []

            def run(argv):
                calls.append(argv)
                return json.dumps({"terminals": [{"name": "alpha-manager", "address": "node1/t4", "status": "idle"}]}) if argv[0] == "ls" else ""
            self.assertTrue(desk.remote_tell(floor, "alpha-manager", f"ANSWER {f}", run, root))
        self.assertIn("base64 -d > /f/factory/inbox/alpha/a.md", calls[1][-1])
        self.assertEqual(calls[2], ["send", "node1/t4", "ANSWER /f/factory/inbox/alpha/a.md"])

    def test_a_quote_in_a_floor_value_cannot_break_out_of_the_command(self):
        import tempfile
        floor = {"id": "al'pha", "machine": "node1", "node_factory": "/f/it's"}
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "inbox").mkdir()
            f = root / "inbox" / "a.md"
            f.write_text("hi")
            calls = []

            def run(argv):
                calls.append(argv)
                return json.dumps({"terminals": [{"name": "al'pha-manager", "address": "node1/t4", "status": "idle"}]}) if argv[0] == "ls" else ""
            desk.remote_tell(floor, "al'pha-manager", f"ANSWER {f}", run, root)
        import shlex
        self.assertIn(shlex.quote("/f/it's/inbox/al'pha/a.md"), calls[1][-1])

    def test_nobody_by_that_name_means_not_told(self):
        floor = {"id": "alpha", "machine": "node1"}
        self.assertFalse(desk.remote_tell(floor, "alpha-manager", "x", lambda a: '{"terminals": []}'))
