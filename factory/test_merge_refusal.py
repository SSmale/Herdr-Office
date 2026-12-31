"""FA-144 criterion 4 and 5: a refused merge says why, and the brief's real-setup steps run."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WRAPPER = ROOT / "demo" / "nodes-demo" / "scripts" / "tea-wrapper.sh"


class RefusedMerge(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        bin_ = self.tmp / ".local" / "bin"
        bin_.mkdir(parents=True)
        shutil.copy(WRAPPER, bin_ / "tea")
        (bin_ / "tea").chmod(0o755)
        (bin_ / "tea.bin").write_text('#!/bin/sh\nexit "${TEA_EXIT:-1}"\n')
        (bin_ / "tea.bin").chmod(0o755)
        factory = self.tmp / "factory-src" / "factory"
        (factory / "my").mkdir(parents=True)
        shutil.copy(ROOT / "factory" / "gitea_roles.py", factory)
        self.floors = factory / "my" / "floors.json"
        self.floor({})

    def floor(self, extra):
        self.floors.write_text(json.dumps({"floors": [{"id": "alpha", **extra}]}))

    def tea(self, role, *args, **env):
        if role:
            d = self.tmp / ".gitea-roles" / role
            d.mkdir(parents=True, exist_ok=True)
            (d / "account").write_text(f"alpha-{role}")
        full = {**os.environ, "HOME": str(self.tmp), "AGENT_ROLE": role, **env}
        return subprocess.run([str(self.tmp / ".local" / "bin" / "tea"), *args], env=full, capture_output=True, text=True, timeout=60)

    def test_the_human_gate_is_named(self):
        for role in ("manager", "ba", "dev", "qa"):
            done = self.tea(role, "pulls", "merge", "1")
            self.assertEqual(done.returncode, 1, role)
            self.assertIn("the human gate is on: only the human merges", done.stderr, role)
            self.assertIn(f"alpha-{role}", done.stderr)

    def test_gate_off_names_the_role_that_may_not_merge(self):
        self.floor({"human_gate": False})
        self.assertIn("alpha-dev may not merge: only the manager", self.tea("dev", "pr", "m", "1").stderr)
        self.assertIn("merge whitelist", self.tea("manager", "pulls", "merge", "1").stderr)

    def test_nothing_is_added_to_a_merge_that_worked_or_to_another_command(self):
        self.assertEqual(self.tea("dev", "pulls", "merge", "1", TEA_EXIT="0").stderr, "")
        self.assertEqual(self.tea("dev", "pulls", "create").stderr, "")
        self.assertEqual(self.tea("", "pulls", "merge", "1").stderr, "")


class BriefSteps(unittest.TestCase):
    def section(self):
        text = (ROOT / "docs" / "gitea-floor-brief.md").read_text()
        return text.split("\n## Real setup, step by step\n", 1)[1].split("\n## ", 1)[0]

    def test_the_steps_are_numbered_and_cover_every_setting(self):
        s = self.section()
        self.assertEqual(re.findall(r"^### (\d+)\. ", s, re.M), [str(n) for n in range(1, 9)])
        for word in ("ALLOW_FORK_WITHOUT_MAXIMUM_LIMIT", "max_repo_creation", "allow_create_organization", "can_create_org_repo",
                     "/members/", "branch_protections", "merge_whitelist_usernames", "generate-access-token"):
            self.assertIn(word, s)

    def test_the_commands_run(self):
        with tempfile.TemporaryDirectory() as d:
            for name, body in (("curl", 'echo "$*" >> "$LOG"\necho \'{"data":[{"id":7}]}\'\n'), ("gitea", 'echo "gitea $*" >> "$LOG"\necho tok\n')):
                Path(d, name).write_text("#!/bin/sh\n" + body)
                Path(d, name).chmod(0o755)
            code = "\n".join(re.findall(r"^```sh\n(.*?)^```", self.section(), re.M | re.S))
            done = subprocess.run(["sh", "-euc", code], cwd=d, capture_output=True, text=True, timeout=60,
                                  env={**os.environ, "PATH": f"{d}:{os.environ['PATH']}", "LOG": f"{d}/log"})
            self.assertEqual(done.returncode, 0, done.stderr)
            log = Path(d, "log").read_text()
            self.assertIn("/teams/7/members/myfloor-manager", log)


if __name__ == "__main__":
    unittest.main()
