import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import update


def sh(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True)


def commit(cwd, name, text, version=None, message="c"):
    (Path(cwd) / name).parent.mkdir(parents=True, exist_ok=True)
    (Path(cwd) / name).write_text(text)
    if version:
        (Path(cwd) / "VERSION").write_text(version + "\n")
        (Path(cwd) / "CHANGELOG.md").write_text(f"# Changelog\n\n## {version} (d)\n\n- {message}\n\n## 0.1.0 (d)\n\n- first\n")
    sh(cwd, "add", "-A")
    sh(cwd, "commit", "-qm", message)


class Repos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.up, self.me = base / "up", base / "me"
        self.up.mkdir()
        sh(self.up, "init", "-q", "-b", "main")
        commit(self.up, "a.txt", "1", "0.1.0", "first")
        subprocess.run(["git", "clone", "-q", str(self.up), str(self.me)], check=True)
        sh(self.me, "remote", "rename", "origin", "upstream")
        sh(self.me, "checkout", "-q", "-b", "mine")

    def tearDown(self):
        self.tmp.cleanup()

    def head(self):
        return subprocess.run(["git", "-C", str(self.me), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()

    def branches(self):
        return subprocess.run(["git", "-C", str(self.me), "branch"], capture_output=True, text=True).stdout


class Modes(unittest.TestCase):
    def test_off_without_file_or_with_unknown_word_empty_file_is_ask(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.assertEqual(update.mode(d), "off")
            (d / "my").mkdir()
            f = d / "my" / "auto-update"
            f.write_text("")
            self.assertEqual(update.mode(d), "ask")
            for word in update.MODES:
                f.write_text(word + "\n")
                self.assertEqual(update.mode(d), word)
            f.write_text("sometimes")
            self.assertEqual(update.mode(d), "off")

    def test_due_after_the_interval(self):
        self.assertTrue(update.due({}, 10**9, 24))
        self.assertFalse(update.due({"checked": 100}, 100 + 3600, 24))
        self.assertTrue(update.due({"checked": 100}, 100 + 24 * 3600, 24))

    def test_only_idle_agents_started_before_the_update_are_stale(self):
        agents = {"a-dev": (10, "idle"), "a-qa": (10, "working"), "a-new": (60, "idle"), "b-x": (10, "blocked"), "c-y": (10, "done")}
        self.assertEqual(update.stale(agents, 50), ["a-dev", "c-y"])

    def test_floor_of_needs_the_dash(self):
        self.assertEqual(update.floor_of("lamp-dev", ["lamp", "lam"]), "lamp")
        self.assertIsNone(update.floor_of("lamps", ["lamp"]))

    def test_guarded_files_and_changelog_window(self):
        self.assertEqual(update.guarded(["factory/guard.py", "docs/a.md", "factory/permit.py"]), ["factory/guard.py", "factory/permit.py"])
        text = "# Changelog\n\n## 0.3.0 (d)\n- c\n\n## 0.2.0 (d)\n- b\n\n## 0.1.0 (d)\n- a\n"
        out = update.changelog_between(text, "0.1.0", "0.3.0")
        self.assertIn("0.3.0", out)
        self.assertIn("0.2.0", out)
        self.assertNotIn("0.1.0", out)

    def test_skipped_version_is_not_offered_until_a_newer_one(self):
        state = {"available": {"version": "0.2.0"}}
        self.assertTrue(update.offered(state))
        state = update.skip(state)
        self.assertIsNone(update.offered(state))
        state["available"] = {"version": "0.3.0"}
        self.assertTrue(update.offered(state))

    def test_auto_waits_for_guard_changes_and_for_the_human(self):
        self.assertTrue(update.may_auto({"guard": []}, False))
        self.assertFalse(update.may_auto({"guard": ["factory/guard.py"]}, False))
        self.assertFalse(update.may_auto({"guard": []}, True))
        self.assertFalse(update.may_auto(None, False))


class Check(Repos):
    def test_no_upstream_does_nothing(self):
        sh(self.me, "remote", "remove", "upstream")
        self.assertEqual(update.check(self.me, {}), {})

    def test_up_to_date_has_nothing_available(self):
        self.assertNotIn("available", update.check(self.me, {"available": {"version": "x"}}))

    def test_news_is_told_with_changelog_and_guard_files_and_changes_nothing(self):
        commit(self.up, "factory/guard.py", "x", "0.2.0", "new rule")
        before = self.head()
        state = update.check(self.me, {})
        self.assertEqual(state["available"]["version"], "0.2.0")
        self.assertIn("new rule", state["available"]["changelog"])
        self.assertEqual(state["available"]["guard"], ["factory/guard.py"])
        self.assertEqual(self.head(), before)


class Apply(Repos):
    def news(self):
        commit(self.up, "b.txt", "2", "0.2.0", "more")
        return update.check(self.me, {})

    def test_applies_after_the_gate_and_keeps_the_previous_commit(self):
        state = self.news()
        before = self.head()
        ran = []
        state, msg = update.apply(state, self.me, lambda r: True, lambda r: ran.append(1))
        self.assertEqual(msg, "updated to 0.2.0")
        self.assertEqual(state["previous"], before)
        self.assertTrue((self.me / "b.txt").exists())
        self.assertEqual(ran, [1])
        self.assertNotIn("update-scratch", self.branches())
        self.assertNotIn("available", state)

    def test_a_failed_gate_leaves_the_branch_as_it_was(self):
        state = self.news()
        before = self.head()
        _, msg = update.apply(state, self.me, lambda r: False, lambda r: None)
        self.assertIn("gate failed", msg)
        self.assertEqual(self.head(), before)
        self.assertFalse((self.me / "b.txt").exists())
        self.assertIn("mine", self.branches())
        self.assertNotIn("update-scratch", self.branches())
        self.assertTrue(update.clean(self.me))

    def test_a_conflict_leaves_the_branch_as_it_was(self):
        commit(self.me, "a.txt", "mine")
        commit(self.up, "a.txt", "theirs", "0.2.0", "clash")
        state = update.check(self.me, {})
        before = self.head()
        _, msg = update.apply(state, self.me, lambda r: True, lambda r: None)
        self.assertIn("conflicts", msg)
        self.assertEqual(self.head(), before)
        self.assertTrue(update.clean(self.me))
        self.assertNotIn("update-scratch", self.branches())

    def test_work_in_progress_blocks_the_update(self):
        state = self.news()
        (self.me / "a.txt").write_text("edited")
        _, msg = update.apply(state, self.me, lambda r: True, lambda r: None)
        self.assertEqual(msg, "the working tree has changes")
        self.assertNotIn("update-scratch", self.branches())

    def test_undo_returns_to_the_previous_commit(self):
        state = self.news()
        before = self.head()
        state, _ = update.apply(state, self.me, lambda r: True, lambda r: None)
        state, msg = update.undo(state, self.me, lambda r: None)
        self.assertEqual(self.head(), before)
        self.assertIn("went back", msg)
        self.assertNotIn("previous", state)
        self.assertEqual(update.undo(state, self.me)[1], "nothing to undo")

    def test_the_merge_is_of_the_checked_commit_not_whatever_upstream_became(self):
        state = self.news()
        commit(self.up, "c.txt", "3", "0.3.0", "newer")
        subprocess.run(["git", "-C", str(self.me), "fetch", "-q", "upstream"], check=True)
        state, msg = update.apply(state, self.me, lambda r: True, lambda r: None)
        self.assertEqual(msg, "updated to 0.2.0")
        self.assertFalse((self.me / "c.txt").exists())

    def test_the_live_tree_is_untouched_while_the_gate_runs(self):
        state = self.news()
        seen = []
        update.apply(state, self.me, lambda r: seen.append((str(r), (self.me / "b.txt").exists())) or True, lambda r: None)
        self.assertNotEqual(seen[0][0], str(self.me))
        self.assertFalse(seen[0][1])
        self.assertEqual(subprocess.run(["git", "-C", str(self.me), "worktree", "list"], capture_output=True, text=True).stdout.count("\n"), 1)

    def test_unattended_apply_refuses_a_guarded_file_found_in_the_real_merge(self):
        commit(self.up, "factory/limits.py", "x", "0.2.0", "limits")
        state = update.check(self.me, {})
        state["available"]["guard"] = []  # a stale or wrong list does not matter: the merge is looked at
        before = self.head()
        state, msg = update.apply(state, self.me, lambda r: True, lambda r: None, click=False)
        self.assertIn("needs a click", msg)
        self.assertEqual(self.head(), before)
        self.assertEqual(state["available"]["guard"], ["factory/limits.py"])
        _, msg = update.apply(state, self.me, lambda r: True, lambda r: None)
        self.assertEqual(msg, "updated to 0.2.0")

    def test_a_failed_setup_goes_back(self):
        state = self.news()
        before = self.head()
        _, msg = update.apply(state, self.me, lambda r: True, lambda r: False)
        self.assertIn("setup failed", msg)
        self.assertEqual(self.head(), before)

    def test_undo_refuses_when_the_branch_has_moved_and_skips_the_version(self):
        state, _ = update.apply(self.news(), self.me, lambda r: True, lambda r: None)
        undone, _ = update.undo(dict(state), self.me, lambda r: None)
        self.assertEqual(undone["skipped"], "0.2.0")
        self.assertIsNone(update.offered({**undone, "available": {"version": "0.2.0"}}))
        commit(self.me, "mine.txt", "x")
        mine = self.head()
        _, msg = update.undo(state, self.me, lambda r: None)
        self.assertIn("moved", msg)
        self.assertEqual(self.head(), mine)


class Agents(unittest.TestCase):
    def test_agents_reads_hc_and_an_unreadable_state_is_not_idle(self):
        def run(*a):
            if a[0] == "ls":
                return json.dumps({"terminals": [{"name": "alpha-dev"}, {"name": "alpha-qa"}, {"name": "alpha-ux"}, {"name": "other-x"}, {"name": "building-manager"}]})
            return {"alpha-dev": json.dumps({"created_ms": 5000, "status": {"state": "idle"}}),
                    "alpha-qa": json.dumps({"created_ms": 5000, "status": {"state": "working"}}),
                    "alpha-ux": "not json", "building-manager": json.dumps({"created_ms": 5000})}[a[1]]
        got = update.agents(["alpha"], run)
        self.assertEqual(got, {"alpha-dev": (5.0, "idle"), "alpha-qa": (5.0, "working"), "alpha-ux": (0, "unknown"),
                               "building-manager": (5.0, "unknown")})
        self.assertEqual(update.stale(got, 100), ["alpha-dev"])

    def test_restart_uses_the_floor_once_and_restart_agent_for_the_building(self):
        ran = []
        update.restart(["alpha-dev", "alpha-qa", "building-manager"], ["alpha"], lambda *a: ran.append(a[1:]))
        self.assertEqual([r[0].rsplit("/", 1)[1:] + list(r[1:]) for r in ran],
                         [["restart-floor.sh", "alpha"], ["restart-agent.sh", "building-manager"]])


class Main(unittest.TestCase):
    def test_start_fetches_nothing_when_off(self):
        called = []
        real, real_mode = update.check, update.mode
        update.check = lambda **k: called.append(1) or {}
        update.mode = lambda: "off"
        try:
            update.main(["start"])
        finally:
            update.check, update.mode = real, real_mode
        self.assertEqual(called, [])

    def test_off_fetches_nothing(self):
        called = []
        real = update.check
        update.check = lambda **k: called.append(1) or {}
        try:
            with tempfile.TemporaryDirectory() as d:
                real_mode, update.mode = update.mode, lambda: "off"
                update.main([])
                update.mode = real_mode
        finally:
            update.check = real
        self.assertEqual(called, [])


if __name__ == "__main__":
    unittest.main()
