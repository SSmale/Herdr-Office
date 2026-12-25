"""demo/nodes-demo/scripts/setup-all.sh (FA-106) with fake hc, docker, ssh-keygen and the two demo scripts: no Docker needed."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "demo" / "nodes-demo" / "scripts" / "setup-all.sh"

HC = r'''#!/usr/bin/env python3
import json, os, sys
d = os.environ["FAKE"]; a = sys.argv[1:]
open(d + "/calls.log", "a").write("hc " + " ".join(a) + "\n")
f = d + "/machines.json"
m = json.load(open(f)) if os.path.exists(f) else {"machines": []}
if a[:2] == ["machine", "ls"]:
    print(json.dumps(m))
elif a[:2] == ["machine", "add"]:
    if os.environ.get("FAIL_ADD"): sys.exit(1)
    m["machines"].append({"name": a[a.index("--name") + 1], "state": "connected"}); json.dump(m, open(f, "w"))
elif a[:1] == ["ls"]:
    print(json.dumps({"terminals": []}))
'''
DOCKER = r'''#!/usr/bin/env python3
import hashlib, os, sys
d = os.environ["FAKE"]; a = sys.argv[1:]
node = next((x for x in a if x.startswith("node")), "")
cmd = a[-1] if a and a[-2:-1] == ["-c"] else ""
if "sha256sum" in cmd:
    p = d + "/" + node
    g, q = open(p + ".guard.py").read() if os.path.exists(p + ".guard.py") else "", open(p + ".permit.py").read() if os.path.exists(p + ".permit.py") else ""
    print(hashlib.sha256((g + q).encode()).hexdigest()); sys.exit(0)
for name in ("guard.py", "permit.py"):
    if cmd.startswith("cat > ") and cmd.endswith("/" + name):
        open(d + "/" + node + "." + name, "w").write(sys.stdin.read())
        open(d + "/calls.log", "a").write("copy " + node + " " + name + "\n"); sys.exit(0)
open(d + "/calls.log", "a").write("docker " + " ".join(a) + "\n")
'''
KEYGEN = r'''#!/bin/sh
echo "ssh-keygen $*" >> "$FAKE/calls.log"
while [ $# -gt 0 ]; do [ "$1" = -f ] && f=$2; shift; done
echo private > "$f"; echo "ssh-ed25519 AAAAFAKE herdr-demo" > "$f.pub"
'''
STUB = '#!/bin/sh\necho "{name} $*" >> "$FAKE/calls.log"\n'


class SetupAll(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        t = self.tmp
        for name, body in (("hc", HC), ("docker", DOCKER), ("ssh-keygen", KEYGEN)):
            (t / "bin").mkdir(exist_ok=True)
            (t / "bin" / name).write_text(body)
            (t / "bin" / name).chmod(0o755)
        (t / "scripts").mkdir()
        for name in ("demo.sh", "provision-agents.sh"):
            (t / "scripts" / name).write_text(STUB.format(name=name.split(".")[0].split("-")[0]))
        b = t / "building" / "factory"
        (b / "my").mkdir(parents=True)
        for f in ("add_floor.py", "myfolder.py", "guard.py", "permit.py"):
            shutil.copy(ROOT / "factory" / f, b / f)
        (b / "remote.py").write_text("import sys\nopen(__import__('os').environ['FAKE'] + '/calls.log', 'a').write('remote ' + ' '.join(sys.argv[1:]) + '\\n')\n")
        (b / "my" / "budget.json").write_text("{}")
        (t / "vendor").mkdir()
        (t / "vendor" / "tea-linux-amd64").write_text("tea")
        (t / "vendor" / "tea-linux-amd64").chmod(0o755)
        (t / "ssh").mkdir()
        self.env = {**os.environ, "FAKE": str(t), "PATH": f"{t / 'bin'}:{os.environ['PATH']}", "HC": "hc", "SETUP_BUILDING": str(t / "building"),
                    "SETUP_SCRIPTS": str(t / "scripts"), "SETUP_VENDOR": str(t / "vendor"), "SETUP_KEY": str(t / "ssh" / "herdr-demo"), "HOME": str(t)}

    def run_script(self, **extra):
        return subprocess.run(["sh", str(SCRIPT)], env={**self.env, **extra}, capture_output=True, text=True, timeout=60)

    def calls(self):
        p = self.tmp / "calls.log"
        return p.read_text().splitlines() if p.exists() else []

    def test_refuses_a_key_outside_herdr_demo(self):
        done = self.run_script(SETUP_KEY=str(self.tmp / "ssh" / "id_ed25519"))
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("refused", done.stderr)
        self.assertEqual(self.calls(), [])
        self.assertFalse((self.tmp / "ssh" / "id_ed25519").exists())

    def test_first_run_sets_everything_up(self):
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        calls = self.calls()
        self.assertEqual(len([c for c in calls if c.startswith("ssh-keygen")]), 1)
        self.assertEqual(len([c for c in calls if c.startswith("hc machine add")]), 3)
        self.assertEqual(len([c for c in calls if c.startswith("provision")]), 1)
        for node in ("node1", "node2", "node3"):
            self.assertIn(f"copy {node} guard.py", calls)
        floors = json.loads((self.tmp / "building" / "factory" / "my" / "floors.json").read_text())["floors"]
        self.assertEqual([f["id"] for f in floors], ["alpha", "beta", "gamma"])
        self.assertTrue(all("via" not in f for f in floors))
        for floor in ("alpha: connected", "beta: connected", "gamma: connected"):
            self.assertIn(floor, done.stdout)
        self.assertIn("Claude login still needed", done.stdout)

    def test_the_second_run_changes_nothing(self):
        self.run_script()
        before = len(self.calls())
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        again = self.calls()[before:]
        for word in ("ssh-keygen", "hc machine add", "provision", "copy ", "demo.sh docker"):
            self.assertEqual([c for c in again if c.startswith(word)], [], word)

    def test_a_changed_guard_provisions_again(self):
        self.run_script()
        guard = self.tmp / "building" / "factory" / "guard.py"
        guard.write_text(guard.read_text() + "\n# changed\n")
        before = len(self.calls())
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        again = self.calls()[before:]
        self.assertEqual(len([c for c in again if c.startswith("provision")]), 1)
        self.assertIn("copy node1 guard.py", again)
        self.assertIn("# changed", (self.tmp / "node1.guard.py").read_text())

    def test_a_failure_stops_with_one_line_naming_the_step(self):
        done = self.run_script(FAIL_ADD="1")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("failed at step 3 machines", done.stderr)
        self.assertEqual([c for c in self.calls() if c.startswith("provision")], [])


if __name__ == "__main__":
    unittest.main()
