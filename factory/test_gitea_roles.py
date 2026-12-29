import os
import stat
import tempfile
import unittest
from pathlib import Path

import gitea_roles as g
import merge_rules as m


class Names(unittest.TestCase):
    def test_account_per_floor_and_role(self):
        self.assertEqual(g.username("Alpha", "DEV"), "alpha-dev")
        self.assertEqual(g.username("alpha", "security"), "alpha-sec")

    def test_bad_names_refused(self):
        for floor, role in (("a b", "dev"), ("alpha", "root"), ("", "dev"), ("alpha/../x", "dev")):
            with self.assertRaises(ValueError):
                g.username(floor, role)


class Rights(unittest.TestCase):
    def test_only_manager_may_create_repo(self):
        self.assertIn("write:organization", g.scopes("manager"))
        for r in g.ROLES:
            if r != "manager":
                self.assertNotIn("write:organization", g.scopes(r))
                self.assertFalse(g.allowed("alpha", r, "create-repo", "factory/other"))
        self.assertTrue(g.allowed("alpha", "manager", "create-repo", "factory/alpha"))
        self.assertFalse(g.allowed("alpha", "manager", "create-repo", "factory/beta"))

    def test_outside_own_repo_refused(self):
        self.assertTrue(g.allowed("alpha", "dev", "push", "factory/alpha"))
        self.assertFalse(g.allowed("alpha", "dev", "push", "factory/beta"))
        self.assertFalse(g.allowed("alpha", "qa", "push", "factory/alpha"))  # qa reads and reviews only

    def test_collaborator_permission(self):
        self.assertEqual(g.permission("dev"), "write")
        self.assertEqual(g.permission("qa"), "read")


class Merge(unittest.TestCase):
    def test_human_gate_on_nobody_else_merges(self):
        for r in g.ROLES:
            ok, why = g.may_merge({}, "alpha", r)
            self.assertFalse(ok)
            self.assertIn("human", why)

    def test_gate_off_only_merger(self):
        f = {"human_gate": False}
        self.assertTrue(g.may_merge(f, "alpha", "manager")[0])
        ok, why = g.may_merge(f, "alpha", "dev")
        self.assertFalse(ok)
        self.assertIn("manager", why)


class Fallback(unittest.TestCase):
    def test_role_without_account_uses_bot_and_says_so(self):
        acct = g.account("alpha", "dev", {"alpha-qa"}, "bot")
        self.assertEqual(acct, ("bot", "alpha-dev has no account yet: acting as the floor's bot"))
        self.assertEqual(g.account("alpha", "qa", {"alpha-qa"}, "bot"), ("alpha-qa", ""))


class Tokens(unittest.TestCase):
    def test_token_file_root_only_and_agent_cannot_read(self):
        with tempfile.TemporaryDirectory() as d:
            p = g.write_token(d, "alpha", "dev", "secret")
            self.assertEqual(stat.S_IMODE(os.stat(p).st_mode), 0o600)
            self.assertFalse(g.agent_may_read(p, "/home/herdr/work/alpha"))
            self.assertTrue(g.agent_may_read("/home/herdr/work/alpha/x", "/home/herdr/work/alpha"))

    def test_token_dir_refuses_agent_paths(self):
        self.assertFalse(g.agent_may_read("/etc/herdr-tokens/alpha-dev", "/home/herdr/work/alpha"))


class Approvals(unittest.TestCase):
    def test_role_account_review_counts_as_role(self):
        revs = [{"state": "APPROVED", "user": {"login": "alpha-qa"}}, {"state": "APPROVED", "user": {"login": "root"}}]
        self.assertEqual(m.approvals_from(revs, [], {"bot"}, {"root"}, role_accounts={"alpha-qa": "QA"}), ["HUMAN", "QA"])

    def test_role_account_stale_or_other_does_not(self):
        revs = [{"state": "APPROVED", "user": {"login": "alpha-qa"}, "stale": True},
                {"state": "APPROVED", "user": {"login": "alpha-dev"}}]
        self.assertEqual(m.approvals_from(revs, [], {"bot"}, {"root"}, role_accounts={"alpha-qa": "QA"}), [])


class Issue(unittest.TestCase):
    def test_assignee_is_role_account(self):
        self.assertEqual(g.assignee_payload("alpha", "dev"), {"assignees": ["alpha-dev"]})


if __name__ == "__main__":
    unittest.main()


class NodeScriptsTest(unittest.TestCase):  # FA-144: each agent acts as its own account on the node
    NODE = Path(__file__).resolve().parent.parent / "demo/nodes-demo/docker/node"

    def test_agent_git_uses_the_role_token_with_bot_fallback(self):
        s = (self.NODE / "agent-git").read_text()
        self.assertIn('$floor-$AGENT_ROLE', s)
        self.assertIn("acting as the floor's bot", s)
        self.assertNotIn("auth write", s)
        self.assertNotIn("cat $T/write)\" | curl", s)

    def test_role_comes_from_the_terminal_and_survives_sudo(self):
        self.assertIn("AGENT_ROLE=$r", (self.NODE / "entrypoint.sh").read_text())
        self.assertIn('env_keep += "AGENT_ROLE"', (self.NODE / "Dockerfile").read_text())

    def test_role_token_files_stay_root_only(self):
        s = (self.NODE / "entrypoint.sh").read_text()
        self.assertIn("chmod 600 /etc/herdr-tokens/$k", s)
