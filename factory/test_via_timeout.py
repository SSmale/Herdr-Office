"""FA-108: a floor whose connection is lost must not slow or freeze the refresh (readFloors in text.js, via calls in status.js and remote.py)."""
import json
import re
import shutil
import subprocess
import unittest

import nodever
from pathlib import Path

HERE = Path(__file__).parent
TEXT = (HERE / "mods" / "factory" / "text.js").read_text().replace("export ", "")


def run(body):
    out = subprocess.run(["node", "-"], input=TEXT + body, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-500:]
    return json.loads(out.stdout)


@unittest.skipUnless(nodever.usable(), nodever.REASON)
class HungFloor(unittest.TestCase):
    def test_one_hung_floor_does_not_hold_back_the_others(self):
        got = run("""
const read = (f) => f.id === "far" ? new Promise(() => {}) : Promise.resolve([{ role: "DEV" }]); // a via that hangs
const t0 = Date.now();
readFloors([{ id: "near" }, { id: "far" }, { id: "mid" }], read, { far: [{ role: "OLD" }] }, 300).then((r) =>
  console.log(JSON.stringify({ ms: Date.now() - t0, found: r.found, lost: [...r.unreachable] })));""")
        self.assertLess(got["ms"], 600)
        self.assertEqual(got["lost"], ["far"])
        self.assertEqual(got["found"]["near"], [{"role": "DEV"}])
        self.assertEqual(got["found"]["mid"], [{"role": "DEV"}])
        self.assertEqual(got["found"]["far"], [{"role": "OLD"}])  # last good state kept

    def test_a_floor_that_fails_is_unreachable_and_recovers(self):
        got = run("""
let up = false;
const read = async () => { if (!up) throw new Error("down"); return [1]; };
(async () => { const a = await readFloors([{ id: "x" }], read, {}, 300); up = true; const b = await readFloors([{ id: "x" }], read, {}, 300);
  console.log(JSON.stringify({ a: [...a.unreachable], b: [...b.unreachable] })); })();""")
        self.assertEqual(got, {"a": ["x"], "b": []})


class ViaCallsHaveTimeouts(unittest.TestCase):
    def test_status_js_via_call_has_a_timeout(self):
        src = (HERE / "mods" / "factory" / "status.js").read_text()
        for m in re.finditer(r"exec\(", src):
            call = src[m.start():src.index(";", m.start())]
            self.assertIn("timeout", call, call)

    def test_remote_py_via_calls_have_a_timeout(self):
        src = (HERE / "remote.py").read_text()
        for m in re.finditer(r"subprocess\.run\(", src):
            end = src.index("\n", m.start())
            self.assertIn("timeout", src[m.start():end], src[m.start():end])

    def test_start_keeps_the_long_timeout_and_reads_are_short(self):
        import sys
        from unittest import mock
        sys.path.insert(0, str(HERE))
        import remote
        with mock.patch.object(remote.subprocess, "run") as run:
            run.return_value = mock.Mock(returncode=0, stdout="")
            remote.hc_runner(("ssh", "box"))(["ls"])
            self.assertEqual(run.call_args.kwargs["timeout"], 60)  # start, ready and add launch agents
            remote.hc_runner(("ssh", "box"), remote.VIA_TIMEOUT)(["ls"])
            self.assertEqual(run.call_args.kwargs["timeout"], 5)
        src = (HERE / "remote.py").read_text()
        start = src[src.index('argv[:1] == ["start"]'):src.index('argv[:1] == ["live"]')]
        self.assertNotIn("VIA_TIMEOUT", start)


if __name__ == "__main__":
    unittest.main()
