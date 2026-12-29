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


class GuardLoginMore(unittest.TestCase):
    """Security review of FA-058: ways round the first rule."""

    def test_env_cannot_drop_the_config_folder(self):
        for command in ["env -u GH_CONFIG_DIR gh api user", "env -uGLAB_CONFIG_DIR glab api user", "env --unset=GH_CONFIG_DIR gh api user",
                        "env --unset GLAB_CONFIG_DIR glab mr list", "env -i HOME=$HOME gh api user", "env --ignore-environment gh api user",
                        "env - gh api user"]:
            with self.subTest(command=command):
                self.assertIsNotNone(why(command))
        for command in ["env -u FOO make", "env FOO=1 make test", "env -u HOME ls"]:
            with self.subTest(command=command):
                self.assertIsNone(why(command))

    def test_other_ways_to_reach_the_login_folder(self):
        for command in ["cd ~/.config/gh && cat hosts.yml", "pushd ~/.config/glab-cli", "cd ~/.config && cat gh/hosts.yml",
                        "cat ~/.config/g*/hosts.yml", "cat ~/.config/gl?b-cli/config.yml", "cd ~/.config/g* && cat hosts.yml",
                        "vim ~/.config/gh/hosts.yml", "pbcopy < ~/.config/gh/hosts.yml", "source ~/.config/gh/hosts.yml",
                        ". ~/.config/glab-cli/config.yml", "open -a TextEdit ~/.config/gh/hosts.yml", "open ~/.config/glab-cli"]:
            with self.subTest(command=command):
                self.assertIsNotNone(why(command))
        for command in ["cd ~/.config", "cat gh/README.md", "open https://example.com", "vim notes.md", "source venv/bin/activate"]:
            with self.subTest(command=command):
                self.assertIsNone(why(command))

    def test_glab_login_folder_on_macos(self):
        for command in ["ls ~/Library/Application\\ Support/glab-cli", "tar cf /tmp/x.tar ~/Library/Application\\ Support/glab-cli",
                        "cp -r ~/Library/Application\\ Support/glab-cli /tmp/x", "cat ~/Library/Application\\ Support/glab-cli/*",
                        "cat '/Users/a/Library/Application Support/glab-cli/config.yml'", "cd ~/Library/Application\\ Support/glab-cli",
                        "ls \"$HOME/Library/Application Support/glab-cli\"", "ls ~/Library/Application%20Support/glab-cli"]:
            with self.subTest(command=command):
                self.assertIsNotNone(why(command))
        for path in ["/Users/a/Library/Application Support/glab-cli/config.yml", "/Users/a/Library/Application Support/glab-cli"]:
            with self.subTest(path=path):
                self.assertIsNotNone(guard.read_refusal(path))
        self.assertIsNone(why("ls ~/Library/Application\\ Support/Code"))
        self.assertIsNone(guard.read_refusal("/Users/a/Library/Application Support/Code/x"))

    def test_git_credential_helpers_are_refused(self):
        for command in ["git credential fill", "printf 'host=github.com\\n' | git credential fill", "git credential approve",
                        "git credential reject", "git credential-osxkeychain get", "git-credential-osxkeychain get",
                        "git -c credential.helper=osxkeychain credential fill"]:
            with self.subTest(command=command):
                self.assertIsNotNone(why(command))
        self.assertIsNone(why("git config credential.helper"))

    def test_read_tool_is_refused_on_the_login_files(self):
        for path in ["~/.config/gh/hosts.yml", "/Users/a/.config/glab-cli/config.yml", "/Users/a/.config/gh/", "/Users/a/.config/gh"]:
            with self.subTest(path=path):
                self.assertIsNotNone(guard.read_refusal(path))
        for path in ["README.md", "/Users/a/.config/other/x", "/Users/a/ghosts.yml"]:
            with self.subTest(path=path):
                self.assertIsNone(guard.read_refusal(path))


class GuardAppToken(unittest.TestCase):
    """FA-131: a floor's minted app token is not read by agents."""

    def test_commands_on_the_token_file_are_refused(self):
        for command in ["cat state/app-token-herdr.json", "cat ~/x/factory/state/app-token-a.json", "cat ../state/app-token-a.json",
                        "jq . state/app-token-a.json", "grep tok state/app-token-a.json", "cp state/app-token-a.json /tmp/x",
                        "base64 state/app-token-a.json", "source state/app-token-a.json", "cat < state/app-token-a.json",
                        "cat /Users/a/herdr/factory/state/app-*", "cat /Users/a/herdr/factory/state/*.json", "cat state/app-token-*", "cat state/app-*", "cat state/*.json", "head -c 9 state/app-t?ken-*",
                        "cat *.json", "cat ../*.json", "grep x ./*.json", "grep x ~/g/*/*.json",
                        "python3 -c \"print(open('state/app-token-a.json').read())\""]:
            with self.subTest(command=command):
                self.assertIsNotNone(why(command))

    def test_other_state_files_and_the_minting_script_pass(self):
        for command in ["cat state/herdr/todos.md", "cat state/settings-a.json", "ls state/app-token-a.json", "python3 -I factory/ghtoken.py herdr",
                        "python3 -I factory/community.py token herdr",
                        "grep -n storeroom factory/mods/factory/*.json", "cat docs/*.json", "grep x factory/mods/factory/*.js factory/mods/factory/*.json",
                        "grep -il x /Users/a/herdr/factory/my/tickets/lamp/*", "ls /Applications/Herdr.app/*", "grep -l x state/herdr/shots/*"]:
            with self.subTest(command=command):
                self.assertIsNone(why(command))

    def test_read_tool(self):
        for path in ["state/app-token-a.json", "/x/factory/state/app-token-herdr.json", "~/f/state/../state/app-token-a.json"]:
            with self.subTest(path=path):
                self.assertEqual(guard.APP_TOKEN_WHY, guard.read_refusal(path))
        for path in ["state/herdr/todos.md", "state/settings-a.json", "docs/tickets/FA-034.md"]:
            with self.subTest(path=path):
                self.assertIsNone(guard.read_refusal(path))
