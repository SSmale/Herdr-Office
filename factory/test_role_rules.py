import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = {
    "factory/roles/business-analyst.md": ["The ask", "two ideas", "not found"],
    "factory/roles/dev.md": ["The ask", "factory/check.sh", "never `blocked` for a push"],
    "factory/roles/qa.md": ["The ask", "## Checked", "shot"],
    "factory/roles/manager.md": ["factory/check.sh", "claim in the PR text", "unblocked: <what>", "never tells the dev to push", "one permit question and nothing else"],
    "factory/roles/codex-reviewer.md": ["claim in the PR text"],
    "factory/roles/_floor-rules.md": ["not found", "`source:`"],
    "factory/roles/_tickets.md": ["The ask", "Done when"],
    "factory/roles/_merge-prs.md": ["factory/check.sh"],
    "factory/roles/_local-merge.md": ["factory/check.sh"],
    "factory/roles/_tested-merge.md": ["factory/check.sh"],
    "docs/tickets/README.md": ["The ask", "Done when"],
}


class RoleRules(unittest.TestCase):  # FA-117
    def test_each_role_file_keeps_its_rule(self):
        for f, words in RULES.items():
            text = (ROOT / f).read_text()
            for w in words:
                self.assertIn(w, text, f"{f} lost: {w}")

    def test_roles_name_the_conventions_check(self):  # FA-174
        for r in ("dev", "ux-designer", "manager"):
            self.assertIn("conventions.py check", (ROOT / f"factory/roles/{r}.md").read_text(), r)
        m = (ROOT / "factory/roles/manager.md").read_text()
        self.assertIn("check <floor> --pr <n>", m)
        self.assertIn("conventions.py sweep", m)
        cm = (ROOT / "factory/roles/community-manager.md").read_text()
        self.assertIn("conventions.py draft", cm)
        self.assertIn("sweep <floor> --commands", cm)

    def test_manager_merge_is_one_permit_question(self):  # FA-052
        text = (ROOT / "factory/roles/manager.md").read_text()
        self.assertIn("never also raise a `--todo`", text)
        self.assertIn("never also raise", text.split("## Asking to run a blocked command once")[1].split("\n## ")[0])


if __name__ == "__main__":
    unittest.main()
