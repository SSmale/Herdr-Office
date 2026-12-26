"""The permissions report (FA-137): read from fixture files, nothing secret in it."""
import json
import tempfile
import unittest
from pathlib import Path

import permissions

GUARD = '''
def refusal(c):
    why = None
    if x:
        why = "nobody deploys: production needs the human's approval"
    elif y:
        why = "only the tester signs a merge request off"
    return "agents do not change the factory's rules or records"
'''
START = '''
  [ "$role" != MGR ] || [ "$push" != branches ] || set -- "$@" --allowedTools "Bash(git push --atomic origin:*)"
  [ "$role" != MGR ] || set -- "$@" --add-dir "$(dirname "$factory")" --disallowedTools "Read($(dirname "$factory")/private/**)"
  set -- claude --strict-mcp-config
'''
HOOKS = {"hooks": {"PreToolUse": [{"matcher": "Bash|Monitor", "hooks": [{"command": 'python3 -I "__REPO__/factory/guard.py"'}]},
                                  {"matcher": "Write|Edit|NotebookEdit", "hooks": [{"command": 'python3 -I "__REPO__/factory/guard.py"'}]},
                                  {"matcher": "Agent|Task", "hooks": [{"command": 'python3 -I "__REPO__/factory/guard.py"'}]}],
                  "Stop": [{"hooks": [{"command": 'sh "__REPO__/factory/on-stop.sh"'}]}]}}
FLOORS = {"floors": [{"id": "a", "path": "/Users/someone/proj", "push": "branches", "gh_token": "ghp_" + "x" * 30,
                      "brief": "private/secret-brief.md", "roles": ["BA", "DEV", "QA"]},
                     {"id": "b", "push": False, "merge": True, "roles": ["DEV"]}]}
BUDGET = {"opus_daily_tokens": 5, "week": {"max": 90}, "paces": {"manual": {"five_hour_max": 70}},
          "floors": {"a": {"pace": "manual", "weight": 2}}}


def tree(**over):
    root = Path(tempfile.mkdtemp())
    (root / "factory" / "examples").mkdir(parents=True)
    files = {"guard.py": GUARD, "start-floor.sh": START, "permit.py": "LASTS = 24 * 3600\n",
             "claude-hooks.json": json.dumps(HOOKS), "examples/claude-hooks.json": json.dumps(HOOKS),
             "my/floors.json": json.dumps(FLOORS), "my/budget.json": json.dumps(BUDGET)}
    files.update(over)
    for name, text in files.items():
        if text is None:
            continue
        (root / "factory" / name).parent.mkdir(parents=True, exist_ok=True)
        (root / "factory" / name).write_text(text)
    return root / "factory"


class Report(unittest.TestCase):
    def test_roles_and_columns(self):
        data = permissions.build(tree())
        a = next(f for f in data["floors"] if f["id"] == "a")
        self.assertEqual([r["role"] for r in a["roles"]], ["manager", "ba", "dev", "qa"])
        mgr, dev = a["roles"][0], a["roles"][2]
        self.assertIn("Bash(git push --atomic origin:*)", mgr["allowed"])
        self.assertNotIn("Bash(git push --atomic origin:*)", dev["allowed"])
        self.assertIn("none (--strict-mcp-config)", dev["mcp"])
        self.assertTrue(any("deploys" in r for r in dev["refused"]))
        self.assertTrue(any("tester" in r for r in a["roles"][3]["refused"]))
        self.assertFalse(any("tester" in r for r in dev["refused"]))
        self.assertTrue(mgr["permit"].startswith("any command the guard refuses"))
        self.assertEqual(dev["permit"], "none")
        self.assertIn("guard", dev["hooks"])
        self.assertIn("five_hour_max 70", mgr["budget"])

    def test_floor_rules(self):
        data = permissions.build(tree())
        rules = {f["id"]: f for f in data["rules"]}
        self.assertEqual(rules["a"]["push"], "branches")
        self.assertEqual(rules["b"]["push"], "nobody")
        self.assertEqual(rules["b"]["merge"], "manager")

    def test_missing_settings_is_a_finding(self):
        data = permissions.build(tree(**{"claude-hooks.json": None}))
        self.assertTrue(any("claude-hooks.json" in f and "missing" in f for f in data["findings"]))

    def test_hook_not_installed(self):
        bad = json.loads(json.dumps(HOOKS))
        bad["hooks"]["PreToolUse"].pop(0)
        data = permissions.build(tree(**{"claude-hooks.json": json.dumps(bad)}))
        self.assertTrue(any("Bash|Monitor" in f for f in data["findings"]))

    def test_stale_agent_settings(self):
        t = tree()
        (t / "state").mkdir()
        (t / "state" / "settings-a-dev.json").write_text(json.dumps({"hooks": {}}))
        self.assertTrue(any("settings-a-dev.json" in f for f in permissions.build(t)["findings"]))

    def test_guard_rule_gone(self):
        data = permissions.build(tree(**{"guard.py": "x = 1\n"}))
        self.assertTrue(any("guard.py" in f and "tester" in f for f in data["findings"]))

    def test_nothing_secret(self):
        text = permissions.render(permissions.build(tree()))
        for bad in ("ghp_", "private/secret", "/Users/someone", "gh_token", "brief"):
            self.assertNotIn(bad, text)
        self.assertTrue(text.splitlines()[0].startswith("Made from the files on disk now"))


if __name__ == "__main__":
    unittest.main()
