"""FA-196: the real floors run in their own stack; the demo's scripts cannot touch it. Fake docker and hc: no Docker needed."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

DEMO = Path(__file__).resolve().parent.parent / "demo/nodes-demo"

# State: $FAKE/volumes (one name a line), $FAKE/containers ("<id> <project> <service>" a line). Every call is logged.
DOCKER = r'''#!/usr/bin/env python3
import os, sys
d = os.environ["FAKE"]; a = sys.argv[1:]
open(d + "/calls.log", "a").write("docker " + " ".join(a) + "\n")
if "CLAUDE_CODE_OAUTH_TOKEN" in os.environ: open(d + "/calls.log", "a").write("leak " + " ".join(a) + "\n")
def lines(n):
    p = d + "/" + n
    return open(p).read().split("\n")[:-1] if os.path.exists(p) else []
vols = lines("volumes")
def save(v): open(d + "/volumes", "w").write("".join(x + "\n" for x in v))
def label(key):
    return next((x.split("=", 2)[2] for x in a if x.startswith("label=com.docker.compose." + key + "=")), None)
if a[0] == "ps":
    for i, p, s in (l.split() for l in lines("containers")):
        if label("project") in (None, p) and label("service") in (None, s): print(i)
elif a[:2] == ["volume", "inspect"]:
    sys.exit(0 if a[2] in vols else 1)
elif a[:2] == ["volume", "create"]:
    save(vols + [a[-1]])
elif a[:2] == ["volume", "rm"]:
    save([v for v in vols if v != a[-1]])
elif a[:2] == ["volume", "ls"]:
    print("".join(v + "\n" for v in vols if v.startswith((label("project") or "") + "_")), end="")
elif a[0] == "cp":
    if os.environ.get("FAIL_CP"): sys.exit(1)
    if "-" == a[-1]: sys.stdout.write("tar of " + a[-2])
    else: sys.stdin.read()
elif a[:2] == ["compose", "up"] and "--no-start" in a:
    p = os.environ["COMPOSE_PROJECT_NAME"]
    open(d + "/containers", "a").write("".join(f"{p}-node{n} {p} node{n}\n" for n in (1, 2, 3)))
    save(vols + [f"{p}_claude1", f"{p}_factory1"])
'''
HC = '#!/bin/sh\necho "hc $*" >> "$FAKE/calls.log"\n'


class Fake(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        (self.tmp / "bin").mkdir()
        for name, body in (("docker", DOCKER), ("hc", HC)):
            (self.tmp / "bin" / name).write_text(body)
            (self.tmp / "bin" / name).chmod(0o755)
        self.env = {"PATH": f"{self.tmp / 'bin'}:/usr/bin:/bin", "FAKE": str(self.tmp), "HOME": str(self.tmp),
                    "MOVE_SETUP": 'echo "setup $COMPOSE_PROJECT_NAME $DEMO_SSH_1" >> "$FAKE/calls.log"'}

    def sh(self, script, *args, **env):
        return subprocess.run(["sh", f"scripts/{script}", *args], cwd=DEMO, env={**self.env, **env}, capture_output=True, text=True, timeout=60)

    def calls(self):
        p = self.tmp / "calls.log"
        return p.read_text().splitlines() if p.exists() else []

    def live(self, volumes=("nodes-demo_claude1", "nodes-demo_gitea-data"), project="nodes-demo"):
        """Today: the real floors run in the nodes-demo project."""
        (self.tmp / "containers").write_text("".join(f"old{n} {project} node{n}\n" for n in (1, 2, 3)))
        (self.tmp / "volumes").write_text("".join(v + "\n" for v in volumes))


class Names(Fake):
    def env_of(self, script, **extra):
        names = "COMPOSE_PROJECT_NAME COMPOSE_FILE DEMO_SSH_1 DEMO_SSH_2 DEMO_SSH_3 DEMO_VNC_1 DEMO_VNC_2 DEMO_PORT_1 DEMO_PORT_2 DEMO_GITEA".split()
        code = f". scripts/{script}; " + "; ".join(f'echo {v}=${{{v}-}}' for v in names)
        r = subprocess.run(["sh", "-c", code], cwd=DEMO, env={**self.env, **extra}, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return dict(line.split("=", 1) for line in r.stdout.splitlines())

    def test_the_two_stacks_share_no_name_or_port(self):
        demo, floors = self.env_of("demo-env.sh"), self.env_of("floors-env.sh")
        self.assertEqual(floors["COMPOSE_PROJECT_NAME"], "nodes-floors")
        self.assertEqual(floors["COMPOSE_FILE"], "docker-compose.yml:docker-compose.floors.yml")
        ports = lambda e: {v for k, v in e.items() if k.startswith("DEMO_")}
        self.assertEqual(ports(demo) & ports(floors), set())
        self.assertEqual(len(ports(floors)), 8)

    def test_a_demo_shells_ports_do_not_leak_into_the_real_stack(self):
        self.assertEqual(self.env_of("floors-env.sh", DEMO_SSH_1="2201")["DEMO_SSH_1"], "2211")

    def test_a_test_copy_of_the_real_stack_moves_every_port(self):
        a, b = self.env_of("floors-env.sh"), self.env_of("floors-env.sh", FLOORS_PROJECT="qa-f")
        self.assertEqual(b["COMPOSE_PROJECT_NAME"], "qa-f")
        self.assertTrue(all(a[k] != b[k] for k in a if k.startswith("DEMO_")))

    def test_the_real_stack_is_never_named_like_the_demo(self):
        self.assertNotEqual(self.sh("floors.sh", "up", FLOORS_PROJECT="nodes-demo").returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_demo_scripts_refuse_the_real_stack(self):
        for script, args in (("demo.sh", ()), ("demo.sh", ("down", "-v")), ("qa-demo.sh", ("down",)),
                             *((p.name, ()) for p in sorted((DEMO / "scripts").glob("test-*.sh"))), ("replies-live.sh", ())):
            for var in ("DEMO_PROJECT", "COMPOSE_PROJECT_NAME"):
                with self.subTest(script=script, var=var):
                    r = self.sh(script, *args, **{var: "nodes-floors"})
                    self.assertNotEqual(r.returncode, 0)
                    self.assertIn("nodes-floors", r.stderr)
        self.assertEqual(self.calls(), [])

    def test_only_the_real_stack_makes_the_factory_folder_a_volume(self):
        base = (DEMO / "docker-compose.yml").read_text()
        over = (DEMO / "docker-compose.floors.yml").read_text()
        for n in (1, 2, 3):
            self.assertIn(f"work{n}:/home/herdr/work", base)
            self.assertIn(f"factory{n}:/home/herdr/factory-src", over)
        self.assertNotIn("factory-src", base)

    def test_the_demo_uses_its_own_machine_names(self):
        for name in ("add-to-my-app.sh", "readd-machines.sh"):
            text = (DEMO / "scripts" / name).read_text()
            self.assertIn("demo1 demo2 demo3", text)
            self.assertNotIn("node1 node2 node3", text)

    def test_provisioning_never_removes_the_factory_folder(self):
        self.assertNotIn("rm -rf /home/herdr/factory-src", (DEMO / "scripts/provision-agents.sh").read_text())


RUNNING = ("test-agent.sh", "test-demo-pr.sh", "test-facts.sh", "test-observer.sh", "test-restart.sh", "test-tokens.sh", "replies-live.sh")


class DemoTests(Fake):
    """The scripts that act on a running demo pick their stack as demo.sh does, and refuse what it refuses."""

    def test_they_refuse_the_stack_that_still_holds_the_real_floors(self):
        for volumes in (("nodes-demo_claude1",), ("nodes-demo-kept",)):
            self.live(volumes=volumes)
            for name in RUNNING:
                with self.subTest(script=name, volumes=volumes):
                    r = self.sh(name)
                    self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                    self.assertIn("real floors", r.stderr)
        self.assertEqual([c for c in self.calls() if c.startswith("docker compose")], [])

    def test_they_act_on_the_project_that_was_named(self):
        for env, want in (({}, "nodes-demo"), ({"DEMO_PROJECT": "qa-x"}, "qa-x"), ({"COMPOSE_PROJECT_NAME": "qa-y"}, "qa-y")):
            code = '. scripts/demo-only.sh; echo "$COMPOSE_PROJECT_NAME $DEMO_GITEA"'
            r = subprocess.run(["sh", "-c", code], cwd=DEMO, env={**self.env, **env}, capture_output=True, text=True)
            name, port = r.stdout.split()
            self.assertEqual((name, port == "3000"), (want, want == "nodes-demo"), r.stderr)
        for name in RUNNING:
            self.assertIn(". scripts/demo-only.sh", (DEMO / "scripts" / name).read_text(), name)

    def test_the_facts_test_takes_its_commit_back(self):
        repo = self.tmp / "alpha"
        git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, text=True, check=True).stdout
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        git("commit", "-q", "--allow-empty", "-m", "before")
        head = git("rev-parse", "HEAD")
        (self.tmp / "bin" / "docker").write_text(f'#!/bin/sh\nfor c; do :; done\ncase "$*" in *"su herdr -c"*) echo "$c" >> "$FAKE/calls.log"; sh -c "$(echo "$c" | sed "s#/home/herdr/work/alpha#{repo}#")" ;; *volume*) exit 1 ;; esac\n')
        for name in ("curl", "sleep"):
            (self.tmp / "bin" / name).write_text("#!/bin/sh\nexit 0\n")
            (self.tmp / "bin" / name).chmod(0o755)
        self.sh("test-facts.sh", DEMO_PROJECT="qa-x")
        self.assertIn("commit -q --allow-empty", "\n".join(self.calls()))
        self.assertEqual(git("rev-parse", "HEAD"), head)


class TestCopyMove(Fake):
    def test_a_test_copy_never_forgets_the_real_machines(self):
        self.live(volumes=("qa-src_claude1",), project="qa-src")
        r = self.sh("floors.sh", "move", FLOORS_PROJECT="qa-f", MOVE_FROM="qa-src")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([c for c in self.calls() if c.startswith("hc")], [f"hc machine rm qa-f-node{n}" for n in (1, 2, 3)])


    def test_a_test_copy_never_takes_a_real_stack_as_its_source(self):
        self.live()
        for env in ({}, {"MOVE_FROM": "nodes-demo"}, {"MOVE_FROM": "nodes-floors"}):
            r = self.sh("floors.sh", "move", FLOORS_PROJECT="qa-f", **env)
            self.assertNotEqual(r.returncode, 0, env)
            self.assertIn("MOVE_FROM", r.stderr)
        self.assertEqual(self.calls(), [])


BY_HAND = (("sh", "provision-agents.sh"), ("sh", "web-stop.sh"), ("sh", "web-start.sh"), ("sh", "ensure-poller.sh"), ("sh", "seed-demo-pr.sh"),
           ("sh", "add-to-my-app.sh"), ("sh", "readd-machines.sh"), ("python3", "gitea-e2e.py"))


class ByHand(Fake):
    def setUp(self):
        super().setUp()
        for name in ("curl", "sleep"):
            (self.tmp / "bin" / name).write_text('#!/bin/sh\nexit 0\n')
            (self.tmp / "bin" / name).chmod(0o755)
        (self.tmp / "key").write_text("not a key")
        self.env.update({"APP": "/nonexistent", "DEMO_GITEA": "1", "PYTHONDONTWRITEBYTECODE": "1"})

    def run_by_hand(self, shell, name, **env):
        args = [str(self.tmp / "key")] if name in ("add-to-my-app.sh", "readd-machines.sh") else []
        return subprocess.run([shell, f"scripts/{name}", *args], cwd=DEMO, env={**self.env, **env}, capture_output=True, text=True, timeout=60)

    def acted(self):
        return [c for c in self.calls() if not c.startswith("docker volume") and not c.startswith("docker ps") and not c.startswith("docker cp")]

    def test_refused_on_the_real_floors_and_on_the_stack_that_still_holds_them(self):
        for env, volumes in (({"DEMO_PROJECT": "nodes-floors"}, ()), ({"COMPOSE_PROJECT_NAME": "nodes-floors"}, ()),
                             ({}, ("nodes-demo_claude1",)), ({}, ("nodes-demo-kept",))):
            self.live(volumes=volumes)
            for shell, name in BY_HAND:
                with self.subTest(script=name, env=env, volumes=volumes):
                    r = self.run_by_hand(shell, name, **env)
                    self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                    self.assertRegex(r.stderr, "real floors|nodes-floors")
        self.assertEqual(self.acted(), [])

    def test_the_named_demo_project_is_the_one_acted_on(self):
        self.live()
        (self.tmp / "bin" / "docker").write_text('#!/bin/sh\necho "$COMPOSE_PROJECT_NAME $*" >> "$FAKE/calls.log"\n')
        self.run_by_hand("sh", "web-stop.sh", DEMO_PROJECT="qa-x")
        self.assertTrue(self.calls())
        self.assertEqual({c.split()[0] for c in self.calls()}, {"qa-x"})

    def test_the_stacks_own_scripts_can_still_call_them(self):
        self.live()
        r = self.run_by_hand("sh", "web-stop.sh", STACK_CALL="1", COMPOSE_PROJECT_NAME="nodes-floors")
        self.assertNotIn("refused", r.stderr)
        self.assertTrue(self.acted())
        setup = (DEMO / "scripts/setup-all.sh").read_text()
        for name in ("provision-agents.sh", "seed-demo-pr.sh", "ensure-poller.sh"):
            self.assertRegex(setup, f"STACK_CALL=1 [^\\n]*sh [^\\n]*{name}")
        self.assertIn("STACK_CALL=1 sh scripts/web-start.sh", (DEMO / "scripts/stack-up.sh").read_text())


class DemoReset(Fake):
    def test_down_v_of_a_plain_demo_runs(self):
        self.assertEqual(self.sh("demo.sh", "down", "-v").returncode, 0)
        self.assertIn("docker compose down -v", self.calls())

    def test_down_is_refused_while_the_floors_have_not_moved(self):
        self.live()
        for args in (("down",), ("down", "-v")):
            r = self.sh("demo.sh", *args)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("floors.sh move", r.stderr)
        self.assertEqual([c for c in self.calls() if c.startswith("docker compose")], [])

    def test_up_and_down_are_refused_while_the_old_copies_exist(self):
        self.live(volumes=("nodes-demo_claude1", "nodes-demo-kept", "nodes-floors_factory1"))
        for args in ((), ("down", "-v")):
            r = self.sh("demo.sh", *args)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("docker volume rm nodes-demo-kept", r.stderr)
        self.assertEqual([c for c in self.calls() if c.startswith("docker compose")], [])

    def test_another_demo_project_is_never_blocked(self):
        self.live(volumes=("nodes-demo-kept",))
        self.assertEqual(self.sh("demo.sh", "down", "-v", DEMO_PROJECT="qa-x").returncode, 0)

    def test_the_real_stack_is_not_started_before_the_move(self):
        self.live()
        for args in (("up",), ("setup",), ("recreate",)):
            r = self.sh("floors.sh", *args)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("floors.sh move", r.stderr)


class Move(Fake):
    def test_a_half_done_move_still_counts_as_not_moved(self):
        self.live()
        self.assertNotEqual(self.sh("floors.sh", "move", FAIL_CP="1").returncode, 0)
        self.assertIn("nodes-floors_factory1", (self.tmp / "volumes").read_text())
        before = len(self.calls())
        for script, args in (("demo.sh", ("down", "-v")), ("floors.sh", ("up",)), ("floors.sh", ("setup",)), ("floors.sh", ("recreate",))):
            r = self.sh(script, *args)
            self.assertNotEqual(r.returncode, 0, (script, args))
            self.assertIn("floors.sh move", r.stderr)
        self.assertEqual([c for c in self.calls()[before:] if c.startswith("docker compose")], [])

    def test_compose_never_sees_the_token_and_setup_still_gets_it(self):
        token = {"CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "oauth"}
        self.live()
        setup = 'echo "setup got ${CLAUDE_CODE_OAUTH_TOKEN-none}" >> "$FAKE/calls.log"'
        self.assertEqual(self.sh("floors.sh", "move", MOVE_SETUP=setup, **token).returncode, 0)
        self.assertIn("setup got " + token["CLAUDE_CODE_OAUTH_TOKEN"], self.calls())
        self.assertEqual([c for c in self.calls() if c.startswith("leak")], [])

    def test_recreate_and_up_hide_the_token_from_compose(self):
        scripts = self.tmp / "demo" / "scripts"
        scripts.mkdir(parents=True)
        for name in ("floors.sh", "floors-env.sh", "stacks.sh"):
            shutil.copy(DEMO / "scripts" / name, scripts / name)
        (scripts / "setup-all.sh").write_text('echo "setup got ${CLAUDE_CODE_OAUTH_TOKEN-none}" >> "$FAKE/calls.log"\n')
        (scripts / "stack-up.sh").write_text('docker compose up -d\n')
        env = {**self.env, "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "oauth"}
        for cmd in ("up", "recreate", "setup"):
            r = subprocess.run(["sh", str(scripts / "floors.sh"), cmd], env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls().count("setup got " + env["CLAUDE_CODE_OAUTH_TOKEN"]), 2)
        self.assertEqual([c for c in self.calls() if c.startswith("leak")], [])

    def test_the_remote_test_refuses_either_real_stack(self):
        for name in ("nodes-floors", "nodes-demo"):
            r = self.sh("test-remote.sh", TEST_PROJECT=name)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(name, r.stderr)
        self.assertEqual(self.calls(), [])

    def test_copies_state_and_never_writes_the_source(self):
        self.live()
        r = self.sh("floors.sh", "move")
        self.assertEqual(r.returncode, 0, r.stderr)
        calls = self.calls()
        copies = [c for c in calls if c.startswith("docker run")]
        self.assertEqual(len(copies), 2)
        self.assertTrue(all("-v nodes-demo_" in c and ":/from:ro -v nodes-floors_" in c for c in copies), copies)
        for n in (1, 2, 3):
            for folder in ("factory-src", "work"):
                self.assertIn(f"docker cp old{n}:/home/herdr/{folder}/. -", calls)
                self.assertIn(f"docker cp -a - nodes-floors-node{n}:/home/herdr/{folder}", calls)
            self.assertIn(f"hc machine rm node{n}", calls)
        self.assertEqual([c for c in calls if c.startswith("docker cp") and c.split(":")[0].endswith("- old1")], [])
        self.assertIn("docker stop old1 old2 old3", calls)
        self.assertEqual([c for c in calls if "down" in c or " rm " in c and "old" in c or "volume rm nodes-demo" in c], [])
        self.assertIn("setup nodes-floors 2211", calls)
        self.assertIn("docker compose -p nodes-demo down -v && docker volume rm nodes-demo-kept", r.stdout)

    def test_a_second_move_is_refused(self):
        self.live()
        self.sh("floors.sh", "move")
        before = len(self.calls())
        self.assertNotEqual(self.sh("floors.sh", "move").returncode, 0)
        self.assertEqual([c for c in self.calls()[before:] if c.startswith(("docker run", "docker cp", "docker stop"))], [])

    def test_never_overwrites_a_real_stack_that_is_in_use(self):
        self.live(volumes=("nodes-demo_claude1", "nodes-floors_claude1"))
        self.assertNotEqual(self.sh("floors.sh", "move").returncode, 0)
        self.assertEqual([c for c in self.calls() if c.startswith(("docker run", "docker cp", "docker stop"))], [])

    def test_a_failed_copy_marks_nothing_moved_and_can_be_run_again(self):
        self.live()
        self.assertNotEqual(self.sh("floors.sh", "move", FAIL_CP="1").returncode, 0)
        self.assertNotIn("nodes-demo-kept", (self.tmp / "volumes").read_text())
        self.assertEqual([c for c in self.calls() if c.startswith("hc")], [])
        again = self.sh("floors.sh", "move")
        self.assertEqual(again.returncode, 0, again.stderr)

    def test_nothing_to_move(self):
        r = self.sh("floors.sh", "move")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("nodes-demo", r.stderr)


if __name__ == "__main__":
    unittest.main()
