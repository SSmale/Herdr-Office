import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = {
    "factory/roles/business-analyst.md": ["The ask", "two ideas", "not found"],
    "factory/roles/dev.md": ["The ask", "factory/check.sh", "never `blocked` for a push"],
    "factory/roles/qa.md": ["The ask", "## Checked", "shot"],
    "factory/roles/manager.md": ["factory/check.sh", "claim in the PR text", "unblocked: <what>", "never tells the dev to push"],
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


if __name__ == "__main__":
    unittest.main()
