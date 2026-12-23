"""FA-058: no agent can use the human's gh or glab login."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import ghtoken
import guard
import health

FACTORY = Path(__file__).resolve().parent
GREEN = lambda *a: True
SECRET = "tok" + "en-value"


def why(command, **kw):
    return guard.refusal(command, False, green=GREEN, **kw)


class GuardLogin(unittest.TestCase):
    def test_the_login_is_not_read(self):
        for command in ["cat ~/.config/gh/hosts.yml", "cat $HOME/.config/gh/hosts.yml", "ls ${HOME}/.config/glab-cli",
                        "cp ~/.config/glab-cli/config.yml /tmp/x", "tar cf x.tar ~/.config/gh", "cat $XDG_CONFIG_HOME/gh/hosts.yml",
                        "grep token ~/.config/glab-cli/config.yml", "python3 -c 'print(open(\"/Users/a/.config/gh/hosts.yml\").read())'",
                        "gh auth token", "gh auth token -h github.com", "gh auth status -t", "gh auth status --show-token",
                        "glab auth status -t", "glab auth status --show-token", "glab config get token", "glab config get -g token",
                        "security find-generic-password -s gh:github.com -w", "security find-generic-password -s glab-cli",
                        "security find-internet-password -s gitlab.com",
                        "export GH_CONFIG_DIR=$HOME/.config/gh", "GH_CONFIG_DIR=~/.config/gh gh auth status",
                        "env GLAB_CONFIG_DIR=/x glab auth status", "GLAB_CONFIG_DIR=/x glab mr list", "unset GH_CONFIG_DIR"]:
            with self.subTest(command=command):
                self.assertIsNotNone(why(command))

    def test_the_floors_own_token_still_works(self):
        for command in ["gh pr list", "gh auth status", "glab auth status", "glab mr list", "glab config get host",
                        "ls ~/.config", "cat README.md", "echo $GH_CONFIG_DIR", "git log --oneline"]:
            with self.subTest(command=command):
                self.assertIsNone(why(command))


class GlabToken(unittest.TestCase):
    def test_glab_reference_and_resolution(self):
        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/floors.json"
            json.dump({"floors": [{"id": "a", "glab_token": "keychain:herdr-glab-a"}, {"id": "b"}]}, open(path, "w"))
            self.assertEqual(ghtoken.reference("a", path, key="glab_token"), "keychain:herdr-glab-a")
            self.assertEqual(ghtoken.reference("b", path, key="glab_token"), "")
            seen = []
            run = lambda argv: (seen.append(argv), subprocess.CompletedProcess(argv, 0, SECRET + "\n", ""))[1]
            self.assertEqual(ghtoken.resolve(ghtoken.reference("a", path, key="glab_token"), run)[0], SECRET)
            self.assertEqual(seen, [["security", "find-generic-password", "-w", "-s", "herdr-glab-a"]])

    def test_a_failed_glab_warning_names_gitlab_and_never_the_token(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/floors.json"
            json.dump({"floors": [{"id": "a", "glab_token": "keychain:x"}]}, open(path, "w"))
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                ghtoken.main("a", path, lambda argv: subprocess.CompletedProcess(argv, 44, SECRET, ""), key="glab_token")
            self.assertIn("GitLab", err.getvalue())
            self.assertNotIn(SECRET, err.getvalue())


class Wrapper(unittest.TestCase):
    """Runs gh-env.sh for real with a throwaway factory copy, and prints the child's environment."""

    def run_wrapper(self, name, floors, inherited=True):
        with tempfile.TemporaryDirectory() as d:
            fac = Path(d) / "factory"
            (fac / "my").mkdir(parents=True)
            for f in ("gh-env.sh", "ghtoken.py", "sshkey.py"):
                (fac / f).write_text((FACTORY / f).read_text())
            (fac / "my" / "floors.json").write_text(json.dumps({"floors": floors}))
            bin_ = Path(d) / "bin"
            bin_.mkdir()
            sec = bin_ / "security"  # a fake keychain: the service name is the token
            sec.write_text('#!/bin/sh\nfor a; do last=$a; done\necho "tok-$last"\n')
            sec.chmod(0o755)
            env = {"PATH": f"{bin_}:{os.environ['PATH']}", "HOME": d}
            if inherited:
                env.update(GH_TOKEN="human", GITHUB_TOKEN="human", GITLAB_TOKEN="human", GITLAB_ACCESS_TOKEN="human", GLAB_TOKEN="human",
                           GH_CONFIG_DIR="/real", GLAB_CONFIG_DIR="/real")
            out = subprocess.run(["sh", str(fac / "gh-env.sh"), name, "env"], capture_output=True, text=True, env=env, timeout=60)
            got = dict(line.split("=", 1) for line in out.stdout.splitlines() if "=" in line)
            got["_ghdir"] = str(sorted(os.listdir(got["GH_CONFIG_DIR"])))
            return got, fac

    def test_floor_with_no_token_has_no_access(self):
        got, fac = self.run_wrapper("a", [{"id": "a"}])
        self.assertEqual(got["GH_CONFIG_DIR"], str(fac / "state" / "a" / "no-gh"))
        self.assertEqual(got["GLAB_CONFIG_DIR"], str(fac / "state" / "a" / "no-glab"))
        self.assertEqual(got["_ghdir"], "[]")
        for var in ("GH_TOKEN", "GITHUB_TOKEN", "GITLAB_TOKEN", "GITLAB_ACCESS_TOKEN", "GLAB_TOKEN"):
            self.assertNotIn(var, got)

    def test_floor_with_tokens_gets_only_its_own(self):
        got, _ = self.run_wrapper("a", [{"id": "a", "gh_token": "keychain:gh-a", "glab_token": "keychain:herdr-glab-a"}])
        self.assertEqual(got["GH_TOKEN"], "tok-gh-a")
        self.assertEqual(got["GITLAB_TOKEN"], "tok-herdr-glab-a")
        for var in ("GITHUB_TOKEN", "GITLAB_ACCESS_TOKEN", "GLAB_TOKEN"):
            self.assertNotIn(var, got)

    def test_factory_agents_have_no_access(self):
        for agent in ("building-manager", "front-desk", "building-care"):
            with self.subTest(agent=agent):
                got, fac = self.run_wrapper(agent, [{"id": "a", "gh_token": "keychain:x"}])
                self.assertEqual(got["GH_CONFIG_DIR"], str(fac / "state" / agent / "no-gh"))
                self.assertNotIn("GH_TOKEN", got)
                self.assertNotIn("GITLAB_TOKEN", got)


