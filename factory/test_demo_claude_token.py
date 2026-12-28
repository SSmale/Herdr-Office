"""FA-113: the node agents get the Claude token from the private file, and it never reaches gateway.env."""
import subprocess, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GW = ROOT / "factory/gateway-env.sh"
SECRET = "sk-test-" + "token-1234"  # built in pieces: no token-like literal in the file


class GatewayEnv(unittest.TestCase):
    def run_gw(self, token_file=None, gateway_env=None):
        home = tempfile.mkdtemp()
        fac = Path(tempfile.mkdtemp()) / "factory"
        (fac / "my").mkdir(parents=True)
        (fac / "gateway-env.sh").write_text(GW.read_text())
        if token_file:
            p = Path(home) / ".claude-oauth-token"
            p.write_text(token_file); p.chmod(0o600)
        if gateway_env:
            (fac / "my/gateway.env").write_text(gateway_env)
        env = {"PATH": "/usr/bin:/bin", "HOME": home}
        r = subprocess.run(["sh", str(fac / "gateway-env.sh"), "sh", "-c", 'printf "%s" "${CLAUDE_CODE_OAUTH_TOKEN-unset}"'],
                           env=env, capture_output=True, text=True)
        return r.stdout, fac

    def test_exports_from_private_file(self):
        self.assertEqual(self.run_gw(token_file=SECRET)[0], SECRET)

    def test_no_file_unchanged(self):
        self.assertEqual(self.run_gw()[0], "unset")

    def test_gateway_env_wins_and_is_not_touched(self):
        out, fac = self.run_gw(token_file=SECRET, gateway_env="CLAUDE_CODE_OAUTH_TOKEN=other\n")
        self.assertEqual(out, "other")
        self.assertEqual((fac / "my/gateway.env").read_text(), "CLAUDE_CODE_OAUTH_TOKEN=other\n")

    def test_token_never_written_to_gateway_env(self):
        _, fac = self.run_gw(token_file=SECRET)
        self.assertFalse((fac / "my/gateway.env").exists())


class Wiring(unittest.TestCase):
    def test_compose_passes_token_by_name_to_every_node(self):
        t = (ROOT / "demo/nodes-demo/docker-compose.yml").read_text()
        self.assertEqual(t.count('CLAUDE_CODE_OAUTH_TOKEN: "${CLAUDE_CODE_OAUTH_TOKEN:-}"'), 3)

    def test_entrypoint_keeps_it_in_a_private_file_and_unsets_it(self):
        t = (ROOT / "demo/nodes-demo/docker/node/entrypoint.sh").read_text()
        self.assertIn("umask 077", t)
        self.assertIn("/home/herdr/.claude-oauth-token", t)
        self.assertRegex(t, r"unset [^\n]*CLAUDE_CODE_OAUTH_TOKEN")

    def test_docs_give_the_one_host_step(self):
        t = (ROOT / "docs/how-to-remote-instance.md").read_text()
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN=$(security find-generic-password -s herdr-claude-setup-token -w) docker compose up -d", t)


if __name__ == "__main__":
    unittest.main()



class PollerSurvivesQemu(unittest.TestCase):  # FA-115: the poller died with a Go runtime fault on an arm64 host
    def test_poller_runs_without_gc_workers_and_is_restarted(self):
        s = (ROOT / "demo/nodes-demo/docker/node/entrypoint.sh").read_text()
        i = s.index("poller >>")
        block = s[s.rindex("(while :", 0, i):i]
        self.assertIn("GOGC=off", block)
        self.assertNotIn("GOMEMLIMIT", block)  # FA-157: the limit is what starts the GC that crashes under qemu
        self.assertTrue(subprocess.run(["sh", "-n", str(ROOT / "demo/nodes-demo/docker/node/entrypoint.sh")]).returncode == 0)
