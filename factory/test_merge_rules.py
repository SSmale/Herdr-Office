import unittest

import merge_rules as m


class FromGitea(unittest.TestCase):
    def test_human_review_and_bot_comment(self):
        revs = [{"state": "APPROVED", "user": {"login": "root"}}]
        coms = [{"user": {"login": "bot"}, "body": "[agent] ok\napproved-by: qa"}]
        self.assertEqual(m.approvals_from(revs, coms, {"bot"}, {"root"}), ["HUMAN", "QA"])

    def test_others_are_advice(self):
        revs = [{"state": "APPROVED", "user": {"login": "dev"}}, {"state": "APPROVED", "user": {"login": "root"}, "stale": True}]
        coms = [{"user": {"login": "root"}, "body": "approved-by: QA"}]
        self.assertEqual(m.approvals_from(revs, coms, {"bot"}, {"root"}), [])

    def test_ci(self):
        self.assertEqual(m.ci_state([]), "none")
        self.assertEqual(m.ci_state([{"state": "success"}, {"state": "failure"}]), "red")
        self.assertEqual(m.ci_state([{"state": "success"}, {"state": "pending"}]), "pending")
        self.assertEqual(m.ci_state([{"state": "success"}]), "green")

    def test_protection_cannot_tell(self):
        self.assertIsNone(m.protection_known({"message": "not found"}))
        self.assertTrue(m.protection_known({"branch_name": "main", "enable_push": False}))


class Rules(unittest.TestCase):
    def test_default_floor_needs_human(self):
        self.assertEqual(m.missing({}, "fix", {"QA"}, "green"), ["the human's approval"])

    def test_all_present(self):
        self.assertEqual(m.missing({}, "fix", {"HUMAN", "QA"}, "green"), [])

    def test_red_ci_and_pending(self):
        self.assertEqual(m.missing({}, "fix", {"HUMAN", "QA"}, "red"), ["CI is red"])
        self.assertEqual(m.missing({}, "fix", {"HUMAN", "QA"}, "pending"), ["CI has not finished"])

    def test_no_ci_is_fine(self):
        self.assertEqual(m.missing({}, "fix", {"HUMAN", "QA"}, "none"), [])

    def test_missing_agent_by_category(self):
        self.assertEqual(m.missing({}, "ui", {"HUMAN", "QA"}, "green"), ["approval from UX"])
        self.assertEqual(m.missing({}, "safety", {"HUMAN"}, "green"), ["approval from SEC"])

    def test_unknown_category_uses_default(self):
        self.assertEqual(m.missing({}, "flow", {"HUMAN"}, "green"), ["approval from QA"])

    def test_floor_overrides_roles(self):
        floor = {"merge_roles": {"fix": ["qa", "sec"]}}
        self.assertEqual(m.missing(floor, "fix", {"HUMAN", "QA"}, "green"), ["approval from SEC"])

    def test_human_gate_off_keeps_other_rules(self):
        floor = {"human_gate": False}
        self.assertEqual(m.missing(floor, "fix", set(), "red"), ["approval from QA", "CI is red"])
        self.assertEqual(m.missing(floor, "fix", {"QA"}, "green"), [])
        self.assertTrue(m.no_human_gate(floor))

    def test_gate_only_off_for_exactly_false(self):
        for v in (None, 0, "false", "no"):
            self.assertFalse(m.no_human_gate({"human_gate": v}))
        self.assertFalse(m.no_human_gate({}))

    def test_reason_text(self):
        self.assertEqual(m.reason([]), "ok: every approval and check is in")
        self.assertEqual(m.reason(["CI is red", "approval from QA"]), "not merged, missing: CI is red; approval from QA")

    def test_cli(self):
        self.assertEqual(m.run_check({}, ["fix", "--approved", "qa,human", "--ci", "green"])[0], 0)
        code, text = m.run_check({}, ["fix", "--approved", "qa", "--ci", "green"])
        self.assertEqual((code, text), (1, "not merged, missing: the human's approval"))
        self.assertEqual(m.run_check({}, ["fix", "--ci", "bogus"])[0], 2)


if __name__ == "__main__":
    unittest.main()