class EveryStartGoesThroughTheWrapper(unittest.TestCase):
    def test_start_scripts(self):
        for script in sorted(FACTORY.glob("start-*.sh")):
            text = script.read_text()
            if "claude " not in text and " claude\n" not in text:
                continue
            with self.subTest(script=script.name):
                self.assertIn("gh-env.sh", text)


class Health(unittest.TestCase):
    def test_agent_not_started_through_the_wrapper(self):
        terminals = [{"name": "a-dev", "argv": ["sh", "/x/gh-env.sh", "a", "claude", "--name", "a-dev"]},
                     {"name": "b-dev", "argv": ["claude", "--name", "b-dev"]},
                     {"name": "factory-timer", "argv": ["python3", "-u", "timer.py"]}]
        self.assertEqual(health.unwrapped(terminals), ["b-dev: not started through gh-env.sh, so it may use the human's gh or glab login"])

    def test_floor_with_no_token(self):
        floors = [{"id": "a", "path": "/x", "gh_token": "keychain:k"}, {"id": "b", "path": "/y"},
                  {"id": "c", "path": "/z", "glab_token": "keychain:g"}, {"id": "d"}, {"id": "e", "path": "/w"}]
        forge = {"a": "github", "b": "gitlab", "c": "gitlab", "e": "github"}
        got = health.no_token(floors, lambda f: forge[f["id"]])
        self.assertEqual([line.split(":")[0] for line in got], ["b", "e"])
        self.assertIn("glab_token", got[0])
        self.assertIn("gh_token", got[1])
        self.assertIn("no access", got[0])


if __name__ == "__main__":
    unittest.main()
