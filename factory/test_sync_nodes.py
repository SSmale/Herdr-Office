import getpass
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import remote

spec = importlib.util.spec_from_file_location("sync_nodes", Path(__file__).parent / "sync-nodes.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)

HOOKS = '{"hook": "__REPO__/factory/guard.py"}\n'
BUDGET = {"paces": {"manual": {"five_hour_max": 70}}, "week": {"max": 95}, "offline": True,
          "floors": {"alpha": {"pace": "manual", "weight": 2}, "other": {"pace": "off", "weight": 1}}}


class Node:
    """A node that is a folder here: files are really read and written, agents are a list, docker goes to the same folder."""

    def __init__(self, test):
        tmp = tempfile.TemporaryDirectory()
        test.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.local, self.node, bin_ = root / "building", root / "node" / "factory", root / "bin"
        for folder in (self.local / "my", self.local / "examples", self.local / "roles", self.node / "my", bin_):
            folder.mkdir(parents=True)
        for cli in ("hc", "git", "claude"):
            (bin_ / cli).write_text("#!/bin/sh\n")
            (bin_ / cli).chmod(0o755)
        self.env = {**os.environ, "PATH": f"{bin_}{os.pathsep}{os.environ['PATH']}"}
        (self.local / "guard.py").write_text("new guard\n")
        (self.local / "permit.py").write_text("permit\n")
        (self.local / "examples" / "claude-hooks.json").write_text(HOOKS)
        (self.local / "my" / "budget.json").write_text(json.dumps(BUDGET))
        (self.local / "models.json").write_text('{"ba": {"model": "sonnet"}, "manager": {"model": "opus", "effort": "high"}}')
        for name in ("_floor-rules", "_no-push", "_no-merge", "business-analyst", "manager"):
            (self.local / "roles" / f"{name}.md").write_text(f"# {name}\n")
        (self.node / "guard.py").write_text("old guard\n")
        (self.node / "permit.py").write_text("permit\n")
        (self.node / "other.py").write_text("untouched\n")
        self.floor = {"id": "alpha", "machine": "node1", "checkout": str(self.node.parent), "node_agents": True,
                      "roles": ["BA"], "node_user": getpass.getuser()}
        self.agents, self.writes, self.calls, self.hostname = {}, [], [], {"hc": "abc", "docker": "abc"}

    def agent(self, state="idle", model="sonnet"):
        argv = remote.agent_argv(self.floor, "BA", self.local)
        argv = argv[argv.index("sh"):]
        argv[argv.index("--model") + 1] = model
        self.agents["node1/t1"] = {"address": "node1/t1", "name": "alpha-ba", "argv": argv, "status": {"state": state}}

    def here(self, argv):
        done = subprocess.run(argv, capture_output=True, text=True, env=self.env)
        return done.stdout if done.returncode == 0 else None

    def command(self, argv, how):
        if argv == ["hostname"]:
            return self.hostname[how] + "\n"
        if argv[0] == "python3":
            self.writes.append((how, Path(argv[4]).name))
            return self.here([sys.executable, *argv[1:]])
        return self.here(argv)

    def hc(self, argv):
        self.calls.append(argv[0])
        if argv[0] == "exec":
            return self.command(argv[3:], "hc")
        if argv[0] == "ls":
            return json.dumps({"terminals": [{"address": a, "name": t["name"]} for a, t in self.agents.items()]})
        if argv[0] == "get":
            return json.dumps(self.agents[argv[1]])
        if argv[0] == "rm":
            del self.agents[argv[1]]
        if argv[0] == "run":
            self.agents["node1/t2"] = {"address": "node1/t2", "name": "alpha-ba", "argv": argv[argv.index("sh"):], "status": {"state": "idle"}}
        return ""

    def docker(self, argv):
        assert argv[:2] == ["exec", "-w"] and argv[3] == "-u", argv
        self.users = getattr(self, "users", set()) | {argv[4]}
        return self.command(argv[6:], "docker")

    def sync(self, **kw):
        return sync.sync(self.floor, self.hc, self.local, self.docker, **kw)


class SyncNodes(unittest.TestCase):
    def test_copies_what_differs_and_only_that(self):
        n = Node(self)
        lines = n.sync()
        self.assertEqual((n.node / "guard.py").read_text(), "new guard\n")
        self.assertEqual((n.node / "claude-hooks.json").read_text(), HOOKS.replace("__REPO__", str(n.node.parent)))
        self.assertEqual((n.node / "other.py").read_text(), "untouched\n")
        self.assertEqual([name for _, name in n.writes], ["guard.py", "claude-hooks.json", "budget.json"])
        self.assertTrue(any("guard.py" in line for line in lines))
        self.assertEqual(remote.ready(n.floor, n.hc, n.local), "")

    def test_budget_keeps_only_the_floor_and_never_copies_offline(self):
        n = Node(self)
        n.sync()
        theirs = json.loads((n.node / "my" / "budget.json").read_text())
        self.assertEqual(theirs["floors"], {"alpha": {"pace": "manual", "weight": 2}})
        self.assertEqual(theirs["week"], {"max": 95})
        self.assertNotIn("offline", theirs)

    def test_a_pace_change_reaches_the_node_and_its_own_offline_stays(self):
        n = Node(self)
        n.sync()
        mine = json.loads((n.node / "my" / "budget.json").read_text())
        (n.node / "my" / "budget.json").write_text(json.dumps({**mine, "offline": False}))
        changed = {**BUDGET, "floors": {"alpha": {"pace": "fast", "weight": 2}}}
        (n.local / "my" / "budget.json").write_text(json.dumps(changed))
        n.sync()
        theirs = json.loads((n.node / "my" / "budget.json").read_text())
        self.assertEqual((theirs["floors"]["alpha"]["pace"], theirs["offline"]), ("fast", False))

    def test_second_run_changes_nothing(self):
        n = Node(self)
        n.agent(model="haiku")
        n.sync()
        n.writes.clear()
        n.calls.clear()
        self.assertEqual(n.sync(), [])
        self.assertEqual(n.writes, [])
        self.assertFalse({"kill", "rm", "run"} & set(n.calls))

    def test_an_idle_agent_with_other_flags_is_restarted(self):
        n = Node(self)
        n.agent(model="haiku")
        lines = n.sync()
        self.assertEqual(list(n.agents), ["node1/t2"])
        self.assertIn("sonnet", n.agents["node1/t2"]["argv"])
        self.assertTrue(any("restarted alpha-ba" in line for line in lines))

    def test_a_working_agent_is_never_restarted(self):
        n = Node(self)
        n.agent(state="working", model="haiku")
        lines = n.sync()
        self.assertNotIn("kill", n.calls)
        self.assertTrue(any("alpha-ba" in line and "working" in line for line in lines))

    def test_an_idle_agent_with_the_same_flags_is_left(self):
        n = Node(self)
        n.agent()
        n.sync()
        self.assertNotIn("kill", n.calls)

    def test_check_writes_and_restarts_nothing(self):
        n = Node(self)
        n.agent(model="haiku")
        lines = n.sync(check=True)
        self.assertEqual(n.writes, [])
        self.assertNotIn("kill", n.calls)
        self.assertEqual((n.node / "guard.py").read_text(), "old guard\n")
        self.assertTrue(any("guard.py" in line for line in lines))
        self.assertTrue(any("alpha-ba" in line and "--model" in line for line in lines))

    def test_without_a_container_nothing_is_written_as_root(self):
        n = Node(self)
        n.sync()
        self.assertEqual({how for how, _ in n.writes}, {"hc"})

    def test_a_container_is_written_as_root_and_read_through_hc(self):
        n = Node(self)
        n.floor["container"] = "nodes-demo-node1-1"
        n.sync()
        self.assertEqual({how for how, _ in n.writes}, {"docker"})
        self.assertIn("root", n.users)
        self.assertEqual((n.node / "guard.py").read_text(), "new guard\n")

    def test_another_machines_container_is_not_written(self):
        n = Node(self)
        n.floor["container"] = "nodes-demo-node2-1"
        n.hostname["docker"] = "def"
        lines = n.sync()
        self.assertEqual(n.writes, [])
        self.assertTrue(any("is not node1" in line for line in lines))

    def test_a_container_name_that_is_an_option_is_refused(self):
        n = Node(self)
        n.floor["container"] = "--privileged"
        lines = n.sync()
        self.assertEqual(n.writes, [])
        self.assertFalse(hasattr(n, "users"))
        self.assertTrue(lines)

    @unittest.skipIf(os.geteuid() == 0, "root can write any file")
    def test_a_file_it_cannot_write_is_named_and_no_agent_restarts(self):
        n = Node(self)
        n.agent(model="haiku")
        (n.node / "guard.py").chmod(0o444)
        lines = n.sync()
        self.assertEqual((n.node / "guard.py").read_text(), "old guard\n")
        self.assertTrue(any("could not write guard.py" in line for line in lines))
        self.assertTrue(any(line.startswith("if Claude refuses") and "! python3" in line for line in lines))
        self.assertNotIn("kill", n.calls)

    def test_a_link_to_a_folder_is_not_followed(self):
        n = Node(self)
        (n.node / "my").rmdir()
        outside = n.node.parent / "outside"
        outside.mkdir()
        (n.node / "my").symlink_to(outside)
        lines = n.sync()
        self.assertEqual(list(outside.iterdir()), [])
        self.assertTrue(any("could not write my/budget.json" in line for line in lines))

    def test_a_node_that_cannot_be_asked_is_named_and_left(self):
        n = Node(self)
        lines = sync.sync(n.floor, lambda argv: None, n.local, n.docker)
        self.assertEqual(lines, ["alpha: node1 could not be asked: nothing was changed"])

    def test_only_machine_floors_and_no_windows(self):
        self.assertIn("not a machine floor", sync.sync({"id": "a", "path": "/x"}, None)[0])
        self.assertIn("Windows", sync.sync({"id": "a", "machine": "m", "os": "windows"}, None)[0])

    def test_the_timer_takes_only_container_floors(self):
        floors = [{"id": "a", "machine": "m", "node_agents": True, "container": "c"},
                  {"id": "b", "machine": "m", "node_agents": True}, {"id": "c", "path": "/x", "container": "c"},
                  {"id": "d", "machine": "m", "container": "c"}]
        self.assertEqual([f["id"] for f in sync.timed(floors)], ["a"])


if __name__ == "__main__":
    unittest.main()
