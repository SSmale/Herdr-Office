import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import nodefiles

FACTORY = Path(__file__).resolve().parent


class TheList(unittest.TestCase):
    """A node holding only the listed files: whatever a start, a hook or the building runs there must find all it uses."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.node = self.root / "node" / "factory"
        self.names = nodefiles.code(FACTORY)
        for name in self.names:
            (self.node / name).parent.mkdir(parents=True, exist_ok=True)
            (self.node / name).write_text(nodefiles.text_for(FACTORY, name, str(self.node)))
        (self.node / "my").mkdir()
        self.project, self.home = self.root / "project", self.root / "home"
        floor = {"id": "alpha", "path": str(self.project), "local": True, "roles": ["BA", "DEV", "QA"]}
        (self.node / "my" / "floors.json").write_text(json.dumps({"floors": [floor]}))
        shutil.copy(FACTORY / "examples" / "budget.json", self.node / "my" / "budget.json")
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.project)], check=True)
        subprocess.run(["git", "-C", str(self.project), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x",
                        "--allow-empty"], check=True)
        (self.home / ".local" / "bin").mkdir(parents=True)
        hc = self.home / ".local" / "bin" / "hc"
        hc.write_text('#!/bin/sh\n[ "$1" != get ]\n')
        hc.chmod(0o755)
        self.env = {k: v for k, v in os.environ.items() if k != "HC_TERMINAL_ID"}
        self.env["HOME"] = str(self.home)

    def run_there(self, argv, given=""):
        return subprocess.run(argv, input=given, capture_output=True, text=True, env=self.env, cwd=self.root, timeout=60)

    def assert_nothing_absent(self, done, what):
        for sign in ("ImportError", "ModuleNotFoundError", "FileNotFoundError", "No such file", "can't open file"):
            self.assertNotIn(sign, done.stderr, what)

    def test_the_named_files_are_listed(self):
        for name in ("start-floor.sh", "gateway-env.sh", "gh-env.sh", "sshkey.py", "models.json", "chat.py", "report.py",
                     "guard.py", "permit.py", "claude-hooks.json", "limits.py", "note.sh", "on-stop.sh", "promptlog.py",
                     "stop-check.py", "tokens.py", "signoff.py", "replies.py", "roles/_floor-rules.md", "roles/dev.md"):
            self.assertIn(name, self.names)
        self.assertFalse([n for n in self.names if n.startswith(("my/", "test_", "state/"))])

    def test_every_sibling_import_is_listed(self):
        for name in [n for n in self.names if n.endswith(".py")]:
            for node in ast.walk(ast.parse((FACTORY / name).read_text())):
                modules = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module] if isinstance(node, ast.ImportFrom) and node.module else []
                for module in modules:
                    if (FACTORY / f"{module}.py").is_file():
                        self.assertIn(f"{module}.py", self.names, f"{name} imports it")

    def test_a_start_finds_everything(self):
        for args in (["--print"], ["--only=dev"]):
            done = self.run_there(["sh", str(self.node / "start-floor.sh"), "alpha", *args])
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assert_nothing_absent(done, args)

    def test_every_hook_the_report_and_the_chat_run(self):
        hooks = json.loads((self.node / "claude-hooks.json").read_text())
        commands = [h["command"] for groups in hooks["hooks"].values() for group in groups for h in group["hooks"]]
        commands.append(hooks["statusLine"]["command"])
        for command in commands:
            # stderr is what shows an absent file, so the "never mind" endings come off
            command = command.replace(">/dev/null 2>&1 || true", ">/dev/null")
            self.assert_nothing_absent(self.run_there(["sh", "-c", command], "{}"), command)
        for argv in (["report.py", "--help"], ["chat.py", "json", "alpha-ba"]):
            self.assert_nothing_absent(self.run_there([sys.executable, "-I", str(self.node / argv[0]), *argv[1:]]), argv)


if __name__ == "__main__":
    unittest.main()
