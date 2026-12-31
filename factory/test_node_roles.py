"""FA-144: the demo's role accounts, run with fake curl and tea: no Docker or Gitea needed."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo" / "nodes-demo"


def script(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)
    path.chmod(0o755)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.env = {**os.environ, "HOME": str(self.tmp), "PATH": f"{self.tmp / 'bin'}:{os.environ['PATH']}",
                    "GIT_CONFIG_NOSYSTEM": "1"}
        for name in ("AGENT_ROLE", "XDG_CONFIG_HOME", "GIT_CONFIG_GLOBAL", "GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME",
                     "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
            self.env.pop(name, None)


class AccountRights(Base):
    def test_no_role_account_can_create_and_only_the_manager_joins_the_create_team(self):
        script(self.tmp / "bin" / "curl", '''#!/bin/sh
echo "$*" >> "$HOME/curl.log"
case "$*" in
  *teams/search*) echo '{"data":[{"id":7,"name":"alpha-managers"}],"ok":true}' ;;
  *tokens*) echo '{"sha1":"abc"}' ;;
esac
''')
        (self.tmp / "t" / "node1").mkdir(parents=True)
        done = subprocess.run(["sh", str(DEMO / "docker" / "gitea-tokens.sh")], capture_output=True, text=True, timeout=60,
                              env={**self.env, "NODES": "", "AGENTS": "node1:alpha", "TDIR": str(self.tmp / "t")})
        self.assertEqual(done.returncode, 0, done.stderr)
        calls = (self.tmp / "curl.log").read_text().splitlines()
        for role in ("manager", "dev", "ba", "qa", "sec", "infra"):
            limits = [c for c in calls if "PATCH" in c and c.endswith(f"/admin/users/alpha-{role}")]
            self.assertEqual(len(limits), 1, role)
            self.assertIn('"max_repo_creation":0', limits[0])
            self.assertIn('"allow_create_organization":false', limits[0])
        team = [c for c in calls if c.endswith("/orgs/factory/teams")]
        self.assertIn('"can_create_org_repo":true', team[0])
        self.assertIn('"includes_all_repositories":false', team[0])
        self.assertEqual([c.split("/teams/7/members/")[1] for c in calls if "/teams/7/members/" in c], ["alpha-manager"])


class NodeAgent(Base):
    def setUp(self):
        super().setUp()
        script(self.tmp / "bin" / "tea", '#!/bin/sh\nmkdir -p "$XDG_CONFIG_HOME/tea" && echo "$*" > "$XDG_CONFIG_HOME/tea/config.yml"\n')
        (self.tmp / ".git-credentials").write_text("http://factory:person-token@gitea:3000\n")
        done = subprocess.run(["sh", str(DEMO / "scripts" / "node-role.sh"), "alpha", "dev"], input="dev-token",
                              env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)

    def password(self, **env):
        out = subprocess.run(["git", "credential", "fill"], input="protocol=http\nhost=gitea:3000\n\n", cwd=self.tmp,
                             env={**self.env, "GIT_TERMINAL_PROMPT": "0", **env}, capture_output=True, text=True, timeout=60)
        return out.stdout.split("password=")[1].strip()

    def test_git_and_tea_use_the_role_token(self):
        self.assertEqual(self.password(AGENT_ROLE="dev"), "dev-token")
        self.assertEqual(self.password(AGENT_ROLE="qa"), "person-token")
        self.assertEqual(self.password(), "person-token")
        self.assertIn("dev-token", (self.tmp / ".gitea-roles" / "dev" / "tea" / "config.yml").read_text())
        self.assertEqual((self.tmp / ".gitea-roles" / "dev" / "git-credentials").stat().st_mode & 0o777, 0o600)

    def started(self, name):
        done = subprocess.run(["sh", str(ROOT / "factory" / "gateway-env.sh"), "sh", "-c",
                               'echo "${AGENT_ROLE-} ${GIT_AUTHOR_NAME-} ${GIT_COMMITTER_EMAIL-}"', "x", "--name", name],
                              env=self.env, capture_output=True, text=True, timeout=60)
        return done.stdout.split()

    def test_a_started_agent_gets_its_role_from_its_name(self):
        for name in ("alpha-dev", "alpha-dev2"):
            self.assertEqual(self.started(name), ["dev", "alpha-dev", "alpha-dev@demo.invalid"])
        self.assertEqual(self.started("alpha-qa"), [])


if __name__ == "__main__":
    unittest.main()
