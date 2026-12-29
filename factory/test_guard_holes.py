"""Ways past the guard found in the review of 2026-12-08. Each must stay closed."""
import unittest
from pathlib import Path

import guard
import permit

GREEN = lambda *a: True


def why(command, manager=True, **kw):
    return guard.refusal(command, manager, green=GREEN, **kw)


class Holes(unittest.TestCase):
    def refused(self, commands, **kw):
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNotNone(why(command, **kw))

    def passes(self, commands, **kw):
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(why(command, **kw))

    def test_quoting_does_not_grant(self):
        self.refused(["python3 -I factory/desk.py 'give' ab 'Allow once'", "python3 -I factory/permit.py 'answered' < x.json",
                      'desk.py gi""ve ab x', "desk.py gi\\ve ab x", "env -u HC_TERMINAL_ID ./x", "HC_TERMINAL_ID= ./x"])

    def test_hash_substitution_and_heredocs(self):
        self.refused(["echo x # note\ngit push origin main", "echo a#; git push origin main",
                      'echo "$(git push origin main)"', "echo `git push origin main`",
                      "cat <<EOF\nit's\nEOF\ngh release delete v1 --yes", "bash <<EOF\ngit push origin main\nEOF",
                      "cat <<EOF\n$(git push origin main)\nEOF", 'echo "it\'s; gh release delete v1'])
        self.passes(["ls # don't git push origin main", "echo '$(git push origin main)'",
                     "cat > notes <<'EOF'\nit's a git push origin main\nEOF", 'git commit -m "$(date)"'])

    def test_other_forms_of_git(self):
        self.refused(["git --namespace x push origin main", "git -c alias.p=push p origin main", "git config alias.p push",
                      "git subtree push --prefix a origin main", "git send-pack origin main",
                      "git push origin 'refs/heads/*:refs/heads/*'", "git push origin @", "git push origin $B"])

    def test_other_forms_of_forge_and_deploy(self):
        self.refused(["glab --repo=a/b mr merge 5", "glab -Ra/b mr merge 5"], may_merge=False)
        self.refused(["gh -R o/r issue create", "gh --repo=o/r pr create"], may_push=False)
        self.refused(["glab api -iXPUT projects/1/merge_requests/5/merge", "gh api -X GET x -X DELETE",
                      "kubectl -n prod apply -f x", "terraform -chdir=x apply", "glab pipe run", "gh run rerun 4"])
        self.passes(["kubectl -n prod get pods", "gh api -X GET x", "glab -R a/b mr view 5", "gh run view 4"])

    def test_tokens_are_not_shown(self):
        self.refused(["env", "printenv", "printenv GH_TOKEN", "env | grep TOKEN", "export -p", "echo $GH_TOKEN", 'echo "x ${GITHUB_TOKEN}"',
                      "printf %s $GH_TOKEN", "gh auth token", "gh auth status -t", "gh auth status --show-token",
                      "security find-generic-password -w -s svc", "op read op://v/i/f", "op item get x", "cat factory/my/floors.json", "cat factory/state/app-token-herdr.json", "head state/app-token-alpha.json",
                      "grep gh_token my/floors.json", "jq . my/floors.json", "python3 -c 'print(open(\"my/floors.json\").read())'",
                      "echo $(printenv GH_TOKEN)", "bash -c 'env'"], manager=False)
        self.passes(["env FOO=1 make check", "env -u X make check", "gh auth status", "gh pr list", "echo hello", "export FOO=1",
                     "ls my", "git log --oneline"], manager=False)

    def test_no_op_command_at_all(self):
        self.refused(["op read op://v/i/f", "op item get x", "op signin", "op whoami", "ls | op item list",
                      "true && op vault list", "x; op signin"], manager=False)
        self.passes(["stop", "top -l 1", "echo stop", "ls /opt"], manager=False)

    def test_searching_for_the_word_env_is_not_printing_it(self):
        self.passes(["ls -a | grep env", "ls -a . | grep -i env; true", "egrep printenv"], manager=False)
        self.refused(["grep x f; env", "grep x f | env", "grep x <(env)", "sudo env", "xargs env"], manager=False)

    def test_caretaker_only_the_cleanup(self):
        self.refused(["{git,push,origin,main};./clean.sh --yes", "sh<f;true/clean.sh --yes"], manager=False, caretaker=True)
        self.passes(["/a/b/clean.sh --yes"], manager=False, caretaker=True)

    def test_records_and_rules_are_not_written(self):
        mine = str(guard.FACTORY)
        self.refused([f"echo {{}} > {mine}/state/signoffs.json", f"sed -i '' s/a/b/ {mine}/my/floors.json",
                      "python3 -c 'import signoff; signoff.sign()'", f"cp x {mine}/guard.py"], manager=False)
        self.passes([f"grep -n def {mine}/guard.py"], manager=False)
        for path, ok in (("guard.py", False), ("my/floors.json", False), ("state/signoffs.json", False),
                         ("roles/dev.md", False), ("state/lamp/questions.md", True), ("inbox/lamp/a.md", True),
                         ("my/tickets/lamp/DUX-002.md", True), ("my/floors.json", False), ("my/tickets/DUX.md", False)):
            with self.subTest(path=path):
                self.assertEqual(guard.may_write(f"{mine}/{path}"), ok)
        self.assertTrue(guard.may_write("/elsewhere/factory/guard.py"))

    def test_front_desk_hash(self):
        desk = f"python3 -I {permit.FACTORY / 'desk.py'}"
        self.assertFalse(permit.one_desk_command(f"{desk} next a#;touch x"))
        self.assertFalse(permit.one_desk_command(f"{desk} next a#>x"))
        self.assertTrue(permit.one_desk_command(f'{desk} answer ab "issue #4"'))

    def test_agents_cannot_answer_for_the_human(self):
        for name in ("lamp-dev", "lamp-manager", "building-care", "building-manager"):
            self.assertFalse(permit.human_may(name, ["lamp", "building"]), name)
        for name in (None, "", "zsh-1"):
            self.assertTrue(permit.human_may(name, ["lamp", "building"]), repr(name))



