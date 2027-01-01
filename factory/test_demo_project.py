"""FA-158: a test run of the demo uses its own compose project and ports; the default stack is never recreated."""
import os, subprocess, unittest
from pathlib import Path

DEMO = Path(__file__).resolve().parent.parent / "demo/nodes-demo"
VARS = ["COMPOSE_PROJECT_NAME", "DEMO_SSH_1", "DEMO_SSH_2", "DEMO_SSH_3", "DEMO_VNC_1", "DEMO_VNC_2", "DEMO_PORT_1", "DEMO_PORT_2", "DEMO_GITEA"]


def env_for(**extra):
    env = {"PATH": "/usr/bin:/bin"}
    env.update(extra)
    script = ". scripts/demo-env.sh; " + "; ".join(f'echo {v}=${{{v}-}}' for v in VARS)
    r = subprocess.run(["sh", "-c", script], cwd=DEMO, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return dict(line.split("=", 1) for line in r.stdout.splitlines())


class ProjectAndPorts(unittest.TestCase):
    def test_default_keeps_todays_names_and_ports(self):
        e = env_for()
        self.assertEqual(e["COMPOSE_PROJECT_NAME"], "nodes-demo")
        self.assertEqual((e["DEMO_SSH_1"], e["DEMO_PORT_1"], e["DEMO_VNC_2"], e["DEMO_GITEA"]), ("2201", "8081", "6082", "3000"))

    def test_other_project_gets_other_name_and_every_port_moved(self):
        d, t = env_for(), env_for(DEMO_PROJECT="qa-x")
        self.assertEqual(t["COMPOSE_PROJECT_NAME"], "qa-x")
        ports = [v for v in VARS if v != "COMPOSE_PROJECT_NAME"]
        self.assertTrue(all(int(t[v]) != int(d[v]) for v in ports))
        self.assertEqual(len({t[v] for v in ports}), len(ports))

    def test_explicit_offset_is_added(self):
        t = env_for(DEMO_PROJECT="qa-x", DEMO_PORT_OFFSET="500")
        self.assertEqual((t["DEMO_SSH_1"], t["DEMO_GITEA"]), ("2701", "3500"))

    def test_same_name_same_ports(self):
        self.assertEqual(env_for(DEMO_PROJECT="qa-x"), env_for(DEMO_PROJECT="qa-x"))

    def test_explicit_port_wins(self):
        self.assertEqual(env_for(DEMO_PROJECT="qa-x", DEMO_GITEA="3999")["DEMO_GITEA"], "3999")

    def test_project_name_must_be_a_safe_word(self):
        r = subprocess.run(["sh", "-c", ". scripts/demo-env.sh"], cwd=DEMO, env={"PATH": "/usr/bin:/bin", "DEMO_PROJECT": "Bad Name;x"}, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)

    def test_offset_on_default_project_refused(self):
        r = subprocess.run(["sh", "-c", ". scripts/demo-env.sh"], cwd=DEMO, env={"PATH": "/usr/bin:/bin", "DEMO_PORT_OFFSET": "5"}, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)


class QaScript(unittest.TestCase):
    def run_qa(self, *args, **env):
        e = {"PATH": "/usr/bin:/bin", "DEMO_DRY_RUN": "1", **env}
        return subprocess.run(["sh", "scripts/qa-demo.sh", *args], cwd=DEMO, env=e, capture_output=True, text=True)

    def test_refuses_without_project_or_with_the_default(self):
        self.assertNotEqual(self.run_qa("up").returncode, 0)
        self.assertNotEqual(self.run_qa("up", DEMO_PROJECT="nodes-demo").returncode, 0)

    def test_up_names_the_project_and_never_the_default(self):
        r = self.run_qa("up", DEMO_PROJECT="qa-x")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("docker compose -p qa-x up -d --build", r.stdout)
        self.assertNotIn("-p nodes-demo", r.stdout)

    def test_down_is_scoped_to_the_project(self):
        self.assertIn("docker compose -p qa-x down -v", self.run_qa("down", DEMO_PROJECT="qa-x").stdout)

    def test_unknown_action_refused(self):
        self.assertNotEqual(self.run_qa("rm", DEMO_PROJECT="qa-x").returncode, 0)


class Wiring(unittest.TestCase):
    def test_default_up_never_recreates(self):
        self.assertIn("up -d --build --no-recreate", (DEMO / "scripts/stack-up.sh").read_text())

    def test_demo_sh_uses_the_project_env(self):
        self.assertIn("scripts/demo-env.sh", (DEMO / "scripts/demo.sh").read_text())


if __name__ == "__main__":
    unittest.main()
