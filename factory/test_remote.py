import hashlib
import json
import tempfile
import unittest

import nodever
from pathlib import Path

import nodefiles
import remote

LISTING = {"machines": [{"name": "node1", "state": "connected"}], "terminals": [
    {"address": "node1/t1", "name": "alpha-manager", "agent": "claude-code", "state": "live", "cwd": "/w/alpha"},
    {"address": "node1/t2", "name": "alpha-dev", "agent": "dummy-agent", "state": "live", "cwd": "/w/alpha"},
    {"address": "node1/t3", "name": "other-x", "agent": "zsh", "state": "live", "cwd": "/w/other"},
    {"address": "t9", "name": "notes-dev", "agent": "claude-code", "state": "live", "cwd": "/here"}]}


class Remote(unittest.TestCase):
    def test_discover_groups_a_machines_terminals_by_floor_prefix(self):
        found = remote.discover(LISTING, "node1", known=["notes"])
        self.assertEqual(found, {"alpha": ["alpha-manager", "alpha-dev"], "other": ["other-x"]})

    def test_discover_leaves_out_known_floors_and_other_machines(self):
        found = remote.discover(LISTING, "node1", known=["alpha"])
        self.assertEqual(list(found), ["other"])

    def test_discover_reads_windows_style_listing(self):
        win = {"terminals": [
            {"address": "winbox/t1", "name": "alpha-manager\r", "agent": "claude-code", "state": "live", "cwd": "C:\\work\\alpha"},
            {"address": "winbox/t2", "name": "alpha-dev\r\n", "agent": "claude-code", "state": "live", "cwd": "C:\\work\\alpha"}]}
        self.assertEqual(remote.discover(win, "winbox"), {"alpha": ["alpha-manager", "alpha-dev"]})

    def test_add_keeps_a_windows_checkout_path_whole(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "my").mkdir()
            (root / "my" / "floors.json").write_text(json.dumps({"floors": []}))
            remote.add(root, "winbox", "alpha", cwd="C:\\work\\alpha")
            floors = json.loads((root / "my" / "floors.json").read_text())["floors"]
            self.assertEqual(floors[0]["checkout"], "C:\\work\\alpha")

    WIN = {"id": "alpha", "machine": "winbox", "checkout": "C:\\work\\alpha", "node_agents": True}

    def test_windows_floor_is_found_by_drive_path_or_os(self):
        self.assertTrue(remote.is_windows(self.WIN))
        self.assertTrue(remote.is_windows({"id": "a", "machine": "m", "os": "windows"}))
        self.assertFalse(remote.is_windows({"id": "a", "machine": "m", "checkout": "/w/a"}))

    def test_windows_state_runs_git_without_sh(self):
        calls = []

        def run(argv):
            calls.append(argv)
            return "abc1234 fix: x\r\n" if "log" in argv else "main\r\n"
        out = remote.state(self.WIN, {"terminals": []}, run)
        self.assertEqual((out["commit"], out["branch"]), ("abc1234 fix: x", "main"))
        self.assertTrue(all("sh" not in c for c in calls))

    def test_windows_pull_reads_files_without_sh_and_strips_line_endings(self):
        calls = []

        def run(argv):
            calls.append(argv)
            if argv[-1].startswith('if exist') and "type" in argv[-1]:
                return "- [ ] ask\r\n" if "questions.md" in argv[-1] else ""
            if argv[3:5] == ["cmd", "/c"] and " dir " in argv[-1]:
                return "2026-12-24.md\r\n" if "history" in argv[-1] else ""
            if "git" in argv:
                return {"rev-parse": "abc1234\r\n"}.get(argv[argv.index("git") + 1], "")
            return ""
        with tempfile.TemporaryDirectory() as d:
            remote.pull(self.WIN, run, d)
            self.assertEqual((Path(d) / "state" / "alpha" / "questions.md").read_text(), "- [ ] ask\n")
            self.assertTrue((Path(d) / "state" / "alpha" / "history" / "2026-12-24.md").exists())
        self.assertTrue(all("sh" not in c[:5] for c in calls))
        self.assertTrue(any("tea" not in c and "git" in c for c in calls))

    def test_windows_floor_main_is_read_with_git_directly(self):
        calls = []

        def run(argv):
            calls.append(argv)
            sub = argv[argv.index("git") + 1]
            if sub == "rev-parse":
                return "abc1234\r\n"
            if sub == "ls-tree":
                return "docs/tickets/A-1.md\r\nREADME.txt\r\n"
            return "title: x\r\nbody\r\n"
        sha, found = remote.fetch_main(self.WIN, run, "C:\\work\\alpha", ["docs/tickets/"], r"[\w./-]+\.md")
        self.assertEqual((sha, found), ("abc1234", [("docs/tickets/A-1.md", "title: x\nbody\n")]))
        self.assertTrue(all(c[3] == "--cwd" for c in calls))

    def test_windows_ci_and_gitea_use_tea_directly(self):
        calls = []

        def run(argv):
            calls.append(argv)
            return "[]\r\n"
        floor = {**self.WIN, "gitea": True, "repo": "o/r"}
        self.assertFalse(remote.ci(floor, run)["red"])
        self.assertEqual(remote.gitea_issues(floor, run, "docs/tickets"), [])
        self.assertTrue(calls and all("sh" not in c for c in calls))

    def test_windows_token_count_is_unknown_not_a_shell_call(self):
        out = remote.count_logs(self.WIN, lambda a: self.fail("no call"))
        self.assertIn("unknown", out)

    def test_windows_ready_names_missing_tools_and_the_store_stub(self):
        have = {"hc", "git", "python"}

        def run(argv):
            if argv[-3:] == ["cmd", "/c", "echo"] or argv[-1] == "ok":
                return "ok\r\n"
            cli = argv[-1]
            return "C:\\Users\\x\\AppData\\Local\\Microsoft\\WindowsApps\\python.exe\r\n" if cli == "python" else (f"C:\\bin\\{cli}.exe\r\n" if cli in have else None)
        why = remote.ready(self.WIN, run)
        self.assertIn("python, claude not installed", why)

    def test_windows_ready_is_never_ready_and_says_why(self):
        run = lambda argv: "C:\\bin\\x.exe\r\n"
        why = remote.ready(self.WIN, run)
        self.assertIn("agents cannot start", why)
        self.assertIn("windows-node.md", why)

    def test_windows_ready_unreachable(self):
        self.assertIn("unreachable", remote.ready(self.WIN, lambda argv: None))

    def test_add_writes_a_machine_floor_without_a_path_and_no_agents(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "my").mkdir()
            (root / "my" / "floors.json").write_text(json.dumps({"floors": [{"id": "notes", "path": "/x"}]}))
            remote.add(root, "node1", "alpha", cwd="/w/alpha")
            floors = json.loads((root / "my" / "floors.json").read_text())["floors"]
            self.assertEqual(floors[1]["machine"], "node1")
            self.assertEqual(floors[1]["checkout"], "/w/alpha")
            self.assertNotIn("path", floors[1])
            with self.assertRaises(ValueError):
                remote.add(root, "node1", "alpha", cwd="/w/alpha")

    def test_state_has_terminals_and_git_of_the_floor_only(self):
        def run(argv):
            self.assertIn("--on", argv)
            return "abc123 add hello\nmain" 
        got = remote.state({"id": "alpha", "machine": "node1", "checkout": "/w/alpha"}, LISTING, run)
        self.assertEqual([t["name"] for t in got["terminals"]], ["alpha-manager", "alpha-dev"])
        self.assertEqual(got["commit"], "abc123 add hello")
        self.assertEqual(got["branch"], "main")

    def test_state_without_git_still_lists_terminals(self):
        got = remote.state({"id": "alpha", "machine": "node1", "checkout": "/w/alpha"}, LISTING, lambda argv: None)
        self.assertEqual(len(got["terminals"]), 2)
        self.assertEqual(got["commit"], "")

    def _node(self, flag=True, guard=None, permit=None, hooks=1):
        floor = {"id": "alpha", "machine": "node1", "checkout": "/w/alpha"}
        if flag:
            floor["node_agents"] = True
        sums = {name: hashlib.sha256(nodefiles.text_for(remote.FACTORY, name, "/w/alpha/factory").encode()).hexdigest()
                for name in nodefiles.code(remote.FACTORY)}
        sums.update({name: value for name, value in (("guard.py", guard), ("permit.py", permit)) if value})
        if not hooks:
            sums["claude-hooks.json"] = "0" * 64
        mine = nodefiles.parsed(nodefiles.read(remote.FACTORY / "my" / "budget.json"))
        out = "".join(f"{value}  {name}\n" for name, value in sums.items()) + "have:floors\nhave:budget\n"
        if "alpha" in mine.get("floors", {}):
            out += "budget:" + json.dumps(nodefiles.budget_for("alpha", mine, {})) + "\n"
        return floor, (lambda argv: out)

    def test_flag_off_keeps_the_floor_read_only(self):
        floor, run = self._node(flag=False)
        self.assertIn("read-only", remote.ready(floor, run))

    def test_ready_only_with_the_same_guard_on_the_node(self):
        floor, run = self._node()
        self.assertEqual(remote.ready(floor, run), "")

    def test_a_different_or_missing_guard_refuses(self):
        floor, run = self._node(guard="0" * 64)
        self.assertIn("guard.py", remote.ready(floor, run))
        floor, _ = self._node()
        self.assertIn("guard.py", remote.ready(floor, lambda argv: ""))

    def test_prompt_follows_what_the_floor_may_do(self):
        self.assertEqual(remote.prompt_files({"push": "branches", "merge": True}, "dev"), ["_floor-rules.md", "dev.md", "_push-branches.md"])
        self.assertEqual(remote.prompt_files({}, "dev"), ["_floor-rules.md", "dev.md", "_no-push.md", "_no-merge.md"])

    def test_gitea_floor_gets_the_gitea_rules_not_branches_only(self):
        files = remote.prompt_files({"push": "branches", "merge": True, "gitea": True}, "mgr")
        self.assertIn("_gitea.md", files)
        self.assertNotIn("_push-branches.md", files)

    def test_gitlab_floor_gets_the_gitlab_rules(self):
        files = remote.prompt_files({"push": "branches", "gitlab": True}, "mgr")
        self.assertIn("_gitlab.md", files)
        self.assertNotIn("_push-branches.md", files)

    def test_role_files_exist(self):
        roles = Path(remote.__file__).resolve().parent / "roles"
        for f in ("_gitea.md", "_gitlab.md", "_local-merge.md"):
            self.assertTrue((roles / f).is_file(), f)

    def test_missing_cli_refuses(self):
        floor, run = self._node()
        floor["push"] = "branches"  # a GitHub floor: gh is one it needs
        self.assertIn("gh", remote.ready(floor, lambda argv: run(argv) + "missing:gh\n"))

    def test_each_forge_asks_only_for_its_own_cli(self):
        base = ["hc", "git", "python3", "claude"]
        self.assertEqual(remote.needed_clis({"gitea": True}), base)
        self.assertEqual(remote.needed_clis({}), base)
        self.assertEqual(remote.needed_clis({"gitlab": True}), base + ["glab"])
        self.assertEqual(remote.needed_clis({"push": "branches"}), base + ["gh"])
        self.assertEqual(remote.needed_clis({"push": True, "local": True}), base)
        self.assertEqual(remote.needed_clis({"gitea": True, "agent": "codex"}), ["hc", "git", "python3", "codex"])

    def test_a_gitea_node_ready_without_gh_or_glab_but_a_gitlab_one_is_not_without_glab(self):
        floor, run = self._node()
        floor["gitea"] = True
        asked = []
        def fake(argv):
            asked.append(argv[-1])
            return run(argv)
        self.assertEqual(remote.ready(floor, fake), "")
        checked = asked[0].split("for c in ")[1].split(";")[0].split()
        self.assertNotIn("gh", checked)
        self.assertNotIn("glab", checked)
        floor.pop("gitea")
        floor["gitlab"] = True
        why = remote.ready(floor, lambda argv: run(argv) + "missing:glab\n")
        self.assertIn("glab", why)

    def test_unreachable_node_says_so(self):
        floor, _ = self._node()
        self.assertIn("unreachable", remote.ready(floor, lambda argv: None))

    def test_reason_for_the_card(self):
        floor, run = self._node()
        floor["gitlab"] = True
        self.assertIn("glab", remote.card_reason(floor, lambda argv: run(argv) + "missing:glab\n", LISTING))
        self.assertIn("unreachable", remote.card_reason(floor, lambda argv: None, LISTING))
        self.assertIn("no agents", remote.card_reason(floor, run, {"terminals": []}))
        self.assertEqual(remote.card_reason(floor.copy(), run, LISTING), "")  # ready and staffed: nothing to say

    def test_machine_not_added_or_not_connected_says_the_fix(self):
        floor, run = self._node()
        up = [{"name": "node1", "state": "connected"}]
        down = [{"name": "node1", "state": "disconnected"}]
        self.assertEqual(remote.card_reason(floor, run, LISTING, []), "machine node1 is not added: run hc machine add node1 <ssh-target>")
        self.assertEqual(remote.card_reason(floor, run, LISTING, down), "machine node1 is not connected: run hc machine login node1")
        self.assertEqual(remote.card_reason(floor, run, LISTING, up), "")  # up: no reason
        self.assertEqual(remote.machine_reason(floor, None), "")  # list unreadable: no guess
        self.assertEqual(remote.machine_reason({**floor, "via": ["docker", "exec", "x"]}, []), "")  # its machine is another hc's
        self.assertEqual(remote.machine_reason({"id": "local"}, []), "")  # a local floor

    def test_each_broken_machine_names_its_cause(self):
        floor, _ = self._node()
        def why(state, text=""):
            return remote.machine_reason(floor, [{"name": "node1", "state": state, "why": text}])
        self.assertEqual(why("needs_login"), "machine node1 needs_login: run hc machine login node1")
        self.assertTrue(why("unreachable", "Connection timed out").startswith("machine node1 unreachable"))
        self.assertTrue(why("unreachable", "node1 is unreachable: a different core answers there").startswith("machine node1 stale core id"))

    def test_the_machines_come_from_hc_machine_ls_in_its_real_shape(self):
        asked = []
        def run(argv):
            asked.append(argv)
            return '{"machines":[]}'
        self.assertEqual(remote.machines_of(run), [])
        self.assertEqual(asked, [["machine", "ls", "--json"]])
        self.assertEqual(remote.machines_of(lambda argv: '{"machines":[{"name":"node1","state":"connected"}]}')[0]["name"], "node1")
        self.assertIsNone(remote.machines_of(lambda argv: None))
        self.assertIsNone(remote.machines_of(lambda argv: '{"terminals":[]}'))  # not the shape of `hc ls --json`

    def test_state_pass_writes_and_clears_the_reason_file(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            remote.write_reason(root, "alpha", "alpha: glab not installed")
            self.assertEqual((root / "state" / "alpha" / "not-ready.txt").read_text().strip(), "alpha: glab not installed")
            remote.write_reason(root, "alpha", "")
            self.assertFalse((root / "state" / "alpha" / "not-ready.txt").exists())

    def test_noticing_a_floor_gives_it_what_a_local_floor_gets(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "my").mkdir()
            (root / "my" / "budget.json").write_text(json.dumps({"floors": {}}))
            floor = {"id": "alpha", "machine": "node1"}
            self.assertTrue(remote.init_floor(root, floor))
            self.assertTrue((root / "inbox" / "alpha").is_dir())
            self.assertTrue((root / "state" / "alpha").is_dir())
            self.assertEqual(json.loads((root / "my" / "budget.json").read_text())["floors"]["alpha"], {"pace": "manual", "weight": 1})
            self.assertFalse(remote.init_floor(root, floor))  # second time: nothing new

    def test_hooks_file_must_call_the_guard(self):
        floor, run = self._node(hooks=0)
        self.assertIn("claude-hooks.json", remote.ready(floor, run))

    def test_start_uses_the_nodes_guard_settings_and_auto_mode(self):
        floor, _ = self._node()
        argv = remote.start_argv(floor, "DEV", "sonnet", "medium", "p")
        self.assertEqual(argv[:4], ["run", "--bg", "--on", "node1"])
        self.assertIn("/w/alpha/factory/claude-hooks.json", argv)
        self.assertNotIn("bypassPermissions", argv)

    def test_the_manager_is_named_manager_so_the_guard_knows_it(self):
        floor, _ = self._node()
        argv = remote.start_argv(floor, "MGR", "sonnet", "medium", "p")
        self.assertEqual(argv[argv.index("--name") + 1], "alpha-manager")

    def test_a_gitea_manager_with_merge_on_may_run_tea_pulls_merge(self):
        floor, _ = self._node()
        floor = {**floor, "gitea": True, "merge": True}
        mgr = remote.start_argv(floor, "MGR", "sonnet", "medium", "p")
        self.assertIn("Bash(*tea pulls merge*)", mgr)
        for allowed in ("Bash(*gt pulls merge*)", "Bash(*gt pr merge*)"):
            self.assertIn(allowed, mgr)
        self.assertNotIn("Bash(*tea pulls merge*)", remote.start_argv(floor, "DEV", "sonnet", "medium", "p"))
        self.assertNotIn("Bash(*tea pulls merge*)", remote.start_argv({**floor, "merge": False}, "MGR", "sonnet", "medium", "p"))

    def test_any_number_of_devs_each_its_own_name_and_the_dev_role(self):
        floor, _ = self._node()
        names = set()
        for role in ("DEV", "DEV2", "DEV3"):
            argv = remote.start_argv(floor, role, "sonnet", "medium", "p")
            names.add(argv[argv.index("--name") + 1])
            self.assertIn("role=DEV", argv)
        self.assertEqual(names, {"alpha-dev", "alpha-dev2", "alpha-dev3"})

    def test_start_floor_treats_any_dev_number_as_a_dev(self):
        text = (Path(__file__).resolve().parent / "start-floor.sh").read_text()
        self.assertIn("DEV[0-9]*", text)
        self.assertNotIn("has DEV2", text)

    def test_panel_draws_a_desk_per_dev_with_the_dev_sprite(self):
        js = (Path(__file__).resolve().parent / "mods" / "factory" / "main.js").read_text()
        self.assertIn('listed.replace(/\\d+$/, "")', js)  # DEV3 is the DEV role, so the DEV sprite
        self.assertIn("`${floor.id}-${listed.toLowerCase()}`", js)  # and each desk finds its own agent


class Quoting(unittest.TestCase):
    def test_a_quote_in_a_value_stays_inside_the_node_command(self):
        import shlex
        floor = {"id": "al'pha", "machine": "node1", "checkout": "/w/it's", "node_agents": True}
        seen = []
        remote.pull(floor, lambda argv: seen.append(argv[-1]) or "")
        self.assertTrue(seen)
        for cmd in seen:
            self.assertEqual(shlex.split(cmd)[0] if cmd.startswith("cat ") else "cat", "cat")  # parses as one word per path
            self.assertNotIn("'/w/it's", cmd)
        self.assertIn(shlex.quote("/w/it's/factory/state/al'pha/questions.md"), "".join(seen))
        self.assertIn(shlex.quote(remote.mailbox_path(floor)), " ".join(remote.mailbox_argv(floor)))


class ThreeDevs(unittest.TestCase):
    def test_start_floor_starts_one_agent_per_dev_number(self):
        import subprocess
        text = (Path(__file__).resolve().parent / "start-floor.sh").read_text()
        loop = text[text.index("for r in $roles; do # more devs"):]
        loop = loop[:loop.index("\ndone") + 5]
        for roles, want in (("DEV DEV2 DEV3 BA", "dev2 dev3"), ("DEV BA", ""), ("DEV2", "dev2")):
            out = subprocess.run(["sh", "-c", f'start() {{ echo "$1"; }}; roles="{roles}"; {loop}'], capture_output=True, text=True).stdout.split()
            self.assertEqual(out, want.split())

    def test_models_json_lookup_falls_back_for_numbered_devs(self):
        text = (Path(__file__).resolve().parent / "start-floor.sh").read_text()
        self.assertNotIn("json.load(open(sys.argv[1]))[sys.argv[2]]", text)

    def test_panel_gives_each_dev_its_own_desk(self):
        import shutil
        import subprocess
        if not nodever.usable():
            self.skipTest("no node")
        js = (Path(__file__).resolve().parent / "mods" / "factory" / "main.js").read_text()
        body = js[js.index("  seats(floor) {"):js.index("  // Everything on a floor waiting")]
        text = (Path(__file__).resolve().parent / "mods" / "factory" / "text.js").read_text()
        seat_roles = text[text.index("export function seatRoles"):text.index("// How to show a terminal")].replace("export ", "")
        script = ("const ROLES=[], BUILDING={id:'building'};\n" + seat_roles + "\nconst o = {" + body.replace("??", "||").replace("?.[", "[").replace("?.", ".") +
                  "};\nconst run = (roles, live) => o.seats.call({demo:false, live:{alpha:live}, state:{alpha:{}}}, {id:'alpha', roles}).map((s) => s.role + ':' + (s.name||''));\n"
                  "console.log(JSON.stringify([run(['DEV','DEV2','DEV3'],[{name:'alpha-dev2',role:'DEV'},{name:'alpha-dev3',role:'DEV'},{name:'alpha-dev',role:'DEV'}]),"
                  "run(['DEV'],[{name:'alpha-dev2',role:'DEV'}]), run(['DEV'],[{name:'alpha-dev',role:'DEV'}])]));")
        out = subprocess.run(["node", "-e", script], capture_output=True, text=True)
        got = json.loads(out.stdout)
        self.assertEqual(got[0], ["MGR:", "DEV:alpha-dev", "DEV:alpha-dev2", "DEV:alpha-dev3"])
        self.assertEqual(got[1], ["MGR:", "DEV:", "DEV:alpha-dev2"])  # a lone DEV desk does not take dev2, which gets a desk of its own
        self.assertEqual(got[2], ["MGR:", "DEV:alpha-dev"])


class Every(unittest.TestCase):
    def test_remote_every_reads_the_setting_and_defaults_to_five(self):
        import tempfile
        import timer
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "timer.json"
            self.assertEqual(timer.remote_every(f), 5)
            f.write_text('{"remote_every": 1}')
            self.assertEqual(timer.remote_every(f), 1)
            f.write_text('{"remote_every": 0}')
            self.assertEqual(timer.remote_every(f), 5)


class Relay(unittest.TestCase):
    def test_sends_only_new_lines_and_remembers(self):
        import tempfile
        floor = {"id": "alpha", "machine": "node1", "node_factory": "/f/factory"}
        box = ["STUCK a\n"]
        sent = []
        with tempfile.TemporaryDirectory() as d:
            remote.relay(floor, lambda a: box[0], sent.append, d)
            box[0] += "STAFF qa\n"
            remote.relay(floor, lambda a: box[0], sent.append, d)
            remote.relay(floor, lambda a: box[0], sent.append, d)
        self.assertEqual(sent, ["[from alpha-manager on node1] STUCK a", "[from alpha-manager on node1] STAFF qa"])

    def test_the_mailbox_is_named_building_manager(self):
        floor = {"id": "alpha", "machine": "node1", "node_factory": "/f/factory"}
        argv = remote.mailbox_argv(floor)
        self.assertEqual(argv[argv.index("--name") + 1], "building-manager")
        self.assertIn("/f/factory/state/alpha/to-building.txt", argv[-1])


class Pull(unittest.TestCase):
    def test_copies_the_nodes_questions_into_local_state(self):
        import tempfile
        floor = {"id": "alpha", "machine": "node1", "checkout": "/w/alpha", "node_factory": "/f/factory"}
        asked = []

        def run(argv):
            asked.append(argv)
            return "- [ ] manager: May I? | why: x | Yes: y | No: z\n" if "questions.md" in argv[-1] else ""
        with tempfile.TemporaryDirectory() as d:
            remote.pull(floor, run, d)
            self.assertIn("May I?", (Path(d) / "state" / "alpha" / "questions.md").read_text())
            self.assertEqual((Path(d) / "state" / "alpha" / "notes.md").read_text(), "")
        self.assertIn("/f/factory/state/alpha/questions.md", asked[0][-1])

    def test_copies_the_nodes_history_days_into_local_history(self):
        import tempfile
        floor = {"id": "alpha", "machine": "node1", "node_factory": "/f/factory"}

        def run(argv):
            if "history" in argv[-1]:
                return "=====FILE history/2026-12-23.md\n## 09:13 manager done\nbrief\n\n=====FILE history/2026-12-24.md\n## 08:00 manager done\nnext\n\n"
            return ""
        with tempfile.TemporaryDirectory() as d:
            remote.pull(floor, run, d)
            h = Path(d) / "state" / "alpha" / "history"
            self.assertIn("brief", (h / "2026-12-23.md").read_text())
            self.assertIn("next", (h / "2026-12-24.md").read_text())

    def test_a_node_managers_report_reaches_the_history_list(self):
        """FA-122: report on the node -> History list here, through the real shell commands, read when History opens."""
        import datetime, json, subprocess, tempfile
        import history
        with tempfile.TemporaryDirectory() as node, tempfile.TemporaryDirectory() as here:
            history.add("alpha", "manager", "done", "shipped FA-9", now=datetime.datetime(2026, 12, 24, 9, 5), state=Path(node) / "factory" / "state")
            (Path(here) / "my").mkdir()
            (Path(here) / "my" / "floors.json").write_text(json.dumps({"floors": [{"id": "alpha", "machine": "node1", "checkout": node}]}))

            def run(argv):  # a node: run the sh -c script on this machine
                i = argv.index("sh")
                return subprocess.run(argv[i:], capture_output=True, text=True).stdout
            history.refresh_remote("alpha", Path(here), run)
            days = history.days("alpha", state=Path(here) / "state")
            self.assertEqual(days[0]["entries"][0]["time"], "09:05")
            self.assertIn("shipped FA-9", days[0]["entries"][0]["text"])
            self.assertEqual(history.days("beta", state=Path(here) / "state"), [])
            history.refresh_remote("beta", Path(here), run)  # a floor that is not on a machine is left alone

    def test_copies_the_nodes_tickets_roadmap_and_meetings(self):
        floor = {"id": "alpha", "machine": "node1", "checkout": "/w/alpha", "node_factory": "/f/factory"}

        def run(argv):
            script = argv[-1]
            if "docs/tickets" in script:
                return ("=====FILE docs/roadmap.md\n# Roadmap\n## Now: x\n- [A-1](tickets/A-1.md)\n"
                        "=====FILE docs/tickets/A-1.md\n---\nid: A-1\ntitle: First\nstatus: doing\n---\nWhy\n"
                        "=====FILE ../../etc/passwd.md\nnope\n=====FILE docs/x.txt\nnope\n")
            if "meetings" in script:
                return "=====FILE meetings/2026-12-23-topic.md\n# Topic\nDecision: yes\n"
            return ""
        with tempfile.TemporaryDirectory() as d:
            remote.pull(floor, run, d)
            base = Path(d) / "state" / "alpha"
            self.assertIn("First", (base / "mirror" / "docs" / "tickets" / "A-1.md").read_text())
            self.assertTrue((base / "mirror" / "docs" / "roadmap.md").exists())
            self.assertFalse((base / "mirror" / "docs" / "x.txt").exists())
            self.assertFalse((Path(d) / "etc").exists())
            self.assertIn("Decision", (base / "meetings" / "2026-12-23-topic.md").read_text())

    def test_a_dirty_node_checkout_shows_mains_version_and_its_sha(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            node = Path(d) / "node"
            (node / "docs" / "tickets").mkdir(parents=True)
            git = lambda *a: subprocess.run(["git", "-C", str(node), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True, text=True).stdout.strip()
            git("init", "-q", "-b", "main")
            (node / "docs" / "tickets" / "A-1.md").write_text("---\nid: A-1\nstatus: ready\n---\nmain version\n")
            git("add", "."); git("commit", "-qm", "x")
            sha = git("rev-parse", "--short", "HEAD")
            git("checkout", "-q", "-b", "work")
            (node / "docs" / "tickets" / "A-1.md").write_text("half edited")  # dirty, on a work branch
            (node / "docs" / "tickets" / "A-2.md").write_text("untracked")
            floor = {"id": "alpha", "machine": "node1", "checkout": str(node), "node_factory": "/f/factory"}

            def run(argv):
                if argv[:3] == ["exec", "--on", "node1"] and "git" in argv[-1]:
                    return subprocess.run(["sh", "-c", argv[-1]], capture_output=True, text=True).stdout
                return ""
            remote.pull(floor, run, d)
            mirror = Path(d) / "state" / "alpha" / "mirror" / "docs" / "tickets"
            self.assertIn("main version", (mirror / "A-1.md").read_text())
            self.assertFalse((mirror / "A-2.md").exists())
            self.assertEqual((Path(d) / "state" / "alpha" / "mirror-from.txt").read_text().strip(), f"main at {sha}")

    def test_the_card_line_says_which_commit_the_tickets_are_from(self):
        self.assertEqual(remote.from_line("abc1234"), "from main at abc1234")
        self.assertEqual(remote.from_line(""), "")

    def test_a_gitea_floor_reads_issues_from_the_rest_api(self):
        floor = {"id": "beta", "machine": "node2", "checkout": "/w/beta", "gitea": True}
        issues = json.dumps([{"number": 2, "title": "R1: panel", "body": "", "labels": [{"name": "status/todo"}], "state": "open"}])
        calls = []

        def run(argv):
            calls.append(argv)
            return issues if "sh" in argv else ""
        got = remote.gitea_issues(floor, run, "docs/tickets")
        self.assertEqual([n for n, _ in got], ["I-2.md"])
        self.assertTrue(any("repos/{repo}/issues" in " ".join(a) for a in calls))
        self.assertFalse(any("tea" in a for a in calls))

    def test_a_gitea_floor_copies_its_issues_as_tickets(self):
        floor = {"id": "alpha", "machine": "node1", "checkout": "/w/alpha", "node_factory": "/f/factory", "gitea": True}
        issues = json.dumps([{"index": 7, "title": "T-1: Login", "body": "---\nid: T-1\ntitle: Login\nstatus: todo\n---\nWhy\n",
                              "labels": ["status/doing", "priority/2"], "assignees": ["dev"], "state": "open"}])
        calls = []

        def run(argv):
            calls.append(argv)
            return issues if "tea" in argv else ""
        with tempfile.TemporaryDirectory() as d:
            remote.pull(floor, run, d)
            got = (Path(d) / "state" / "alpha" / "mirror" / "docs" / "tickets" / "T-1.md").read_text()
            self.assertIn("status: doing", got)
        self.assertTrue(any("tea" in c for c in calls))

    def test_a_floor_without_gitea_never_calls_tea(self):
        floor = {"id": "alpha", "machine": "node1", "checkout": "/w/alpha", "node_factory": "/f/factory"}
        calls = []
        with tempfile.TemporaryDirectory() as d:
            remote.pull(floor, lambda a: calls.append(a) or "", d)
        self.assertFalse(any("tea" in c for c in calls))

    def test_a_ticket_the_node_deleted_leaves_the_copy(self):
        floor = {"id": "alpha", "machine": "node1", "checkout": "/w/alpha", "node_factory": "/f/factory"}
        with tempfile.TemporaryDirectory() as d:
            old = Path(d) / "state" / "alpha" / "mirror" / "docs" / "tickets"
            old.mkdir(parents=True)
            (old / "A-9.md").write_text("old")
            remote.pull(floor, lambda a: "=====FILE docs/tickets/A-1.md\nnew\n" if "docs/tickets" in a[-1] else "", d)
            self.assertFalse((old / "A-9.md").exists())
            self.assertTrue((old / "A-1.md").exists())

    def test_an_unreadable_node_keeps_the_copy(self):
        floor = {"id": "alpha", "machine": "node1", "checkout": "/w/alpha", "node_factory": "/f/factory"}
        with tempfile.TemporaryDirectory() as d:
            old = Path(d) / "state" / "alpha" / "mirror" / "docs"
            old.mkdir(parents=True)
            (old / "roadmap.md").write_text("kept")
            remote.pull(floor, lambda a: None, d)
            self.assertEqual((old / "roadmap.md").read_text(), "kept")

    def test_copies_todays_tokens_of_the_floor(self):
        floor = {"id": "alpha", "machine": "node1", "node_factory": "/f/factory"}
        out = json.dumps({"date": "2026-12-23", "floors": {"alpha": {"used": 5, "cached": 2, "opus": 1}, "other": {"used": 9}}})
        with tempfile.TemporaryDirectory() as d:
            remote.pull(floor, lambda a: out if "tokens.json" in a[-1] else "", d)
            got = json.loads((Path(d) / "state" / "alpha" / "tokens.json").read_text())
            self.assertEqual((got["used"], got["date"]), (5, "2026-12-23"))

    def test_an_unreachable_node_leaves_the_files_alone(self):
        import tempfile
        floor = {"id": "alpha", "machine": "node1", "node_factory": "/f/factory"}
        with tempfile.TemporaryDirectory() as d:
            remote.pull(floor, lambda a: None, d)
            self.assertFalse((Path(d) / "state").exists())


class NodeFloorBoard(unittest.TestCase):
    def test_the_board_reads_a_node_floors_copy_like_a_checkout(self):
        import board
        floor = {"id": "alpha", "name": "Alpha", "machine": "node1", "increments": True}
        with tempfile.TemporaryDirectory() as d:
            was, board.FACTORY = board.FACTORY, Path(d)
            try:
                docs = Path(d) / "state" / "alpha" / "mirror" / "docs"
                (docs / "tickets").mkdir(parents=True)
                (docs / "tickets" / "A-1.md").write_text("---\nid: A-1\ntitle: First\nstatus: doing\npriority: 1\n---\n## Why\nBecause\n")
                (docs / "roadmap.md").write_text("# Roadmap\n## Now: Ship it\n- [A-1](tickets/A-1.md)\n")
                items = board.floor_items(floor)
                self.assertEqual([i["id"] for i in items], ["A-1"])
                self.assertEqual(board.floor_increment(floor, items), {"goal": "Ship it", "done": 0, "total": 1})
                shown = board.documents(floor, "# Board")
                self.assertIn("Roadmap", [t["name"] for t in shown["tabs"]])
                self.assertEqual(shown["tabs"][-1]["name"], "Tickets")
                now = next(s for s in board.ticket_list([floor]) if s["name"] == "Now")
                self.assertEqual([t["id"] for t in now["tickets"]], ["A-1"])
            finally:
                board.FACTORY = was

    def test_a_node_floor_without_a_copy_has_no_tickets_and_a_local_floor_is_unchanged(self):
        import board
        with tempfile.TemporaryDirectory() as d:
            was, board.FACTORY = board.FACTORY, Path(d)
            try:
                self.assertEqual(board.floor_items({"id": "alpha", "machine": "node1"}), [])
                self.assertEqual(board.root_of({"id": "b", "path": "/x/b", "machine": "n"}), Path("/x/b"))
            finally:
                board.FACTORY = was

    def test_tokens_use_the_nodes_count_for_a_node_floor(self):
        src = Path(remote.__file__).with_name("tokens.py").read_text()
        self.assertIn('"tokens.json"', src)


class RemoteCi(unittest.TestCase):
    FLOOR = {"id": "alpha", "machine": "node1", "checkout": "/w/alpha", "gitea": True, "repo": "me/alpha"}

    def fake(self, pulls, statuses):
        calls = []

        def run(argv):
            calls.append(argv)
            joined = " ".join(argv)
            if "/pulls?" in joined:
                return None if pulls is None else json.dumps(pulls)
            return json.dumps(statuses.get(argv[-1].split("/commits/")[1].split("/")[0], {}))
        run.calls = calls
        return run

    def test_a_failing_check_on_a_pull_request_is_red_and_asked_through_the_node(self):
        run = self.fake([{"number": 7, "head": {"sha": "abc"}}], {"abc": {"state": "failure", "total_count": 1}})
        got = remote.ci(self.FLOOR, run)
        self.assertTrue(got["red"])
        self.assertEqual(got["problems"], ["alpha: PR #7 is failing"])
        self.assertTrue(all(c[:3] == ["exec", "--on", "node1"] for c in run.calls))

    def test_the_node_is_asked_by_rest_not_tea_api(self):
        run = self.fake([{"number": 7, "head": {"sha": "abc"}}], {"abc": {"state": "success", "total_count": 1}})
        remote.ci(self.FLOOR, run)
        for c in run.calls:
            self.assertNotIn("tea", c)
            self.assertEqual(c[3:6], ["--cwd", "/w/alpha", "sh"])
            self.assertIn("git credential fill", c[7])
            self.assertIn("api/v1", c[7])
        self.assertTrue(run.calls[0][-1].startswith("repos/me/alpha/pulls"))

    def test_a_passing_check_is_not_red(self):
        got = remote.ci(self.FLOOR, self.fake([{"number": 7, "head": {"sha": "abc"}}], {"abc": {"state": "success", "total_count": 2}}))
        self.assertFalse(got["red"])
        self.assertEqual(got["note"], "")

    def test_no_check_anywhere_says_no_ci(self):
        got = remote.ci(self.FLOOR, self.fake([{"number": 7, "head": {"sha": "abc"}}], {"abc": {"state": "", "total_count": 0}}))
        self.assertFalse(got["red"])
        self.assertEqual(got["note"], "no CI")

    def test_a_node_that_cannot_be_asked_is_unknown_not_red(self):
        got = remote.ci(self.FLOOR, self.fake(None, {}))
        self.assertFalse(got["red"])
        self.assertTrue(got["unknown"])

    def test_ci_py_reads_what_the_node_state_pass_wrote(self):
        import ci
        with tempfile.TemporaryDirectory() as t:
            old = ci.FACTORY
            ci.FACTORY = Path(t)
            try:
                self.assertEqual(ci.from_node({"id": "alpha"})["unknown"], ["not asked yet"])
                remote.put(Path(t) / "state" / "ci-remote" / "alpha.json", json.dumps({"red": True, "problems": ["x"], "unknown": [], "note": ""}))
                self.assertTrue(ci.from_node({"id": "alpha"})["red"])
            finally:
                ci.FACTORY = old

    def test_pace_of_a_node_floor_is_held_by_this_building(self):
        import settings
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "my").mkdir()
            budget = root / "my" / "budget.json"
            budget.write_text(json.dumps({"paces": {"manual": {}, "fast": {}}, "floors": {}}))
            remote.init_floor(root, {"id": "alpha", "machine": "node1"})
            self.assertTrue(settings.change(budget, "floor.alpha.pace", "fast", 0, None, state=root / "h.json"))
            self.assertEqual(json.loads(budget.read_text())["floors"]["alpha"]["pace"], "fast")

    def test_start_and_product_page_buttons_are_shown_for_a_node_floor(self):
        panel = (Path(remote.__file__).parent / "mods" / "factory" / "main.js").read_text()
        for name in ("power", "product-page"):
            self.assertRegex(panel, rf'floor\?\.path \|\| floor\?\.machine\)[^\n]*button\("{name}"')
        start = (Path(remote.__file__).parent / "start-floor.sh").read_text()
        self.assertIn('remote.py" start "$floor"', start)  # a node floor starts through its readiness check, whose reason the card shows
        interview = (Path(remote.__file__).parent / "start-interview.sh").read_text()
        self.assertNotIn("floors.json", interview)  # the page lives under this building's my/briefs: the same file for any floor

    def test_a_floor_that_is_not_on_gitea_says_no_ci(self):
        got = remote.ci({**self.FLOOR, "gitea": False}, self.fake([], {}))
        self.assertEqual((got["red"], got["note"]), (False, "no CI"))


if __name__ == "__main__":
    unittest.main()


class Live(unittest.TestCase):
    FLOOR = {"id": "alpha", "machine": "node1", "checkout": "/w/alpha", "node_factory": "/f/factory"}

    def run_fn(self, calls, fail=False):
        def run(argv):
            calls.append(argv)
            if fail:
                return None
            if "inbox" in argv[-1] and "FILE" in argv[-1]:
                return "=====FILE 2026-01-01T00-00-00.md\nhello from the node\n"
            return "- [ ] manager: May I? | why: x | Yes: y | No: z\n" if "questions.md" in argv[-1] else ""
        return run

    def test_reads_live_then_serves_the_cache_for_five_seconds(self):
        import tempfile
        calls = []
        with tempfile.TemporaryDirectory() as d:
            remote.live(self.FLOOR, self.run_fn(calls), d, now=1000)
            first = len(calls)
            self.assertGreater(first, 0)
            remote.live(self.FLOOR, self.run_fn(calls), d, now=1003)
            self.assertEqual(len(calls), first)  # cache respected
            remote.live(self.FLOOR, self.run_fn(calls), d, now=1006)
            self.assertGreater(len(calls), first)
            self.assertIn("May I?", (Path(d) / "state" / "alpha" / "questions.md").read_text())
            seen = json.loads((Path(d) / "state" / "alpha" / "live.json").read_text())
            self.assertEqual((seen["ok"], seen["at"]), (True, 1006))

    def test_a_question_closed_here_stays_closed_until_the_node_closes_it(self):
        import tempfile, desk
        line = "- [ ] manager: May I? | why: x | Yes: y | No: z"
        node = {"text": line + "\n"}

        def run(argv):
            return node["text"] if "questions.md" in argv[-1] else ""
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "my").mkdir()
            (Path(d) / "my" / "floors.json").write_text(json.dumps({"floors": [self.FLOOR]}))
            copy = Path(d) / "state" / "alpha" / "questions.md"
            remote.live(self.FLOOR, run, d, now=1000)
            desk.tick(Path(d), {"floor": "alpha", "line": line}, "questions.md")
            remote.live(self.FLOOR, run, d, now=2000)
            self.assertIn("- [x] manager: May I?", copy.read_text())
            remote.pull(self.FLOOR, run, d)
            self.assertIn("- [x] manager: May I?", copy.read_text())
            node["text"] = ""  # the node's manager closed it: the same words asked again later are a new question
            remote.pull(self.FLOOR, run, d)
            node["text"] = line + "\n"
            remote.pull(self.FLOOR, run, d)
            self.assertIn("- [ ] manager: May I?", copy.read_text())

    def test_a_reply_given_on_the_node_ends_the_wait_here(self):
        import tempfile
        node = '=====FILE sent/2026-01-01T00-00-00.json\n{"to": "manager", "text": "Go?", "reply": "manager: done", "at": 1}\n'

        def run(argv):
            return node if "sent/*.json" in argv[-1] else ""
        with tempfile.TemporaryDirectory() as d:
            mine = Path(d) / "state" / "alpha" / "sent"
            mine.mkdir(parents=True)
            (mine / "2026-01-01T00-00-00.json").write_text(json.dumps({"to": "manager", "text": "Go?", "reply": "", "at": 1, "chases": 1}))
            remote.pull(self.FLOOR, run, d)
            got = json.loads((mine / "2026-01-01T00-00-00.json").read_text())
            self.assertEqual((got["reply"], got["chases"]), ("manager: done", 1))
            self.assertEqual([p.name for p in mine.iterdir()], ["2026-01-01T00-00-00.json"])

    def test_the_nodes_inbox_is_copied_back_without_overwriting(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            mine = Path(d) / "inbox" / "alpha"
            mine.mkdir(parents=True)
            (mine / "2026-02-02T00-00-00.md").write_text("local")
            remote.live(self.FLOOR, self.run_fn([]), d, now=1)
            self.assertEqual((mine / "2026-01-01T00-00-00.md").read_text(), "hello from the node\n")
            self.assertEqual((mine / "2026-02-02T00-00-00.md").read_text(), "local")

    def test_an_unreachable_node_keeps_the_copy_and_says_how_old_it_is(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            remote.live(self.FLOOR, self.run_fn([]), d, now=1000)
            remote.live(self.FLOOR, self.run_fn([], fail=True), d, now=2000)
            self.assertIn("May I?", (Path(d) / "state" / "alpha" / "questions.md").read_text())
            seen = json.loads((Path(d) / "state" / "alpha" / "live.json").read_text())
            self.assertEqual((seen["ok"], seen["copy"]), (False, 1000))
            self.assertIn("unreachable", remote.live_line(seen, 2000))

    def test_the_card_line_shows_age_when_live(self):
        self.assertEqual(remote.live_line({"ok": True, "at": 100, "copy": 100}, 130), "live 30 s ago")
        self.assertEqual(remote.live_line({"ok": False, "at": 200, "copy": 100}, 400),
                         "node unreachable, showing the copy from 300 s ago")
        self.assertEqual(remote.live_line(None, 5), "")


class NodeSpendFromLogs(unittest.TestCase):
    FLOOR = {"id": "alpha", "machine": "node1", "checkout": "/w/alpha", "node_factory": "/f/factory"}

    @staticmethod
    def line(i, out, model="claude-sonnet-5-5", when=None):
        from datetime import datetime
        when = when or datetime.now().astimezone().isoformat()
        return json.dumps({"timestamp": when, "requestId": f"r{i}", "message": {"id": f"m{i}", "model": model,
                           "usage": {"input_tokens": 1, "cache_creation_input_tokens": 2, "output_tokens": out, "cache_read_input_tokens": 7}}})

    def test_a_node_without_tokens_py_shows_spend_counted_from_its_logs(self):
        logs = "\n".join([self.line(1, 10), self.line(1, 12), self.line(2, 5, "claude-opus-5-5")])
        with tempfile.TemporaryDirectory() as d:
            remote.pull(self.FLOOR, lambda a: logs if ".claude/projects" in a[-1] else "", d)
            got = json.loads((Path(d) / "state" / "alpha" / "tokens.json").read_text())
        self.assertEqual((got["used"], got["opus"], got["cached"]), (15 + 8, 8, 14))

    def test_the_nodes_own_count_is_used_when_it_exists(self):
        out = json.dumps({"date": "2026-12-23", "floors": {"alpha": {"used": 5, "cached": 2, "opus": 1}}})
        calls = []
        with tempfile.TemporaryDirectory() as d:
            remote.pull(self.FLOOR, lambda a: calls.append(a[-1]) or (out if "tokens.json" in a[-1] else ""), d)
        self.assertFalse(any(".claude/projects" in c for c in calls))

    def test_unreadable_logs_are_unknown_never_zero(self):
        self.assertIsNone(remote.count_logs(self.FLOOR, lambda a: None))
        for reply, why in (("=====NOLOGS\n", "no Claude session logs"),):
            got = remote.count_logs(self.FLOOR, lambda a: reply)
            self.assertIn(why, got["unknown"])
            self.assertNotIn("used", got)

    def test_tokens_py_flags_unknown_spend_and_counts_known_spend_as_local(self):
        import tokens
        from datetime import date
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)
            (f / "state" / "alpha").mkdir(parents=True)
            (f / "state" / "alpha" / "tokens.json").write_text(json.dumps({"date": date.today().isoformat(), "unknown": "the node cannot be reached"}))
            (f / "my").mkdir()
            (f / "my" / "floors.json").write_text(json.dumps({"floors": [{"id": "alpha", "machine": "n"}]}))
            was = (tokens.FACTORY, tokens.OUT)
            tokens.FACTORY, tokens.OUT = f, f / "state" / "tokens.json"
            try:
                tokens.main()
            finally:
                tokens.FACTORY, tokens.OUT = was
            got = json.loads((f / "state" / "tokens.json").read_text())["floors"]["alpha"]
        self.assertEqual(got["used"], 0)
        self.assertTrue(got["unknown"].startswith("spend unknown: "))