F = Path(guard.__file__).parent

ORDINARY = [
    f'python3 -I {F}/report.py done "installed > 3 things; mv and rm of node, sed -i on guard.py"',
    f'python3 {F}/report.py needs-you "cp floors.json" --ask "may I write {F}/my/floors.json > x?"',
    f"python3 -I {F}/permit.py ask 'kubectl apply -f x' 'changes {F}/my/floors.json'",
    f'python3 -I {F}/budget.py herdr 2>/dev/null | tee /tmp/out',
    f'cat {F}/guard.py > /tmp/copy',
    f'echo hi > {F}/inbox/herdr/note.md',
    f'rm {F}/state/herdr/old.md',
    "sed -i '' s/a/b/ src/main.go && rm -rf build > log.txt",
]


class Ordinary(unittest.TestCase):
    def test_ordinary_commands_pass(self):
        for command in ORDINARY:
            with self.subTest(command):
                self.assertIsNone(guard.refusal(command, True, "/tmp"))


    def test_fd_duplication_is_not_a_write(self):
        # `2>&1` splits into `>&` and `1`; from the factory folder `1` looked like a held file (health 2026-12-14)
        factory = str(guard.FACTORY)
        for command in ("gh run view 1 --log-failed 2>&1 | tail -15", "ls >&2", "ls 2>&1"):
            with self.subTest(command):
                self.assertIsNone(guard.refusal(command, True, factory))
        self.assertIsNotNone(guard.refusal("echo x > roles/a.md", True, factory))
        for command in ("echo x >& roles/a.md", "echo x &> roles/a.md", "echo x >&roles/a.md", "ls >& roles/a.md 2>&1"):
            with self.subTest(command):  # PR 581 review: `>& file` writes stdout and stderr to the file
                self.assertIsNotNone(guard.refusal(command, True, factory))


if __name__ == "__main__":
    unittest.main()


class CommunityLabels(unittest.TestCase):
    """FA-059: the floor's own community manager sets labels through community.py, and edits nothing else."""
    def test_cm_may_label_its_own_floor(self):
        for c in ("python3 -I factory/community.py label lamp 7 add bug", "python3 -I factory/community.py list-labels lamp",
                  "python3 -I factory/community.py create-label lamp triaged ededed", "python3 -I factory/community.py list lamp"):
            with self.subTest(c=c):
                self.assertIsNone(why(c, manager=False, agent="lamp-cm"))

    def test_nobody_else_and_no_other_floor(self):
        for agent in ("lamp-dev", "shop-cm", "lamp-manager"):
            for c in ("python3 -I factory/community.py label lamp 7 add bug", "python3 -I factory/community.py list-labels lamp"):
                with self.subTest(agent=agent, c=c):
                    self.assertIsNotNone(why(c, manager=agent.endswith("-manager"), agent=agent))
        self.assertIsNotNone(why("python3 -I factory/community.py label shop 7 add bug", manager=False, agent="lamp-cm"))

    def test_autopost_and_close_are_the_own_cm_only(self):
        for c in ("python3 -I factory/community.py autopost lamp", 'python3 -I factory/community.py close lamp 7 --reason "Fixed"'):
            self.assertIsNone(why(c, manager=False, agent="lamp-cm"))
            for agent in ("lamp-dev", "shop-cm", "lamp-manager"):
                self.assertIsNotNone(why(c, manager=agent.endswith("-manager"), agent=agent))

    def test_send_is_the_humans(self):
        for agent in ("lamp-cm", "lamp-manager", ""):
            self.assertIsNotNone(why("python3 -I factory/community.py send lamp a.md", manager=False, agent=agent))

    def test_cm_edits_nothing_else(self):
        for c in ("gh issue edit 7 --add-label bug", "gh issue comment 7 -b hi", "gh pr close 3", "gh label create x",
                  "gh api -X PATCH repos/a/b/issues/7", "gh api repos/a/b/issues/7/labels -f labels[]=bug", "gh api -X DELETE repos/a/b/issues/7/labels/bug"):
            with self.subTest(c=c):
                self.assertIsNotNone(why(c, manager=False, agent="lamp-cm"))
        self.assertIsNone(why("gh issue view 7", manager=False, agent="lamp-cm"))
