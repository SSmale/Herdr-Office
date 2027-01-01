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
import hashlib, os, subprocess, sys
d = os.environ["FAKE"]; a = sys.argv[1:]
if "CLAUDE_CODE_OAUTH_TOKEN" in os.environ: open(d + "/calls.log", "a").write("leak docker " + " ".join(a) + "\n")
node = next((x for x in a if x.startswith("node")), "")
cmd = a[-1] if a and a[-2:-1] == ["-c"] else ""
home = d + "/" + node
if "claude-oauth-token" in cmd:
    open(d + "/calls.log", "a").write("docker " + " ".join(a) + "\n")
    os.makedirs(home, exist_ok=True)
    sys.exit(subprocess.run(["sh", "-c", cmd], env={"PATH": os.environ["PATH"], "HOME": home}).returncode)
if "sha256sum" in cmd:
    paths = [home + "/factory/" + n for n in ("guard.py", "permit.py")]
    print(hashlib.sha256("".join(open(p).read() for p in paths if os.path.exists(p)).encode()).hexdigest()); sys.exit(0)
if "/home/herdr/factory-src" in cmd and "setup.sh" not in cmd:
    for name in ("guard.py", "permit.py"):
        if "cat > " in cmd and name in cmd:
            open(d + "/calls.log", "a").write("copy " + node + " " + name + "\n")
    sys.exit(subprocess.run(["sh", "-c", cmd.replace("/home/herdr/factory-src", home)]).returncode)
