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
    def tokens(self, nodes="", **codes):
        script(self.tmp / "bin" / "curl", '''#!/bin/sh
echo "$*" >> "$HOME/curl.log"
case "$*" in
  *teams/search*) echo '{"data":[{"id":7,"name":"alpha-managers"}],"ok":true}' ;;
  *"-X PATCH"*) printf %s "${PATCH_CODE:-200}" ;;
  */teams/7/members/*) printf %s "${TEAM_CODE:-204}" ;;
  *"-X DELETE"*) printf 204 ;;
  *tokens*) echo '{"sha1":"abc"}' ;;
esac
''')
        (self.tmp / "t" / "node1").mkdir(parents=True, exist_ok=True)
        return subprocess.run(["sh", str(DEMO / "docker" / "gitea-tokens.sh")], capture_output=True, text=True, timeout=60,
                              env={**self.env, "NODES": nodes, "AGENTS": "node1:alpha", "TDIR": str(self.tmp / "t"), **codes})

    def test_replies_off_removes_and_revokes_the_role_tokens(self):
        self.assertEqual(self.tokens("node1:person1:on").returncode, 0)
        self.assertEqual((self.tmp / "t" / "node1" / "alpha-dev").read_text(), "abc")
        done = self.tokens("node1:person1:off")
        self.assertEqual(done.returncode, 0, done.stdout)
        calls = (self.tmp / "curl.log").read_text()
        for role in ("manager", "dev", "ba", "qa", "sec", "infra"):
            self.assertEqual((self.tmp / "t" / "node1" / f"alpha-{role}").read_text(), "", role)
        self.assertIn("-X DELETE http://gitea:3000/api/v1/users/alpha-dev/tokens/node1-alpha-dev", calls.split('"name":"node1-alpha-infra"')[1])

    def test_a_failed_limit_or_team_add_fails_the_job(self):
        for codes in ({"PATCH_CODE": "422"}, {"TEAM_CODE": "404"}):
            self.assertNotEqual(self.tokens(**codes).returncode, 0, codes)

    def test_no_role_account_can_create_and_only_the_manager_joins_the_create_team(self):
        done = self.tokens()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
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

    def test_the_demo_gitea_counts_forks_against_the_repo_limit(self):
        s = (DEMO / "docker-compose.yml").read_text()
        self.assertIn('GITEA__repository__ALLOW_FORK_WITHOUT_MAXIMUM_LIMIT: "false"', s)


class RepliesOff(Base):
    def reply_info(self, write):
        t = self.tmp / "tokens"
        t.mkdir(exist_ok=True)
        for name, body in (("floor", "alpha"), ("repo", "factory/alpha"), ("write", write), ("alpha-dev", "role-token")):
            (t / name).write_text(body)
        source = (DEMO / "docker" / "node" / "agent-git").read_text()
        script(self.tmp / "agent-git", source.replace("T=/etc/herdr-tokens\n", f"T={t}\n"))
        script(self.tmp / "bin" / "curl", '#!/bin/sh\ncat >/dev/null\necho \'{"login":"alpha-dev"}\'\n')
        script(self.tmp / "bin" / "jq", '#!/bin/sh\ncat >/dev/null\necho alpha-dev\n')
        done = subprocess.run(["bash", str(self.tmp / "agent-git"), "reply-info"], env={**self.env, "AGENT_ROLE": "dev"},
                              capture_output=True, text=True, timeout=60)
        return done.stdout.split()

    def test_a_role_token_is_not_used_without_a_write_token(self):
        self.assertEqual(self.reply_info("person-token"), ["on", "alpha-dev"])
        self.assertEqual(self.reply_info(""), ["off"])

    def test_provisioning_gives_no_role_accounts_without_a_write_token(self):
        s = (DEMO / "scripts" / "provision-agents.sh").read_text()
        self.assertIn('rm -rf "$HOME/.gitea-roles"', s)
        self.assertIn("root test -s /etc/herdr-tokens/write", s)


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

    def test_an_empty_token_removes_the_role_account(self):
        done = subprocess.run(["sh", str(DEMO / "scripts" / "node-role.sh"), "alpha", "dev"], input="",
                              env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse((self.tmp / ".gitea-roles" / "dev").exists())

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
