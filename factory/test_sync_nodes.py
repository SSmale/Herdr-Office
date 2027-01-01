import getpass
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import remote

spec = importlib.util.spec_from_file_location("sync_nodes", Path(__file__).parent / "sync-nodes.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)

START = "# the building's start-floor.sh\n"
ARGV = ["sh", "/n/factory/gateway-env.sh", "sh", "/n/factory/gh-env.sh", "alpha", "claude", "--name", "alpha-ba", "--model", "sonnet",
        "--permission-mode", "auto", "--strict-mcp-config", "--disallowedTools", "Read(/n/private/**)", "--append-system-prompt", "role text"]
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
        home = root / "home"
        self.hc_path = home / ".local" / "bin" / "hc"
        self.hc_path.parent.mkdir(parents=True)
        self.hc_path.symlink_to(bin_ / "hc")
        self.env = {**os.environ, "HOME": str(home), "PATH": f"{bin_}{os.pathsep}{os.environ['PATH']}"}
        (self.local / "guard.py").write_text("new guard\n")
        (self.local / "permit.py").write_text("permit\n")
        (self.local / "examples" / "claude-hooks.json").write_text(HOOKS)
        (self.local / "my" / "budget.json").write_text(json.dumps(BUDGET))
        (self.local / "models.json").write_text('{"ba": {"model": "sonnet"}, "manager": {"model": "opus", "effort": "high"}}')
        for name in ("_floor-rules", "_no-push", "_no-merge", "business-analyst", "manager"):
            (self.local / "roles" / f"{name}.md").write_text(f"# {name}\n")
        (self.local / "start-floor.sh").write_text(START)
        (self.node / "guard.py").write_text("old guard\n")
        (self.node / "permit.py").write_text("permit\n")
        (self.node / "other.py").write_text("untouched\n")
        self.floor = {"id": "alpha", "machine": "node1", "checkout": str(self.node.parent), "node_agents": True,
                      "roles": ["BA"], "node_user": getpass.getuser(), "container": "nodes-demo-node1-1"}
        self.ours, self.starts, self.on_get, self.broken_start = list(ARGV), [], None, False
        self.agents, self.writes, self.calls = {}, [], []

    def agent(self, state="idle", argv=None):
        argv = list(argv or ARGV)
        argv[-1] = "another role text"
        self.agents["node1/t1"] = {"address": "node1/t1", "name": "alpha-ba", "argv": argv, "status": {"state": state}}

    def old(self, state="idle"):
        argv = list(ARGV)
        argv[argv.index("sonnet")] = "haiku"
        self.agent(state, argv)

    def here(self, argv):
        done = subprocess.run(argv, capture_output=True, text=True, errors="replace", env=self.env)
        return done.stdout if done.returncode == 0 else None

    def command(self, argv, how):
        if how == "docker" and argv[0] == "cat" and getattr(self, "other_container", False):
            return None
        if argv[:2] == ["sh", "-c"] and argv[2] == START:
            assert argv[3] == f"{self.node}/start-floor.sh" and argv[4] == "alpha", argv
            if argv[5] == "--print":
                return json.dumps(["alpha-ba", self.ours]) + "\n"
            self.starts.append(argv[5])
            if self.broken_start:
                return None
            self.agents["node1/t2"] = {"address": "node1/t2", "name": "alpha-ba", "argv": self.ours, "status": {"state": "idle"}}
            return ""
        if argv[0] == "python3" and argv[3] == sync.WRITE:
            self.writes.append((how, Path(argv[4]).name))
            if Path(argv[4]).name == getattr(self, "breaks", None):
                return None
            return self.here([sys.executable, *argv[1:]])
        if argv[0] == "python3":
            if getattr(self, "breaks", None) == "the rename" and argv[5] == "rename":
                return None
            return self.here([sys.executable, *argv[1:]])
        return self.here(argv)

    def hc(self, argv):
        self.calls.append(argv[0])
        if argv[0] == "exec":
            return self.command(argv[3:], "hc")
        if argv[0] == "ls":
            return json.dumps({"terminals": [{"address": a, "name": t["name"]} for a, t in self.agents.items()]})
        if argv[0] == "get":
            if self.on_get:
                self.on_get(self)
            return json.dumps(self.agents[argv[1]])
        if argv[0] == "rm":
            self.agents.pop(argv[1], None)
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
        self.assertEqual([name for _, name in n.writes], ["budget.json", "floors.json", "start-floor.sh", "guard.py", "claude-hooks.json"])
        self.assertTrue(any("guard.py" in line for line in lines))
        self.assertEqual(remote.ready(n.floor, n.hc, n.local), "")

    def test_budget_keeps_only_the_floor_and_never_copies_offline(self):
        n = Node(self)
        n.sync()
        theirs = json.loads((n.node / "my" / "budget.json").read_text())
        self.assertEqual(theirs["floors"], {"alpha": {"pace": "manual", "weight": 2}})
        self.assertEqual(theirs["week"], {"max": 95})
        self.assertNotIn("offline", theirs)

    def test_no_other_floor_is_named_on_the_node(self):
        n = Node(self)
        (n.local / "my" / "budget.json").write_text(json.dumps(
            {**BUDGET, "backups": ["other", "alpha"], "desks": {"other": 1}, "opus_daily_tokens": 5}))
        n.sync()
        text = (n.node / "my" / "budget.json").read_text()
        self.assertNotIn("other", text)
        theirs = json.loads(text)
        self.assertEqual((theirs["backups"], theirs["opus_daily_tokens"]), (["alpha"], 5))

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
        n.old()
        n.sync()
        n.writes.clear()
        n.calls.clear()
        self.assertEqual(n.sync(), [])
        self.assertEqual(n.writes, [])
        self.assertFalse({"kill", "rm"} & set(n.calls))

    def test_an_idle_agent_with_other_flags_is_restarted_by_start_floor(self):
        n = Node(self)
        n.old()
        lines = n.sync()
        self.assertEqual((list(n.agents), n.starts), (["node1/t2"], ["--only=ba"]))
        self.assertTrue(any("restarted alpha-ba" in line and "--model" in line for line in lines))

    def test_a_newly_granted_tool_restarts(self):
        n = Node(self)
        n.agent()
        n.ours[n.ours.index("--append-system-prompt"):0] = ["--allowedTools", "Bash(gh pr merge:*)"]
        self.assertTrue(any("--allowedTools" in line for line in n.sync()))
        self.assertEqual(n.starts, ["--only=ba"])

    def test_every_grant_counts_not_only_the_last(self):
        grants = ["--allowedTools", "Bash(gh pr merge:*)", "--allowedTools", "Bash(git push --atomic origin:*)"]
        for running, now in ((grants, grants[2:]), (grants[2:], grants)):
            n = Node(self)
            at = ARGV.index("--append-system-prompt")
            n.agent(argv=ARGV[:at] + running + ARGV[at:])
            n.ours = ARGV[:at] + now + ARGV[at:]
            self.assertTrue(any("--allowedTools" in line for line in n.sync()), (running, now))
            self.assertEqual(n.starts, ["--only=ba"])

    def test_a_manager_started_with_a_first_task_does_not_differ_for_it(self):
        for tail in ([], ["--remote-control", "alpha-ba"]):
            n = Node(self)
            n.ours = ARGV + tail
            n.agent(argv=ARGV + tail + ["From this project's tickets pick ONE"])
            self.assertEqual([line for line in n.sync(check=True) if "alpha-ba" in line], [], tail)

    def test_a_kill_that_timed_out_is_still_recovered(self):
        n = Node(self)
        n.old()
        def slow(argv):
            if argv[0] == "kill":
                n.agents.clear()
                return None
            return n.hc(argv)
        self.assertTrue(any("could not stop alpha-ba" in line for line in sync.sync(n.floor, slow, n.local, n.docker)))
        self.assertTrue(any("started alpha-ba" in line for line in n.sync()))
        self.assertEqual(n.starts, ["--only=ba"])

    def test_a_restart_never_weakens(self):
        for drop in (["--disallowedTools", "Read(/n/private/**)"], ["sh", "/n/factory/gh-env.sh", "alpha"], ["--strict-mcp-config"]):
            n = Node(self)
            n.agent()
            i = next(i for i in range(len(ARGV)) if ARGV[i:i + len(drop)] == drop)
            del n.ours[i:i + len(drop)]
            lines = n.sync()
            self.assertNotIn("kill", n.calls, drop)
            self.assertTrue(any("not restarted" in line and "less restricted" in line for line in lines), drop)

    def test_a_working_agent_is_never_restarted(self):
        n = Node(self)
        n.old(state="working")
        lines = n.sync()
        self.assertNotIn("kill", n.calls)
        self.assertTrue(any("alpha-ba" in line and "working" in line for line in lines))

    def test_the_state_is_read_again_just_before_the_kill(self):
        n = Node(self)
        n.old()
        seen = []
        def starts_working(node):
            seen.append(1)
            if len(seen) > 1:
                node.agents["node1/t1"]["status"]["state"] = "working"
        n.on_get = starts_working
        n.sync()
        self.assertNotIn("kill", n.calls)

    def test_a_stop_without_a_start_is_recovered_next_time(self):
        n = Node(self)
        n.old()
        n.broken_start = True
        self.assertTrue(any("could not start alpha-ba" in line for line in n.sync()))
        n.broken_start = False
        self.assertTrue(any("started alpha-ba" in line for line in n.sync()))
        self.assertEqual(list(n.agents), ["node1/t2"])
        self.assertEqual(n.sync(), [])

    def test_a_run_cut_between_kill_and_start_is_recovered(self):
        n = Node(self)
        n.old()
        class Cut(BaseException):
            pass
        def cut(argv):
            if argv[0] == "rm":
                raise Cut()
            return n.hc(argv)
        with self.assertRaises(Cut):
            sync.sync(n.floor, cut, n.local, n.docker)
        n.agents.clear()
        n.sync()
        self.assertEqual(n.starts, ["--only=ba"])

    def test_an_idle_agent_with_the_same_flags_is_left(self):
        n = Node(self)
        n.agent()
        n.sync()
        self.assertNotIn("kill", n.calls)

    def test_check_writes_and_restarts_nothing(self):
        n = Node(self)
        n.old()
        lines = n.sync(check=True)
        self.assertEqual(n.writes, [])
        self.assertNotIn("kill", n.calls)
        self.assertEqual((n.node / "guard.py").read_text(), "old guard\n")
        self.assertTrue(any("guard.py" in line for line in lines))
        self.assertTrue(any("alpha-ba" in line and "--model" in line for line in lines))

    def test_without_a_container_nothing_is_written_or_restarted(self):
        n = Node(self)
        del n.floor["container"]
        n.old()
        lines = n.sync()
        self.assertEqual((n.writes, n.starts), ([], []))
        self.assertNotIn("kill", n.calls)
        self.assertTrue(any("guard.py" in line for line in lines))
        self.assertTrue(any("no container recorded" in line for line in lines))

    def test_a_container_is_written_as_root_and_read_through_hc(self):
        n = Node(self)
        n.sync()
        self.assertEqual({how for how, _ in n.writes}, {"docker"})
        self.assertIn("root", n.users)
        self.assertEqual((n.node / "guard.py").read_text(), "new guard\n")

    def test_a_container_that_does_not_show_the_nonce_is_not_written(self):
        n = Node(self)
        n.other_container = True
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

    def test_bad_utf8_and_deep_json_on_the_node_are_replaced(self):
        n = Node(self)
        (n.node / "guard.py").write_bytes(b"\xff\xfe")
        (n.node / "my" / "budget.json").write_text("[" * 100000 + "]" * 100000)
        n.sync()
        self.assertEqual((n.node / "guard.py").read_text(), "new guard\n")
        self.assertEqual(list(json.loads((n.node / "my" / "budget.json").read_text())["floors"]), ["alpha"])

    def test_one_floor_that_fails_does_not_stop_the_next(self):
        n = Node(self)
        def runner(floor, timeout):
            if floor["id"] == "bad":
                def boom(argv):
                    raise UnicodeDecodeError("utf-8", b"x", 0, 1, "bad")
                return boom
            return lambda argv: None
        got = sync.each([{**n.floor, "id": "bad"}, n.floor], False, runner)
        self.assertTrue(got["bad"][0].startswith("bad: could not be synced"))
        self.assertEqual(got["alpha"], ["alpha: node1 could not be asked: nothing was changed"])

    def test_an_unreachable_node_is_asked_once_with_the_short_timeout(self):
        n = Node(self)
        asked = []
        def runner(floor, timeout):
            return lambda argv: asked.append(timeout)
        sync.each([n.floor], False, runner)
        self.assertEqual(asked, [remote.VIA_TIMEOUT])

    @unittest.skipIf(os.geteuid() == 0, "root can write any file")
    def test_a_file_it_cannot_write_is_named_and_no_agent_restarts(self):
        n = Node(self)
        n.old()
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

    def test_ready_names_a_missing_and_a_stale_file_and_the_sync_repairs_both(self):
        n = Node(self)
        (n.local / "start-floor.sh").write_text(START + 'sh "$factory/gateway-env.sh"\n')
        (n.local / "gateway-env.sh").write_text("gateway\n")
        why = remote.ready(n.floor, n.hc, n.local)
        self.assertRegex(why, r"missing on node1: [^;]*gateway-env\.sh")
        self.assertRegex(why, r"differs from this building's: [^;]*guard\.py")
        self.assertIn("sync-nodes.py alpha", why)
        checked = n.sync(check=True)
        self.assertTrue(any("node1" in line and "gateway-env.sh" in line for line in checked), checked)
        self.assertEqual(n.writes, [])

    def test_a_deleted_file_comes_back(self):
        n = Node(self)
        n.sync()
        (n.node / "guard.py").unlink()
        self.assertIn("missing on node1: guard.py", remote.ready(n.floor, n.hc, n.local))
        self.assertTrue(any("guard.py (was missing)" in line for line in n.sync()))
        self.assertEqual(remote.ready(n.floor, n.hc, n.local), "")

    def test_a_missing_floor_list_is_made_for_that_floor_only_and_grants_nothing(self):
        n = Node(self)
        n.floor.update(merge=True, push=True, gitea=True, gh_token="keychain:x", merge_token="keychain:y", ssh_key="z")
        self.assertIn("my/floors.json", remote.ready(n.floor, n.hc, n.local))
        n.sync()
        made = json.loads((n.node / "my" / "floors.json").read_text())
        self.assertEqual(made, {"floors": [{"id": "alpha", "name": "alpha", "path": str(n.node.parent), "merge": False,
                                            "roles": ["BA"], "gitea": True, "push": "branches"}]})

    def test_a_floor_that_may_not_push_gets_no_push(self):
        n = Node(self)
        n.sync()
        self.assertNotIn("push", json.loads((n.node / "my" / "floors.json").read_text())["floors"][0])

    def test_an_existing_floor_list_is_left_byte_for_byte(self):
        n = Node(self)
        theirs = b'{"floors": [{"id": "alpha", "merge": false}]}   \n'
        (n.node / "my" / "floors.json").write_bytes(theirs)
        n.sync()
        n.sync()
        self.assertEqual((n.node / "my" / "floors.json").read_bytes(), theirs)
        self.assertNotIn("floors.json", [name for _, name in n.writes])

    def test_a_floor_list_made_meanwhile_is_not_replaced(self):
        n = Node(self)
        (n.node / "my" / "floors.json").write_text("theirs")
        self.assertEqual(sync.write(n.floor, n.docker, [("my/floors.json", "ours", "new")]), ([], "my/floors.json"))
        self.assertEqual((n.node / "my" / "floors.json").read_text(), "theirs")
        self.assertEqual(sorted(p.name for p in (n.node / "my").iterdir()), ["floors.json"])

    def test_a_failed_or_unfinished_write_never_leaves_a_guard_that_cannot_import(self):
        for breaks in ("helper.py", "permit.py", "guard.py", "claude-hooks.json", "the rename"):
            n = Node(self)
            (n.local / "guard.py").write_text("import helper\nimport permit\nhelper.new\n")
            (n.local / "helper.py").write_text("new = 1\n")
            (n.node / "guard.py").write_text("import permit\n")
            (n.local / "permit.py").write_text("ok = 2\n")
            (n.node / "permit.py").write_text("ok = 1\n")
            before = {p.relative_to(n.node): p.read_bytes() for p in n.node.rglob("*") if p.is_file()}
            n.breaks = breaks
            lines = n.sync()
            self.assertTrue(any("could not write" in line for line in lines), (breaks, lines))
            self.assertFalse(any("wrote" in line for line in lines), lines)
            self.assertEqual({p.relative_to(n.node): p.read_bytes() for p in n.node.rglob("*") if p.is_file()}, before, breaks)
            n.breaks = None
            n.sync()
            self.assertIsNotNone(n.here([sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {str(n.node)!r}); import guard"]))

    def test_ready_names_a_missing_sshkey_and_chat(self):
        n = Node(self)
        (n.local / "start-floor.sh").write_text(START + 'python3 -I "$factory/sshkey.py"\n')
        (n.local / "sshkey.py").write_text("key\n")
        (n.local / "chat.py").write_text("chat\n")
        (n.local / "remote.py").write_text('argv = f"{base}/chat.py"\n')
        self.assertRegex(remote.ready(n.floor, n.hc, n.local), r"missing on node1: [^;]*chat\.py[^;]*sshkey\.py")

    def test_the_floor_list_keeps_public_and_never_carries_a_key(self):
        n = Node(self)
        n.floor.update(public=True, ssh_key="~/.ssh/k")
        n.sync()
        made = json.loads((n.node / "my" / "floors.json").read_text())["floors"][0]
        self.assertTrue(made["public"])
        self.assertNotIn("ssh_key", made)

    def test_ready_wants_hc_where_start_floor_calls_it_not_only_on_the_path(self):
        n = Node(self)
        n.sync()
        n.hc_path.unlink()
        self.assertIn("~/.local/bin/hc not installed on node1", remote.ready(n.floor, n.hc, n.local))

    def test_the_next_sync_removes_what_a_killed_run_left_staged(self):
        n = Node(self)
        left = [n.node / ".guard.py.0123456789abcdef", n.node / "my" / ".budget.json.fedcba9876543210"]
        keep = [n.node / ".guard.py.swp", n.node / ".mine.0123456789abcdef"]
        for path in left + keep:
            path.write_text("x")
        n.sync()
        self.assertEqual([p.exists() for p in left + keep], [False, False, True, True])


class StartFloor(unittest.TestCase):
    """The real start-floor.sh in a copy of the factory, with a fake hc."""

    def run_it(self, *args, live=()):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        factory, project, home = root / "b" / "factory", root / "project", root / "home"
        shutil.copytree(Path(__file__).parent, factory, ignore=shutil.ignore_patterns("my", "state", "inbox", "mods", "__pycache__"))
        (factory / "my").mkdir()
        (factory / "my" / "floors.json").write_text(json.dumps({"floors": [
            {"id": "alpha", "path": str(project), "local": True, "roles": ["BA", "DEV"]}]}))
        subprocess.run(["git", "init", "-q", "-b", "main", str(project)], check=True)
        subprocess.run(["git", "-C", str(project), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x", "--allow-empty"], check=True)
        (home / ".local" / "bin").mkdir(parents=True)
        log = root / "hc.log"
        hc = home / ".local" / "bin" / "hc"
        hc.write_text(f'#!/bin/sh\n[ "$1" = get ] && exit 1\nprintf "%s\\n" "$1 $4 $5" >> {log}\n')
        hc.chmod(0o755)
        done = subprocess.run(["sh", str(factory / "start-floor.sh"), "alpha", *args], capture_output=True, text=True,
                              env={**os.environ, "HOME": str(home)})
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout, log.read_text() if log.exists() else "", project, factory

    def test_print_names_each_agents_command_and_starts_nothing(self):
        out, ran, project, factory = self.run_it("--print")
        agents = dict(json.loads(line) for line in out.splitlines() if line.startswith("["))
        self.assertEqual(sorted(agents), ["alpha-ba", "alpha-dev", "alpha-manager"])
        self.assertEqual(agents["alpha-dev"][:2], ["sh", f"{factory}/gateway-env.sh"])
        self.assertIn("--disallowedTools", agents["alpha-manager"])
        self.assertEqual(ran, "")
        self.assertFalse((project / ".claude").exists())
        self.assertFalse((factory / "state" / "alpha").exists())

    def test_only_starts_that_one_agent_and_no_timer(self):
        _, ran, project, _ = self.run_it("--only=dev")
        self.assertEqual(ran.split("\n")[:-1], ["run --name alpha-dev"])
        self.assertTrue((project / ".claude" / "worktrees" / "factory-dev").is_dir())


if __name__ == "__main__":
    unittest.main()