open(d + "/calls.log", "a").write("docker " + " ".join(a) + "\n")
if a[:2] == ["volume", "inspect"]: sys.exit(1)
'''
KEYGEN = r'''#!/bin/sh
echo "ssh-keygen $*" >> "$FAKE/calls.log"
while [ $# -gt 0 ]; do [ "$1" = -f ] && f=$2; shift; done
echo private > "$f"; echo "ssh-ed25519 AAAAFAKE herdr-demo" > "$f.pub"
'''
STUB = '#!/bin/sh\necho "{name} $*" >> "$FAKE/calls.log"\n'
PROVISION = r'''#!/bin/sh
echo "provision $NODES" >> "$FAKE/calls.log"
for n in ${NODES:-1 2 3}; do mkdir -p "$FAKE/node$n/factory"; done
mkdir -p "$FAKE/.local/bin"; touch "$FAKE/.local/bin/tea"; chmod 755 "$FAKE/.local/bin/tea"
'''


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
        (t / "scripts" / "floors.sh").write_text(STUB.format(name="floors"))
        (t / "scripts" / "provision-agents.sh").write_text(PROVISION)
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
                    "SETUP_SCRIPTS": str(t / "scripts"), "SETUP_VENDOR": str(t / "vendor"), "SETUP_KEY": str(t / "ssh" / "herdr-demo"), "HOME": str(t), "PYTHONDONTWRITEBYTECODE": "1"}
        self.env.pop("CLAUDE_CODE_OAUTH_TOKEN", None)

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

    def test_a_supplied_token_logs_each_node_in_and_is_never_printed(self):
        token = "fake-" + "oauth-" + "value"
        first = self.run_script(CLAUDE_CODE_OAUTH_TOKEN=token)
        self.assertEqual(first.returncode, 0, first.stderr)
        for node in ("node1", "node2", "node3"):
            f = self.tmp / node / ".claude-oauth-token"
            self.assertEqual(f.read_text(), token)
            self.assertEqual(f.stat().st_mode & 0o777, 0o600)
            self.assertIn(f"{node}: Claude token written", first.stdout)
        self.assertNotIn("Claude login still needed", first.stdout)
        second = self.run_script(CLAUDE_CODE_OAUTH_TOKEN=token)
        for node in ("node1", "node2", "node3"):
            self.assertIn(f"{node}: Claude token already there", second.stdout)
        for text in (first.stdout, first.stderr, second.stdout, second.stderr, "\n".join(self.calls())):
            self.assertNotIn(token, text)

    def test_the_token_never_reaches_demo_sh_or_docker_in_the_environment(self):
        (self.tmp / "scripts" / "floors.sh").write_text('#!/bin/sh\n[ -z "${CLAUDE_CODE_OAUTH_TOKEN+x}" ] || echo "leak floors.sh" >> "$FAKE/calls.log"\n')
        done = self.run_script(CLAUDE_CODE_OAUTH_TOKEN="fake-" + "oauth-" + "value")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([c for c in self.calls() if c.startswith("leak")], [])
        self.assertIn("node1: Claude token written", done.stdout)

    def test_without_a_token_it_names_the_nodes_that_need_login(self):
        self.run_script()
        (self.tmp / "node2" / ".claude-oauth-token").write_text("kept-from-before")
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        for node in ("node1", "node2", "node3"):
            self.assertIn(f"{node}: no Claude token supplied", done.stdout)
        self.assertIn("Claude login still needed (once per node): node1 node3:", done.stdout)
        self.assertEqual((self.tmp / "node2" / ".claude-oauth-token").read_text(), "kept-from-before")

    def test_the_second_run_changes_nothing(self):
        self.run_script()
        before = len(self.calls())
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        again = self.calls()[before:]
        for word in ("ssh-keygen", "hc machine add", "provision", "copy ", "floors.sh docker"):
            self.assertEqual([c for c in again if c.startswith(word)], [], word)

    def node(self, n, name):
        return self.tmp / f"node{n}" / "factory" / name

    def change_guard(self):
        guard = self.tmp / "building" / "factory" / "guard.py"
        guard.write_text(guard.read_text() + "\n# changed\n")

    def test_a_stale_provisioned_node_only_gets_the_guard(self):
        self.run_script()
        state = self.node(1, "state")
        state.mkdir()
        self.change_guard()
        before = len(self.calls())
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        again = self.calls()[before:]
        self.assertEqual([c for c in again if c.startswith("provision")], [])
        self.assertIn("copy node1 guard.py", again)
        self.assertTrue(any("node1" in c and "setup.sh" in c for c in again))
        self.assertIn("# changed", self.node(1, "guard.py").read_text())
        self.assertTrue(state.is_dir())

    def test_only_a_node_without_the_factory_is_provisioned(self):
        self.run_script()
        shutil.rmtree(self.tmp / "node2")
        before = len(self.calls())
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([c for c in self.calls()[before:] if c.startswith("provision")], ["provision 2"])

    @unittest.skipIf(os.geteuid() == 0, "root writes read-only files")
    def test_an_unwritable_guard_is_named_and_setup_goes_on(self):
        self.run_script()
        before = self.node(1, "guard.py").read_text()
        self.node(1, "guard.py").chmod(0o444)
        self.change_guard()
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.node(1, "guard.py").read_text(), before)
        self.assertRegex(done.stderr, r"WARNING: node1: .*guard\.py")
        self.assertNotIn("node1 guard updated", done.stdout)
        self.assertIn("# changed", self.node(2, "guard.py").read_text())
        self.assertIn("gamma: connected", done.stdout)

    def dead_web_page(self):
        """The real floors.sh up, with a curl that never answers."""
        t = self.tmp
        for name in ("floors.sh", "floors-env.sh", "stacks.sh", "stack-up.sh", "demo.sh", "demo-env.sh", "not-floors.sh"):
            shutil.copy(SCRIPT.parent / name, t / "scripts" / name)
        (t / "scripts" / "web-start.sh").write_text("")
        (t / "vendor" / "core").mkdir()
        (t / "vendor" / "core" / "herdr-core").write_text("")
        (t / "vendor" / "core" / "herdr-core").chmod(0o755)
        for name, code in (("curl", 7), ("sleep", 0)):
            (t / "bin" / name).write_text(f"#!/bin/sh\nexit {code}\n")
            (t / "bin" / name).chmod(0o755)

    def test_setting_up_the_floors_waits_for_no_web_page(self):
        self.dead_web_page()
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("WARNING", done.stderr)
        self.assertIn("copy node3 guard.py", self.calls())

    def test_demo_sh_on_its_own_still_fails_on_a_dead_web_page(self):
        self.dead_web_page()
        done = subprocess.run(["sh", str(self.tmp / "scripts" / "demo.sh")], env=self.env, capture_output=True, text=True, timeout=60)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("FAILED", done.stderr)

    def test_a_test_copy_has_its_own_machines_and_leaves_the_others_unread(self):
        done = self.run_script(FLOORS_PROJECT="qa-f")
        self.assertEqual(done.returncode, 0, done.stderr)
        calls = self.calls()
        self.assertEqual([c.split()[c.split().index("--name") + 1] for c in calls if c.startswith("hc machine add")], ["qa-f-node1", "qa-f-node2", "qa-f-node3"])
        floors = json.loads((self.tmp / "building" / "factory" / "my" / "floors.json").read_text())["floors"]
        self.assertEqual([f["machine"] for f in floors], ["qa-f-node1", "qa-f-node2", "qa-f-node3"])
        self.assertEqual([f["container"] for f in floors], ["qa-f-node1-1", "qa-f-node2-1", "qa-f-node3-1"])
        self.assertNotIn("remote state", calls)
        self.assertIn("alpha: connected", done.stdout)

    def test_a_test_copy_refuses_a_building_with_the_real_floors(self):
        self.run_script()
        floors = self.tmp / "building" / "factory" / "my" / "floors.json"
        before, calls = floors.read_text(), len(self.calls())
        done = self.run_script(FLOORS_PROJECT="qa-f")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("SETUP_BUILDING", done.stderr)
        self.assertEqual(floors.read_text(), before)
        self.assertEqual([c for c in self.calls()[calls:] if c.startswith("remote")], [])

    def test_a_test_copy_without_a_building_of_its_own_does_nothing(self):
        scripts = self.tmp / "repo" / "demo" / "nodes-demo" / "scripts"  # a copy: the default building is then inside tmp
        scripts.mkdir(parents=True)
        for name in ("setup-all.sh", "floors-env.sh", "stacks.sh"):
            shutil.copy(SCRIPT.parent / name, scripts / name)
        env = {**self.env, "FLOORS_PROJECT": "qa-f"}
        del env["SETUP_BUILDING"]
        done = subprocess.run(["sh", str(scripts / "setup-all.sh")], env=env, capture_output=True, text=True, timeout=60)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("SETUP_BUILDING", done.stderr)
        self.assertEqual(self.calls(), [])
        self.assertFalse((self.tmp / "ssh" / "herdr-demo").exists())

    def test_the_state_reader_is_given_the_same_hc(self):
        (self.tmp / "building" / "factory" / "remote.py").write_text("import os\nopen(os.environ['FAKE'] + '/calls.log', 'a').write('remote-hc ' + os.environ.get('HC', '') + '\\n')\n")
        self.env.pop("HC")
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual({c for c in self.calls() if c.startswith("remote-hc")}, {"remote-hc hc"})

    def test_remote_py_uses_the_hc_it_is_given(self):
        code = "import remote; print(remote.HC)"
        run = lambda env: subprocess.run(["python3", "-c", code], cwd=ROOT / "factory", env={**self.env, **env}, capture_output=True, text=True).stdout.strip()
        self.assertEqual(run({"HC": "/fake/hc"}), "/fake/hc")
        self.assertEqual(run({"HC": ""}), str(self.tmp / ".local/bin/hc"))

    def test_a_failure_stops_with_one_line_naming_the_step(self):
        done = self.run_script(FAIL_ADD="1")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("failed at step 3 machines", done.stderr)
        self.assertEqual([c for c in self.calls() if c.startswith("provision")], [])


if __name__ == "__main__":
    unittest.main()
