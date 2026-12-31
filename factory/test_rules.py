"""Tests for the safety guard and the budget. Run: python3 -m unittest discover factory"""
import datetime
import json
import shutil
import subprocess
import tempfile
import time
import types
import unittest
from unittest import mock
from pathlib import Path

import add_floor
import board
import budget
import ci
import desk
import health
import say
import todo
import guard
import holding
import replies
import limits
import machine
import permit
import review_model
import signoff
import treasurer
import timer

GREEN = lambda number, cwd, repo=None: number == "5" and repo in (None, "bakery/frontend")


class Guard(unittest.TestCase):
    def no(self, command, manager=False):
        self.assertIsNotNone(guard.refusal(command, manager, green=GREEN), command)

    def yes(self, command, manager=False):
        self.assertIsNone(guard.refusal(command, manager, green=GREEN), command)

    def test_only_the_manager_pushes_and_merges(self):
        for command in ("git push -u origin mv-1-x", "git -C /a push origin mv-1-x", "cd a && git push", "bash -c 'git push origin x'",
                        "glab mr create --fill", "glab mr merge 5", "make check; git push origin x", "x=$(git push origin x)"):
            self.no(command)
        self.yes("git push -u origin mv-1-x", True)
        self.yes("glab mr create --fill", True)
        self.yes("glab mr merge 5 --yes", True)

    def test_manager_limits(self):
        for command in ("git push", "git push origin main", "git push origin HEAD:main", "git push -f origin mv-1",
                        "git push origin +mv-1", "git push origin :mv-1", "git push --all origin", "glab mr merge 6",
                        "glab mr merge", "glab api -X PUT projects/:id/merge_requests/5/merge", "glab variable set A b"):
            self.no(command, True)

    def test_only_the_manager_retries_a_job(self):
        self.yes("glab ci retry 123", True)
        self.no("glab ci retry 123")
        self.assertIsNone(guard.refusal("glab ci retry 123", False, support=True))
        self.assertIsNotNone(guard.refusal("glab mr merge 5", False, green=GREEN, support=True))

    def test_a_floor_where_merging_deploys(self):
        for command in ("glab mr merge 5", "glab mr approve 5", "glab ci retry 9"):
            self.assertIsNotNone(guard.refusal(command, True, green=GREEN, may_merge=False), command)
        self.assertIsNone(guard.refusal("glab mr create --fill -R bakery/frontend", True, may_merge=False))
        self.assertIsNone(guard.refusal("git push -u origin fb-1", True, may_merge=False))

    def test_merging_in_a_named_repository(self):
        self.yes("glab mr merge 5 -R bakery/frontend", True)
        self.no("glab mr merge 5 -R bakery/backend", True)

    def test_a_floor_may_merge_in_named_repositories_only(self):
        asked = []
        def check(command, green=True):
            return guard.refusal(command, True, green=lambda *a: asked.append(a) or green, may_merge=False, merge_repos=("g/docs",))
        self.assertIsNone(check("glab mr merge 5 -R g/docs"))
        self.assertTrue(asked[-1][3])  # these may have no pipeline
        for command in ("glab mr merge 5", "cd docs && glab mr merge 5", "glab mr merge 5 -R g/app", "glab mr approve 5 -R g/docs",
                        "glab mr merge 5 -R g/docs -R g/app", "glab mr merge 5 -R g/docs --repo=g/app", "glab mr merge 5 -R g/docs -Rg/app",
                        "glab ci retry 9 -R g/docs"):
            self.assertIsNotNone(check(command), command)
        self.assertIsNotNone(check("glab mr merge 5 -R g/docs", green=False))
        self.assertIsNotNone(guard.refusal("glab mr merge 5 -R g/docs", False, green=GREEN, may_merge=False, merge_repos=("g/docs",)))

    def test_floor_without_ci_may_merge_a_request_with_no_pipeline(self):
        seen = []
        green = guard.without_ci(lambda n, cwd, repo=None, none_ok=False: seen.append(none_ok) or none_ok)
        self.assertIsNone(guard.refusal("glab mr merge 5", True, green=green))
        self.assertEqual(seen, [True])

    def test_tested_repositories_need_green_and_the_testers_sign_off(self):
        def check(command, green=True, tested=True, manager=True):
            return guard.refusal(command, manager, green=lambda *a: green, may_merge=False, merge_tested=("g/app",), signed=lambda *a: tested)
        self.assertIsNone(check("glab mr merge 5 -R g/app"))
        self.assertIsNotNone(check("glab mr merge 5 -R g/app", green=False))
        self.assertIsNotNone(check("glab mr merge 5 -R g/app", tested=False))
        self.assertIsNotNone(check("glab mr merge 5 -R g/ioc"))
        self.assertIsNotNone(check("glab mr merge 5 -R g/app", manager=False))

    def test_a_job_on_a_merge_request_may_be_retried_in_a_tested_repository(self):
        def check(command, on_request=True, manager=True):
            return guard.refusal(command, manager, may_merge=False, merge_tested=("g/app",), retryable=lambda *a: on_request)
        self.assertIsNone(check("glab ci retry 9 -R g/app"))
        for command in ("glab ci retry 9", "glab ci retry 9 -R g/ioc", "glab ci retry lint -R g/app",
                        "glab ci retry 9 -R g/app -R g/ioc", "glab ci retry 9 -b main -R g/app"):
            self.assertIsNotNone(check(command), command)
        self.assertIsNotNone(check("glab ci retry 9 -R g/app", on_request=False))
        self.assertIsNotNone(check("glab ci retry 9 -R g/app", manager=False))

    def test_a_floor_may_name_more_repositories_for_retries_only(self):
        def check(command, manager=True):
            return guard.refusal(command, manager, may_merge=False, retry_jobs=("g/infra",), retryable=lambda *a: True)
        self.assertIsNone(check("glab ci retry 9 -R g/infra"))
        self.assertIsNotNone(check("glab ci retry 9 -R g/infra", manager=False))
        self.assertIsNotNone(check("glab ci retry 9 -R g/other"))
        self.assertIsNotNone(check("glab mr merge 5 -R g/infra"))

    def test_a_job_is_retried_once(self):
        job = {"name": "test"}
        self.assertTrue(guard.first_try(job, [job, {"name": "lint"}]))
        self.assertFalse(guard.first_try(job, [job, {"name": "test"}]))
        self.assertFalse(guard.first_try(job, []))  # the list could not be read

    def test_which_jobs_belong_to_a_merge_request(self):
        opened = lambda branch: branch == "fix-1"
        self.assertTrue(guard.on_a_request({"ref": "refs/merge-requests/7/head", "tag": False}, opened))
        self.assertTrue(guard.on_a_request({"ref": "fix-1", "tag": False}, opened))
        for job in ({"ref": "main", "tag": False}, {"ref": "v1", "tag": True}, {"ref": "old", "tag": False}, {}):
            self.assertFalse(guard.on_a_request(job, opened), job)

    def test_a_floor_with_a_merge_token_lets_its_manager_merge_its_own_pull_requests(self):
        def run(command, manager=True, ok=True, gh_merge="o/app"):
            return guard.refusal(command, manager, may_merge=False, gh_merge=gh_merge, mergeable=lambda *a: ok)
        merge = "gh pr merge 7 -R o/app --merge"
        self.assertIsNone(run(merge))
        for refused in (run(merge, manager=False), run(merge, ok=False), run(merge, gh_merge=""),
                        run("gh pr merge 7 -R o/other --merge"), run("gh pr merge 7 --merge"),
                        run(merge + " --admin"), run(merge + " --auto"), run(merge + " -R o/other"),
                        run("gh pr review 7 -R o/app --approve")):
            self.assertIsNotNone(refused)
        update = "gh pr update-branch 7 -R o/app"
        self.assertIsNone(run(update))
        for refused in (run(update, manager=False), run(update, ok=False), run("gh pr update-branch 7 -R o/other"),
                        run("gh pr update-branch 7"), run(update + " --rebase"), run(update + " && git push origin main")):
            self.assertIsNotNone(refused, refused)
        # a public floor (no push) still lets that one merge through, and nothing else
        public = lambda command, manager=True: guard.refusal(command, manager, may_push=False, gh_merge="o/app", mergeable=lambda *a: True)
        self.assertIsNone(public(merge))
        self.assertIsNone(public(update))
        for command in ("gh pr create -R o/app", "gh pr comment 7 -R o/app -b x", "git push origin main"):
            self.assertIsNotNone(public(command), command)
        self.assertIsNotNone(public(merge, manager=False))

    def test_only_the_owners_green_pull_request_without_workflow_changes_is_mergeable(self):
        good = {"state": "OPEN", "isCrossRepository": False, "baseRefName": "main", "author": {"login": "o"},
                "files": [{"path": "factory/a.py"}], "statusCheckRollup": [{"conclusion": "SUCCESS"}]}
        self.assertTrue(guard.fit_to_merge(good, "o/app"))
        for change in ({"state": "MERGED"}, {"isCrossRepository": True}, {"baseRefName": "dev"}, {"author": {"login": "x"}},
                       {"files": [{"path": ".github/workflows/ci.yml"}]}, {"files": []}, {"statusCheckRollup": []},
                       {"statusCheckRollup": [{"conclusion": "SUCCESS"}, {"conclusion": "", "status": "IN_PROGRESS"}]},
                       {"statusCheckRollup": [{"conclusion": "FAILURE"}]}):
            self.assertFalse(guard.fit_to_merge({**good, **change}, "o/app"), change)

    def test_a_pull_request_of_a_hundred_files_is_judged_on_every_path(self):
        pr = {"state": "OPEN", "isCrossRepository": False, "baseRefName": "main", "author": {"login": "o"},
              "files": [{"path": "a%d.png" % i} for i in range(100)], "statusCheckRollup": [{"conclusion": "SUCCESS"}]}
        def run(cmd, **kw):
            if cmd[1] == "pr":
                return types.SimpleNamespace(stdout=json.dumps(pr), returncode=0)
            return types.SimpleNamespace(stdout="\n".join(extra), returncode=0)
        extra = ["a%d.png" % i for i in range(146)]
        with mock.patch.object(guard.subprocess, "run", run):
            self.assertTrue(guard.own_pr("326", "/", "o/app"))
            extra[-1] = ".github/workflows/x.yml"
            self.assertFalse(guard.own_pr("326", "/", "o/app"))
            extra[:] = ["a.png"]  # list cut short: refuse
            self.assertFalse(guard.own_pr("326", "/", "o/app"))

    def test_main_is_retried_only_when_the_runner_failed(self):
        job = {"ref": "main", "tag": False, "status": "failed", "failure_reason": "runner_system_failure", "commit": {"id": "abc"}}
        self.assertTrue(guard.runner_fault_on_main(job, "abc"))
        for change in ({"failure_reason": "script_failure"}, {"failure_reason": None}, {"status": "success"}, {"tag": True},
                       {"ref": "old"}, {"commit": {"id": "older"}}):  # main has moved on: a retry could deploy the old one
            self.assertFalse(guard.runner_fault_on_main({**job, **change}, "abc"), change)
        self.assertFalse(guard.runner_fault_on_main({**job, "commit": {}}, None))  # the branch could not be read

    def test_only_the_tester_signs_off(self):
        command = "python3 -I /f/signoff.py g/app 5"
        self.assertIsNone(guard.refusal(command, False, tester=True))
        for manager in (True, False):
            self.assertIsNotNone(guard.refusal(command, manager))

    def test_a_sign_off_is_for_one_commit(self):
        file = Path(tempfile.mkdtemp()) / "signoffs.json"
        signoff.sign("g/app", "5", "abc", file)
        self.assertTrue(signoff.signed("g/app", "5", "abc", file))
        for repo, number, sha in (("g/app", "5", "new"), ("g/app", "6", "abc"), ("g/app", "5", None)):
            self.assertFalse(signoff.signed(repo, number, sha, file))

    def test_no_pipeline_passes_only_where_allowed(self):
        mr = {"sha": "a", "head_pipeline": None}
        self.assertTrue(guard.passed(mr, True))
        self.assertFalse(guard.passed(mr, False))
        for status, sha in (("failed", "a"), ("running", "a"), ("success", "old")):
            self.assertFalse(guard.passed({"sha": "a", "head_pipeline": {"status": status, "sha": sha}}, True))

    def test_nobody_syncs_argocd(self):
        self.no("argocd app sync frontend", True)

    def test_only_the_human_deletes_docker_data(self):
        for command in ("docker volume rm x", "docker volume prune -f", "docker system prune -af --volumes", "factory/clean.sh --yes"):
            self.no(command, True)
        self.yes("docker system df -v")
        # naming a command in a report or message is not running it
        self.yes('python3 -I report.py needs-you "run docker volume prune?" --ask "clean.sh --yes or docker system prune?"')
        self.no("bash -c 'docker volume prune -f'")
        self.no("go clean -modcache")
        self.assertIsNone(guard.refusal("factory/clean.sh --yes", False, caretaker=True))
        self.assertIsNotNone(guard.refusal("factory/clean.sh --yes && docker volume prune", False, caretaker=True))

    def test_the_caretaker_alone_deletes_test_volumes(self):
        def check(command, caretaker=True):
            return guard.refusal(command, False, caretaker=caretaker)
        for command in ("docker volume rm budget-dev-3-qa-data", "docker volume rm -f budget-mgr-12-data budget-dev-qa-data",
                        "docker volume rm budget-dev-0022-data budget-qa-0039c-data budget-ux-0097-data"):
            self.assertIsNone(check(command), command)
            self.assertIsNotNone(check(command, caretaker=False), command)
        for command in ("docker volume rm budget-data", "docker volume rm budget-mgr-1-data pgdata",
                        "docker volume rm budget-postgres-data", "docker volume rm budget-demo-postgres-data",
                        "docker volume rm budget-qa-main-data", "docker volume rm budget-ux-audit-data", "docker volume rm budget-dev-1-data-x", "docker volume rm budget-mgr-$X-data",
                        "docker volume rm budget-mgr-*-data", "docker volume rm budget-mgr-1-data && docker volume prune -f",
                        "docker volume rm $(docker volume ls -q)", "docker volume rm budget-mgr-1-data\ndocker volume rm pgdata"):
            self.assertIsNotNone(check(command), command)

    def test_a_public_floor_pushes_nothing(self):
        for command in ("git push -u origin fix-1", "gh pr create --fill", "gh pr comment 5 -b hi", "gh issue comment 5 -b hi", "gh issue close 5"):
            self.assertIsNotNone(guard.refusal(command, True, may_merge=False, may_push=False), command)
        for command in ("gh pr view 5", "gh issue list", "git fetch origin", "git commit -m x"):
            self.assertIsNone(guard.refusal(command, True, may_merge=False, may_push=False), command)

    def test_a_public_floor_allowed_to_push_branches(self):
        def check(command, manager=True):
            return guard.refusal(command, manager, may_merge=False, may_push="branches")
        self.assertIsNone(check("git push --atomic origin fix/pr-92:feat/config-flows fix/pr-118:pre-118"))
        for command in ("git push --atomic origin fix:master", "git push origin fix:heads/main", "git push --atomic --force-with-lease origin a:b",
                        "git push origin +a:b", "git push origin :b", "gh pr comment 5 -b hi", "gh pr create --fill", "gh pr merge 5"):
            self.assertIsNotNone(check(command), command)
        self.assertIsNotNone(check("git push origin a:b", manager=False))

    def test_the_herdr_floor_opens_pull_requests_on_its_repository_only(self):
        def check(command, manager=True):
            return guard.refusal(command, manager, may_merge=False, may_push="branches", open_pr="o/app", gh_merge="o/app", mergeable=lambda *a: True)
        self.assertIsNone(check("git push -u origin docs/ux-056-x"))
        self.assertIsNone(check('gh pr create -R o/app --base main --head docs/ux-056-x --title "docs: x" --body "y"'))
        for command in ("git push origin main", "gh pr create -R o/other --base main --head a --title t --body b",
                        "gh pr create -R o/app --base release --head a --title t --body b", "gh pr create -R o/app --base main --head main --title t --body b",
                        "gh pr create --base main --head a --title t --body b", "gh pr comment 5 -b hi"):
            self.assertIsNotNone(check(command), command)
        self.assertIsNotNone(check('gh pr create -R o/app --base main --head a --title t --body b', manager=False))

    def test_a_floor_with_protected_branches_opens_and_merges_into_any_other(self):
        def check(command):
            return guard.refusal(command, True, may_merge=False, may_push="branches", open_pr="o/app", gh_merge="o/app",
                                 mergeable=lambda *a: True, protected=("release",))
        self.assertIsNone(check("gh pr create -R o/app --base alpha --head a --title t --body b"))
        for base in ("main", "master", "release"):  # opening into a protected branch is allowed; merging it is not
            self.assertIsNone(check(f"gh pr create -R o/app --base {base} --head a --title t --body b"), base)
        good = {"state": "OPEN", "isCrossRepository": False, "baseRefName": "alpha", "author": {"login": "o"},
                "files": [{"path": "a.py"}], "statusCheckRollup": [{"conclusion": "SUCCESS"}]}
        self.assertTrue(guard.fit_to_merge(good, "o/app", ("release",)))
        self.assertFalse(guard.fit_to_merge(good, "o/app"))  # without a list it is main only
        for base in ("master", "main", "release"):
            self.assertFalse(guard.fit_to_merge({**good, "baseRefName": base}, "o/app", ("release",)), base)

    def test_a_gitlab_floor_manager_opens_merge_requests_on_its_project_only(self):
        def check(command, manager=True, open_mr="g/app"):
            return guard.refusal(command, manager, may_merge=False, may_push="branches", open_mr=open_mr)
        self.assertIsNone(check('glab mr create -R g/app --source-branch docs/x --target-branch main --title "docs: x" --description "y"'))
        self.assertIsNone(check("glab mr create -R g/app -s dev/x -b main -t t -d d --yes"))
        for command in ("glab mr create -R g/other -s a -b main -t t", "glab mr create -s a -b main -t t",
                        "glab mr create -R g/app -s a -b release -t t", "glab mr create -R g/app -s a -t t",
                        "glab mr create -R g/app -s main -b main -t t", "glab mr create -R g/app -b main -t t",
                        "glab mr create -R g/app -s a -b main --web", "glab mr create -R g/app -s a -b main --fork",
                        "glab mr create -R g/app -s a -b main --target-project g/other", "glab mr create -R g/app -s a -b main --push",
                        "glab mr create -R g/app -s a -b main --repo=g/other", "glab mr create -R g/app --repo g/other -s a -b main",
                        "glab mr create -R g/app -s a -b main --assignee someone", "glab mr merge 5 -R g/app"):
            self.assertIsNotNone(check(command), command)
        self.assertIsNotNone(check("glab mr create -R g/app -s a -b main -t t", manager=False))
        self.assertIsNotNone(check("glab mr create -R g/app -s a -b main -t t", open_mr=""))

    def test_a_new_check_starts_with_a_fresh_context(self):
        self.assertEqual(guard.new_check('hc send bakery-qa "TEST backend !9 br BE-1"'), "bakery-qa")
        self.assertEqual(guard.new_check("hc send shop-ux 'AUDIT mv-1'"), "shop-ux")
        self.assertEqual(guard.new_check('hc send notes-app-sec "SECURITY x"'), "notes-app-sec")
        self.assertEqual(guard.new_check('hc send shop-pkg "PACKAGE src/Shop.Web"'), "shop-pkg")
        for command in ('hc send a-qa "ANSWER /f"', 'hc send a-dev "FIX MV-1: x"', 'hc send a-manager "REPORT qa done"', "make test"):
            self.assertIsNone(guard.new_check(command), command)

    def test_a_floor_that_may_force_push_with_lease(self):
        def check(command, manager=True):
            return guard.refusal(command, manager, may_merge=False, may_force=True)
        self.assertIsNone(check("git push --force-with-lease origin reword/a:fix/a"))
        self.assertIsNone(check("git push --force-with-lease=fix/a:e35155b origin reword/a:fix/a"))
        for command in ("git push --force origin a:b", "git push -f origin a", "git push --force-with-lease origin a:main",
                        "git push --force-with-lease origin +a:b", "git push --force-with-lease origin :b", "git push --force-with-lease"):
            self.assertIsNotNone(check(command), command)
        self.assertIsNotNone(check("git push --force-with-lease origin a:b", manager=False))
        self.no("git push --force-with-lease origin a:b", True)

    def test_nobody_deploys(self):
        for command in ('curl -X POST "$RENDER_DEPLOY_HOOK_URL"', "make deploy", "docker push x", "terraform apply"):
            self.no(command, True)

    def test_ordinary_work_passes(self):
        for command in ("make check", "git commit -m 'docs: how git push works'", "git status && git log --oneline",
                        "glab mr view 5", "glab ci status", "glab api projects/:id/merge_requests/5",
                        'hc send shop-dev "FIX MV-1: do not merge yet"'):
            self.yes(command)


class Budget(unittest.TestCase):
    paces = {"off": None, "manual": {"five_hour_max": 70, "nudge_minutes": None},
             "fast": {"five_hour_max": 95, "nudge_minutes": 5}}

    week = {"manual": {"max": 85, "head_start": 10}, "fast": {"max": 95, "head_start": 100}, "off": {"max": 85, "head_start": 10}}

    def go(self, pace="manual", five=40, week=10, days_left=3.5, tokens=None):
        config = {"week": self.week[pace], "paces": self.paces, "floors": {"a": {"pace": pace, "weight": 1}, "b": {"pace": "manual", "weight": 1}}}
        limits = {"five_hour": {"used_percentage": five, "resets_at": 100}, "seven_day": {"used_percentage": week, "resets_at": days_left * 86400}}
        return budget.decide("a", config, limits, tokens or {}, 0)[0]

    def test_the_week_is_limited_apart_from_the_pace(self):
        config = {"week": {"max": 95, "head_start": 100}, "paces": {"p": {"five_hour_max": 70}}, "floors": {"a": {"pace": "p", "weight": 1}}}
        limits = {"five_hour": {"used_percentage": 10}, "seven_day": {"used_percentage": 80, "resets_at": 6 * 86400}}
        self.assertTrue(budget.decide("a", config, limits, {}, 0)[0])
        config["week"] = {"max": 75, "head_start": 100}
        self.assertFalse(budget.decide("a", config, limits, {}, 0)[0])

    def test_a_red_ci_fix_skips_the_pacing_but_not_the_ceilings(self):
        config = {"week": {"max": 99, "head_start": 10}, "paces": {"off": None, "p": {"five_hour_max": 95, "five_hour_head_start": 10}},
                  "floors": {"a": {"pace": "p", "weight": 1}, "b": {"pace": "p", "weight": 1}, "c": {"pace": "off", "weight": 1}}}
        def go(floor="a", five=60, week=60, tokens=None, ci=True):
            limits = {"five_hour": {"used_percentage": five, "resets_at": 18000}, "seven_day": {"used_percentage": week, "resets_at": 7 * 86400}}
            return budget.decide(floor, config, limits, tokens or {}, 0, ci=ci)[0]
        self.assertFalse(go(ci=False))  # ahead of the pace
        self.assertTrue(go())
        self.assertTrue(go(tokens={"a": {"used": 100}}))  # over its share
        self.assertFalse(go(five=95))
        self.assertFalse(go(week=99))
        self.assertFalse(go(floor="c"))

    def test_no_opus_near_the_five_hour_limit(self):
        config = {"opus_daily_tokens": 100, "floors": {}}
        near = {"five_hour": {"used_percentage": 75, "resets_at": 5000}}
        self.assertEqual(budget.parked_until(config, near, 1000), 5000)
        self.assertIsNone(budget.parked_until(config, near, 6000))  # a new window
        self.assertIsNone(budget.parked_until(config, {"five_hour": {"used_percentage": 74, "resets_at": 5000}}, 1000))
        self.assertEqual(budget.parked_until(dict(config, opus_five_hour_max=60), near, 1000), 5000)

    def test_limits_follow_the_floors_pace(self):
        self.assertTrue(self.go())
        self.assertFalse(self.go(five=70))
        self.assertTrue(self.go("fast", five=70))
        self.assertTrue(self.go(week=50))
        self.assertFalse(self.go(week=60))  # half way through the week allows 52.5%
        self.assertTrue(self.go("fast", week=60))
        self.assertFalse(self.go("off", five=0))

    def test_the_five_hours_can_be_spread_evenly(self):
        config = {"week": {"max": 95, "head_start": 100}, "paces": {"p": {"five_hour_max": 95, "five_hour_head_start": 10}},
                  "floors": {"a": {"pace": "p", "weight": 1}}}
        at = lambda used, hours_left: budget.decide("a", config, {"five_hour": {"used_percentage": used, "resets_at": hours_left * 3600}}, {}, 0)[0]
        self.assertTrue(at(9, 5))  # the window has just opened: the head start
        self.assertFalse(at(11, 5))
        self.assertTrue(at(55, 2.5))  # half way: 47.5 + 10
        self.assertFalse(at(58, 2.5))
        self.assertTrue(at(94, 0.1))
        self.assertFalse(at(95, 0.1))  # never past the maximum

    def test_a_flag_disregards_the_weekly_limit(self):
        config = {"week": {"max": 95, "head_start": 10, "ignore": True}, "paces": self.paces, "floors": {"a": {"pace": "manual", "weight": 1}}}
        limits = {"five_hour": {"used_percentage": 10, "resets_at": 100}, "seven_day": {"used_percentage": 99, "resets_at": 86400}}
        go, why = budget.decide("a", config, limits, {}, 0)
        self.assertTrue(go)
        self.assertIn("week 99% used (weekly limit ignored)", why)
        config["week"]["ignore"] = False
        self.assertFalse(budget.decide("a", config, limits, {}, 0)[0])

    def test_every_five_hour_report_gives_the_weekly_pace_too(self):
        config = {"week": self.week["manual"], "paces": self.paces, "floors": {"a": {"pace": "manual", "weight": 1}}}
        for five in (40, 70):  # go and hold
            limits = {"five_hour": {"used_percentage": five, "resets_at": 100}, "seven_day": {"used_percentage": 30, "resets_at": 3.5 * 86400}}
            why = budget.decide("a", config, limits, {}, 0)[1]
            self.assertIn("week 30% used (pace allows 52% by now)", why)

    def test_a_floor_with_nothing_ready_does_not_hold_back_the_others(self):
        config = {"week": self.week["manual"], "paces": self.paces,
                  "floors": {"a": {"pace": "manual", "weight": 1}, "b": {"pace": "manual", "weight": 1}}}
        limits = {"five_hour": {"used_percentage": 40, "resets_at": 100}}
        lopsided = {"a": {"used": 95}, "b": {"used": 5}}
        self.assertFalse(budget.decide("a", config, limits, lopsided, 0)[0])
        self.assertTrue(budget.decide("a", config, limits, lopsided, 0, nothing_ready={"b"})[0])

    def test_floors_share_only_when_short(self):
        lopsided = {"a": {"used": 9}, "b": {"used": 1}}
        self.assertFalse(self.go(tokens=lopsided))
        self.assertTrue(self.go(five=10, tokens=lopsided))


class Timer(unittest.TestCase):
    def test_a_message_can_be_set_for_later(self):
        sent = []
        send = lambda to, message: sent.append((to, message)) or to != "gone"
        entries = [{"at": "2026-12-13T21:00", "to": "a", "message": "go"}, {"at": "2026-12-13T21:00", "to": "gone", "message": "x"},
                   {"at": "2026-12-14T09:00", "to": "b", "message": "later"}]
        now = datetime.datetime(2026, 12, 13, 21, 5).timestamp()
        self.assertEqual(timer.scheduled(entries, now, send), entries[1:])  # kept while nobody answers to the name
        self.assertEqual(sent, [("a", "go"), ("gone", "x")])

    def test_a_pace_can_be_set_to_change_later(self):
        floors = {"a": {"pace": "manual", "then": {"pace": "fast", "at": 100}}, "b": {"pace": "off"}}
        self.assertFalse(timer.resume(floors, 99))
        self.assertTrue(timer.resume(floors, 100))
        self.assertEqual(floors, {"a": {"pace": "fast"}, "b": {"pace": "off"}})

    def test_nudges_an_idle_floor_and_backs_off(self):
        idle, history = ["idle", "idle"], {}
        step = lambda now, states=idle, go=True: timer.due(states, go, history, now, minutes=5)
        self.assertTrue(step(0))
        self.assertFalse(step(300))  # nothing came of the last one: wait twice as long
        self.assertTrue(step(600))
        self.assertFalse(step(700, ["working", "idle"]))  # work started, so the wait resets
        self.assertTrue(step(900))

    def test_only_the_teams_work_resets_the_back_off(self):
        history = {"misses": 2, "at": 0, "handled": True}
        self.assertFalse(timer.due(["idle"], True, history, 60, minutes=5, lead="working"))
        self.assertEqual(history["misses"], 2)  # the manager answering a nudge is not progress
        self.assertFalse(timer.due(["working"], True, history, 90, minutes=5))
        self.assertEqual((history["misses"], "handled" in history), (0, False))

    def test_an_agent_left_on_an_error_does_not_hold_the_floor(self):
        # a turn cut off by the usage limit or a lost connection leaves "error" until someone writes to it
        self.assertTrue(timer.due(["error", "done"], True, {}, 0, minutes=5, lead="error"))
        self.assertTrue(timer.stalled(["error", "idle"], {"misses": 2, "at": 0}, 300))

    def test_a_floor_is_stalled_after_two_nudges_start_nothing(self):
        history = {"misses": 2, "at": 0}
        self.assertTrue(timer.stalled(["idle", "done"], history, 300))
        self.assertFalse(timer.stalled(["idle"], history, 100))  # not had time to answer
        self.assertFalse(timer.stalled(["working"], history, 300))
        self.assertFalse(timer.stalled(["blocked"], history, 300))
        self.assertFalse(timer.stalled(["idle"], {"misses": 1, "at": 0}, 300))

    def test_a_stall_turns_on_one_backup_floor(self):
        paces = {"off": None, "manual": {"nudge_minutes": None}, "fast": {"nudge_minutes": 5}}
        floors = {name: {"pace": "off"} for name in ("lamp", "bakery")}
        floors["shop"] = {"pace": "fast"}
        config = {"paces": paces, "floors": floors, "backups": ["lamp", "bakery"]}
        self.assertEqual(timer.backup(config, {"shop"}), "lamp")
        self.assertIsNone(timer.backup(config, set()))  # someone can still work
        floors["lamp"]["pace"] = "fast"
        self.assertIsNone(timer.backup(config, {"shop"}))
        self.assertEqual(timer.backup(config, {"shop", "lamp"}), "bakery")
        floors["bakery"]["pace"] = "fast"
        self.assertIsNone(timer.backup(config, {"shop", "lamp", "bakery"}))

    def test_a_pace_may_set_a_gap_that_holds_after_work_too(self):
        history = {"at": 0, "misses": 0}  # the last nudge started work
        self.assertFalse(timer.due(["idle"], True, history, 3600, minutes=120, gap=True))
        self.assertTrue(timer.due(["idle"], True, history, 7200, minutes=120, gap=True))
        self.assertTrue(timer.due(["idle"], True, {}, 0, minutes=120, gap=True))  # never nudged: start now

    def test_leaves_a_floor_alone(self):
        self.assertFalse(timer.due(["blocked"], True, {}, 0, minutes=5))  # a prompt is waiting for the human
        self.assertFalse(timer.due(["idle"], False, {}, 0, minutes=5))  # over budget
        self.assertFalse(timer.due([], True, {}, 0, minutes=5))  # not running


class Ci(unittest.TestCase):
    def test_a_github_run_that_failed_on_the_default_branch_or_a_pull_request(self):
        run = lambda i, name, conclusion: {"databaseId": i, "workflowName": name, "conclusion": conclusion}
        # newest first; each workflow is judged by its own newest finished run
        runs = [run(5, "Tests", ""), run(4, "Release", "success"), run(3, "Tests", "failure"), run(2, "Release", "failure")]
        self.assertEqual([r["databaseId"] for r in ci.failed_runs(runs)], [3])
        self.assertEqual(ci.failed_runs([run(2, "Tests", "success"), run(1, "Tests", "failure")]), [])
        self.assertTrue(ci.failing([{"conclusion": "SUCCESS"}, {"conclusion": "FAILURE"}]))
        self.assertTrue(ci.failing([{"state": "ERROR"}]))
        self.assertFalse(ci.failing([{"conclusion": "SKIPPED"}, {"conclusion": "", "status": "IN_PROGRESS"}]))
        self.assertEqual(ci.forge("https://github.com/someone/thing.git"), "github")
        self.assertEqual(ci.forge("git@gitlab.com:group/thing.git"), "gitlab")

    def test_the_last_finished_pipeline_decides(self):
        run = lambda *statuses: [{"id": i, "status": s} for i, s in enumerate(statuses)]
        self.assertEqual(ci.failed(run("running", "failed", "success"))["id"], 1)
        self.assertIsNone(ci.failed(run("success", "failed")))
        self.assertIsNone(ci.failed(run("canceled", "skipped")))


class AddFloor(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "my").mkdir()
        (self.root / "my" / "floors.json").write_text(json.dumps({"floors": [{"id": "lamp", "name": "Lamp"}]}))
        (self.root / "my" / "budget.json").write_text(json.dumps({"floors": {}}))
        self.repo = self.root / "repo"
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)

    def test_adds_a_floor(self):
        self.assertEqual(add_floor.add(self.root, "My App!", str(self.repo), "a note"), "my-app")
        floor = json.loads((self.root / "my" / "floors.json").read_text())["floors"][-1]
        self.assertEqual((floor["id"], floor["name"], floor["path"]), ("my-app", "My App!", str(self.repo.resolve())))
        self.assertIs(floor["merge"], False)  # the human opts in to agents merging
        self.assertTrue((self.root / "inbox" / "my-app").is_dir())
        self.assertEqual(json.loads((self.root / "my" / "budget.json").read_text())["floors"], {"my-app": {"pace": "manual", "weight": 1}})

    def test_refuses_what_would_not_work(self):
        for name, path in (("", str(self.repo)), ("Lamp", str(self.repo)), ("lamp extra", str(self.repo)),
                           ("building", str(self.repo)), ("New", str(self.root / "missing"))):
            with self.assertRaises(ValueError, msg=name):
                add_floor.add(self.root, name, path, "")


class Limits(unittest.TestCase):
    def test_keeps_half_an_hour_of_samples(self):
        seen = {}
        for minute, used in ((0, 1), (20, 5), (40, 9)):
            seen = limits.merge(seen, {"five_hour": {"used_percentage": used, "resets_at": 100}}, minute * 60)
        self.assertEqual(seen["samples"], [[1200, 5], [2400, 9]])


class Machine(unittest.TestCase):
    def test_space_macos_can_free_counts_as_free(self):
        self.assertEqual(machine.space(1000e9, 56e9, 358e9), (64, 358))
        self.assertEqual(machine.space(1000e9, 56e9, None), (94, 56))  # no macOS figure: the empty space
        self.assertEqual(machine.space(1000e9, 56e9, 0), (94, 56))

    def test_reports_each_problem_once_in_a_while(self):
        found = machine.problems(96, 70, 14)
        self.assertEqual(found, ["disk 96% full", "load 70 on 14 cores"])
        self.assertEqual(machine.problems(50, 10, 14), [])
        self.assertEqual(machine.problems(50, 10, 14, go_cache_gb=31), ["go-cache 31 GB"])
        self.assertEqual(machine.due(found, {"disk": 100}, 200), ["load 70 on 14 cores"])


class Opus(unittest.TestCase):
    def pick(self, *files):
        return review_model.choose([(added, 0, path) for path, added in files])[0]

    def test_size_and_risk_decide(self):
        self.assertEqual(self.pick(("internal/a.go", 399)), "sonnet")
        self.assertEqual(self.pick(("internal/a.go", 400)), "opus")
        self.assertEqual(self.pick(("internal/auth/login.go", 19)), "sonnet")
        self.assertEqual(self.pick(("internal/auth/login.go", 20)), "opus")
        self.assertEqual(self.pick(("db/migrations/01.sql", 30)), "opus")
        self.assertEqual(self.pick(*[(f"a/{i}.go", 1) for i in range(15)]), "opus")

    def test_tests_docs_and_generated_files_do_not_count(self):
        self.assertEqual(self.pick(("a_test.go", 900), ("docs/security.md", 900), ("go.sum", 900), ("x_templ.go", 900), ("src/a.spec.ts", 900)), "sonnet")

    def test_the_daily_cap(self):
        config = {"opus_daily_tokens": 100, "floors": {"a": {}, "b": {"opus_daily_tokens": 0}}}
        self.assertTrue(budget.opus("a", config, {"a": {"opus": 99}})[0])
        self.assertFalse(budget.opus("a", config, {"a": {"opus": 100}})[0])
        self.assertFalse(budget.opus("b", config, {})[0])


class Treasurer(unittest.TestCase):
    config = {"opus_daily_tokens": 200, "floors": {f: {"pace": "manual", "weight": 1} for f in "abc"}}

    def test_idle_floors_lend_their_share(self):
        plan = treasurer.allocate(self.config, active={"a"}, spent={"a": {"opus": 150}})
        self.assertEqual(plan["weights"], {"a": 1})
        self.assertEqual(plan["opus"], {"a": 400, "b": 0, "c": 0})  # at most double its own

    def test_the_total_is_never_more_than_the_limits_added_up(self):
        for active, spent in (({"a", "b"}, {}), ({"a"}, {"c": {"opus": 180}}), (set(), {})):
            plan = treasurer.allocate(self.config, active, {**spent})
            promised = sum(max(plan["opus"][f], spent.get(f, {}).get("opus", 0)) for f in "abc")
            self.assertLessEqual(promised, 600, (active, spent))

    def test_the_allocation_is_used_while_fresh(self):
        config = {"opus_daily_tokens": 200, "floors": {"a": {}}}
        plan = {"at": 1000, "opus": {"a": 400}}
        self.assertTrue(budget.opus("a", config, {"a": {"opus": 300}}, plan, now=1100)[0])
        self.assertFalse(budget.opus("a", config, {"a": {"opus": 300}}, plan, now=9000)[0])


class Desk(unittest.TestCase):
    def setUp(self):
        self.factory = Path(tempfile.mkdtemp())
        for floor, text in (("a", "- [ ] ba: one? | x | y\n- [ ] ba: two?\n- [x] ba: old?\n"), ("b", "- [ ] ba: three?\n- [ ] manager: merge? | yes | no\n")):
            (self.factory / "state" / floor).mkdir(parents=True)
            (self.factory / "state" / floor / "questions.md").write_text(text)
        self.found = desk.questions(self.factory, ["a", "b"])

    def test_managers_first_then_floors_in_turn(self):
        self.assertEqual([q["question"] for q in desk.pick(self.found, set())], ["merge?", "one?", "three?", "two?"])
        self.assertEqual(self.found[0]["choices"], ["x", "y"])
        self.assertNotIn("one?", [q["question"] for q in desk.pick(self.found, {self.found[0]["id"]})])

    def test_the_panel_gets_every_question_in_the_desks_order(self):
        ranked = desk.order(self.found, active={"b"})
        self.assertEqual(ranked[0]["floor"], "b")
        self.assertEqual(len(ranked), len(self.found))
        self.assertIn("merge? | yes | no", [r["text"] for r in ranked])

    def test_a_question_or_to_do_keeps_the_time_it_was_first_seen(self):
        ids = ["x1", "x2"]
        self.assertEqual(desk.raised(self.factory, ids, 100), {"x1": 100, "x2": 100})
        self.assertEqual(desk.raised(self.factory, ids + ["x3"], 200), {"x1": 100, "x2": 100, "x3": 200})
        self.assertEqual(desk.raised(self.factory, ["x3"], 300), {"x3": 200})  # answered ones are forgotten
        self.assertEqual(json.loads((self.factory / "state" / "raised.json").read_text()), {"x3": 200})  # and kept on disk

    def test_active_floors_and_critical_questions_come_first(self):
        def q(key, floor, text, asker="ba"):
            return {"id": key, "floor": floor, "from": asker, "question": text, "choices": []}
        found = [q("1", "off", "Security hole in production?"), q("2", "on", "EPIC-5: which colour?"), q("3", "on", "Which name?"),
                 q("4", "on", "Merge !3?", "manager"), q("5", "on", "CORS lets any site in. Fix now?", "sec")]
        self.assertEqual([x["id"] for x in desk.pick(found, set(), active={"on"}, count=5)], ["5", "4", "3", "2", "1"])

    def test_an_answer_reaches_the_asker_and_ticks_the_question(self):
        told = []
        self.assertTrue(desk.record(self.factory, self.found[0], "x", lambda *a: told.append(a) or True, 0))
        self.assertEqual(told[0][0], "a-ba")
        self.assertIn("Answer: x", Path(told[0][1].removeprefix("ANSWER ")).read_text())
        self.assertIn("- [x] ba: one?", (self.factory / "state" / "a" / "questions.md").read_text())

    def test_a_question_nobody_could_hear_the_answer_to_stays_open(self):
        self.assertFalse(desk.record(self.factory, self.found[0], "x", lambda *a: False, 0))
        self.assertIn("- [ ] ba: one?", (self.factory / "state" / "a" / "questions.md").read_text())


    def test_the_panel_sends_without_answering_a_prompt(self):
        # tell() refuses an agent showing a prompt, so nothing is ticked and the message is kept
        self.assertFalse(desk.post(self.factory, "a", "an idea", lambda *a: False, 0))
        told = []
        self.assertTrue(desk.post(self.factory, "a", "an idea", lambda *a: told.append(a) or True, 0))
        self.assertEqual(told[0][0], "a-manager")
        self.assertIn("an idea", Path(told[0][1].removeprefix("INBOX ")).read_text())

    def test_dismissing_tells_the_asker_but_closes_either_way(self):
        told = []
        self.assertTrue(desk.dismiss(self.factory, self.found[0], lambda *a: told.append(a) or True, 0))
        self.assertEqual(told[0][0], "a-ba")
        self.assertIn("No answer is coming", Path(told[0][1].removeprefix("DISMISSED ")).read_text())
        self.assertFalse(desk.dismiss(self.factory, self.found[1], lambda *a: False, 0))
        self.assertEqual([q["question"] for q in desk.questions(self.factory, ["a"])], [])

    def test_out_of_date_tells_the_manager_logs_age_and_closes(self):
        told = []
        self.assertFalse(desk.out_of_date(self.factory, self.found[0], lambda *a: False, 1000))
        self.assertFalse((self.factory / "state" / "stale.jsonl").exists())
        self.assertEqual(len(desk.questions(self.factory, ["a"])), 2)
        self.assertTrue(desk.out_of_date(self.factory, self.found[0], lambda *a: told.append(a) or True, time.time() + 90))
        self.assertEqual(told[0][0], "a-manager")
        self.assertTrue(told[0][1].startswith("STALE "))
        row = json.loads((self.factory / "state" / "stale.jsonl").read_text())
        self.assertEqual((row["floor"], row["from"], row["question"]), ("a", self.found[0]["from"], self.found[0]["question"]))
        self.assertGreaterEqual(row["age_s"], 90)
        self.assertNotIn(self.found[0]["id"], [q["id"] for q in desk.questions(self.factory, ["a"])])

    def test_a_box_is_out_of_date_when_a_question_in_it_is_closed(self):
        desk.asked(self.factory, [q["id"] for q in self.found[:2]])
        self.assertFalse(desk.stale(self.factory, self.found))
        self.assertTrue(desk.stale(self.factory, self.found[1:]))
        desk.asked(self.factory, [])
        self.assertFalse(desk.stale(self.factory, []))


class Todo(unittest.TestCase):
    def setUp(self):
        self.factory = Path(tempfile.mkdtemp())
        self.state = self.factory / "state" / "a"
        self.state.mkdir(parents=True)

    def test_a_todo_follows_the_template(self):
        self.assertIsNone(todo.template("Log in to GitHub"))
        self.assertIsNone(todo.template("Log in to GitHub | CI waits | run gh auth login"))  # no way to tell it is done
        self.assertEqual(todo.template("Log in to  GitHub | CI waits | run gh auth login | gh auth status names you"),
                         "Log in to GitHub | CI waits | run gh auth login | gh auth status names you")

    def test_a_file_in_a_todo_is_named_in_full_and_exists(self):
        draft = self.state / "draft.md"
        text = "Post the draft | PR waits | paste factory/state/a/draft.md | it is on the PR"
        self.assertRaises(ValueError, todo.template, text, self.factory)
        draft.write_text("hello")
        self.assertIn(f"paste {draft} |", todo.template(text, self.factory))
        self.assertIn(f"paste {draft} |", todo.template(text.replace("factory/state/a/draft.md", str(draft)), self.factory))

    def test_a_file_in_a_question_is_named_in_full(self):
        with tempfile.TemporaryDirectory() as tmp:
            factory = Path(tmp)
            (factory / "a.md").write_text("x")
            self.assertEqual(todo.full_paths("Read factory/a.md first?", factory), f"Read {factory}/a.md first?")
            with self.assertRaises(ValueError):
                todo.full_paths("Read factory/missing.md?", factory)

    def test_sending_a_todo_again_replaces_its_wording(self):
        todo.add(self.state, "dev", "Open the PR | releases wait | the link | merged")
        self.assertFalse(todo.add(self.state, "dev", "Open the PR | releases wait | better steps | merged"))  # parking keeps it
        self.assertTrue(todo.add(self.state, "dev", "Open the PR | releases wait | better steps | merged", update=True))
        self.assertEqual((self.state / "todos.md").read_text(), "- [ ] dev: Open the PR | releases wait | better steps | merged\n")

    def test_an_obvious_task_is_told_from_a_decision(self):
        for task in ("Task for you: on PR #136, ask the commenter for the model | Asked | Drop it",
                     "Set up gh for Lamp: run 'brew install gh'. Done? | Done | Not yet",
                     "Open and merge a PR for the commitlint fix at https://x.test/pull/new/fix? | Opened and merged | Leave it",
                     "Did you add the secret in GitLab? | Done | Not yet"):
            self.assertTrue(todo.is_task(task), task)
        for decision in ("Merge infrastructure !1 once green? | I'll merge it | Hold it", "Which database? | Postgres | SQLite",
                         "Open data download: which facts go in it? | All | Some"):
            self.assertFalse(todo.is_task(decision), decision)

    def test_what_is_on_the_list_is_not_asked_again(self):
        self.assertTrue(todo.add(self.state, "dev", "Open the commitlint PR on GitHub | releases wait | use the pull/new link"))
        self.assertTrue(todo.listed(self.state, "Open the commitlint PR on GitHub?"))
        self.assertTrue(todo.listed(self.state, "Please open a PR | https://x.test/pull/new/fix") is None)
        self.assertFalse(todo.add(self.state, "manager", "Open the commitlint PR on Github | still waiting | link"))
        self.assertIsNone(todo.listed(self.state, "Which colour should the button be?"))

    def test_park_moves_a_question_and_done_tells_the_asker(self):
        (self.state / "questions.md").write_text("- [ ] dev: Log in to gh? | Yes | No\n")
        q = desk.questions(self.factory, ["a"])[0]
        desk.park(self.factory, q)
        self.assertEqual(desk.questions(self.factory, ["a"]), [])
        item = desk.todos(self.factory, ["a"])[0]
        self.assertEqual((item["from"], item["text"].split(" | ")[0]), ("dev", "Log in to gh?"))
        self.assertTrue(todo.listed(self.state, "Log in to gh?"))
        # a parked question reads like any to-do: what, why, steps, done when
        what, why, steps, done = item["text"].split(" | ")
        self.assertIn("dev", why)
        self.assertIn("Yes / No", steps)
        self.assertTrue(steps.startswith("1) ") and "2) " in steps)
        self.assertTrue(done)
        told = []
        self.assertTrue(desk.reply(self.factory, item, "Which repo?", lambda *a: told.append(a) or True, 0))
        self.assertEqual(desk.todos(self.factory, [item["floor"]])[0]["id"], item["id"])  # a message leaves it open
        self.assertIn("MESSAGE ", told[-1][1])
        self.assertIn("stays on their list", told[-1][1])
        told.clear()
        self.assertTrue(desk.finish(self.factory, item, "", lambda *a: told.append(a) or True, 0))
        self.assertTrue(told[0][1].startswith("DONE "))
        self.assertEqual(desk.todos(self.factory, ["a"]), [])


class Say(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.box = Path(d.name) / "outbox.json"
        self.states, self.sent = {"a-manager": "blocked", "a-dev": "idle"}, []
        self.how = dict(state=self.states.get, put=lambda *m: self.sent.append(m) or True, box=self.box)

    def test_nothing_is_typed_into_a_prompt_and_it_goes_later(self):
        self.assertTrue(say.send("a-manager", "REPORT dev done", **self.how))
        self.assertEqual(self.sent, [])
        say.flush(**self.how)
        self.assertEqual(self.sent, [])
        self.states["a-manager"] = "idle"
        say.flush(**self.how)
        self.assertEqual(self.sent, [("a-manager", "REPORT dev done")])
        say.flush(**self.how)
        self.assertEqual(len(self.sent), 1)

    def test_a_free_agent_gets_it_now_and_a_missing_one_does_not(self):
        self.assertTrue(say.send("a-dev", "NEXT", **self.how))
        self.assertFalse(say.send("a-sup", "NEXT", **self.how))
        self.assertEqual(self.sent, [("a-dev", "NEXT")])


class Health(unittest.TestCase):
    def test_only_a_question_asking_to_merge_names_a_request(self):
        self.assertEqual(health.asks_merge("Merge !76 (ways-of-working docs)? | Yes | No"), (None, "76"))
        self.assertEqual(health.asks_merge("OK to merge backend !12?"), ("backend", "12"))
        self.assertEqual(health.asks_merge("Shall I merge PR #125 | Yes"), (None, "125"))
        for other in ("!45 merged: deploy it now?", "Merge !1 and !2 together?", "Which colour? | Merge !3",
                      "Do not merge yet: does !9 need a flag?"):
            self.assertIsNone(health.asks_merge(other), other)

    def test_two_questions_on_one_topic_are_not_asked_twice(self):
        qs = [{"id": "1", "floor": "a", "from": "ba", "question": "Lamp triage: what should run the daily check? | A | B"},
              {"id": "2", "floor": "a", "from": "ba", "question": "Lamp triage: what time should the daily check run? | Early | Late"}]
        found = health.findings([{"id": "a"}], set(), qs, {"1": 0, "2": 0}, {}, {"a": "steady"}, now=0)
        self.assertNotIn("asked twice", "\n".join(found))

    def test_what_a_floor_check_finds(self):
        floors = [{"id": "a", "path": "/x", "roles": ["DEV", "BA"]}]
        qs = [{"id": "1", "floor": "a", "from": "dev", "question": "Can I have the staging database password?"},
              {"id": "2", "floor": "a", "from": "qa", "question": "Can I have a staging database password?"}]
        found = health.findings(floors, {"a-manager", "a-dev"}, qs, {"1": 0, "2": 100 * 3600}, {"a": ["main is failing"]},
                                {"a": "steady"}, now=100 * 3600)
        text = "\n".join(found)
        for part in ("no SEC", "no QA", "a-ba is not running", "asked twice", "waiting over 2 days", "main is failing"):
            self.assertIn(part, text)
        refused = [{"t": t, "agent": "front-desk", "why": "one call only"} for t in (0, 200000, 200001)]
        self.assertEqual(health.findings([], set(), [], {}, {}, {}, 200002, refused[:2]), [])  # once today
        self.assertEqual(health.findings([], set(), [], {}, {}, {}, 200002, refused),
                         ["front-desk: refused more than once today: one call only"])
        off = health.findings(floors, set(), qs, {}, {}, {"a": "off"}, now=0)
        self.assertIn("a: off, with 2 questions waiting", off)
        self.assertNotIn("not running", "\n".join(off))


class Drop(unittest.TestCase):
    def test_an_agent_replaces_its_own_listed_items(self):
        with tempfile.TemporaryDirectory() as d:
            state = Path(d)
            (state / "questions.md").write_text("- [ ] ba: MV-100 sizes? | A\n- [ ] dev: MV-100 tests?\n- [ ] ba: Other?\n")
            (state / "todos.md").write_text("- [ ] ba: MV-100 syrup price | why | 1) a | done\n")
            self.assertEqual(todo.drop(state, "ba", "mv-100"), 2)
            self.assertIn("- [x] ba: MV-100 sizes?", (state / "questions.md").read_text())
            self.assertIn("- [ ] dev: MV-100 tests?", (state / "questions.md").read_text())
            self.assertIn("- [x] ba: MV-100 syrup", (state / "todos.md").read_text())
            self.assertEqual(todo.drop(state, "manager", "mv-100"), 1)  # the manager may tidy anyone's
            self.assertEqual(todo.drop(state, "ba", "  "), 0)


class RedFirst(unittest.TestCase):
    def test_red_floors_go_first_by_weight(self):
        floors = {"a": {"weight": 1}, "b": {"weight": 3}, "c": {"weight": 2}, "d": {}}
        self.assertEqual(timer.order(floors, {}), ["b", "c", "a", "d"])
        self.assertEqual(timer.order(floors, {"a": ["x"], "c": ["y"]}), ["c", "a", "b", "d"])

    def test_a_red_floor_is_told_to_fix_it(self):
        self.assertEqual(timer.nudge([]), "NEXT")
        self.assertEqual(timer.nudge(["app: PR #1 is failing"]), "CI app: PR #1 is failing. Fix this before any new work.")

    def test_a_new_limit_window_drops_the_back_off_once(self):
        histories = {"a": {"at": 50, "misses": 3, "handled": True}}
        self.assertFalse(timer.refreshed(histories, 100, 60))
        self.assertTrue(timer.refreshed(histories, 100, 101))  # nobody has reported the new window yet
        self.assertEqual(histories["a"], {"handled": True})
        self.assertFalse(timer.refreshed(histories, 100, 161))


class Board(unittest.TestCase):
    def test_reads_tickets_and_sorts_them_into_three(self):
        ticket = board.ticket("---\nid: AB-1\ntitle: \"Say hello\"\nstatus: review\n---\n## Why\n")
        self.assertEqual(ticket, {"id": "AB-1", "title": "Say hello", "status": "review"})
        self.assertIsNone(board.ticket("# A template\nstatus: todo\n"))
        for status, column in (("idea", "todo"), ("ready", "todo"), ("in-progress", "doing"), ("review", "doing"),
                               ("done", "done"), ("Done 2026-12-01", "done"), ("cancelled", None)):
            self.assertEqual(board.column(status), column, status)

    def test_reads_the_factorys_own_backlog(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tickets").mkdir()
            (Path(tmp) / "tickets" / "BL-001.md").write_text("---\nid: BL-001\ntitle: A\nstatus: check\npriority: 3\n---\n")
            got = board.own_tickets(Path(tmp))
        self.assertEqual([(t["id"], t["priority"], board.column(t["status"])) for t in got], [("BL-001", "3", "todo")])


class Setup(unittest.TestCase):
    def test_fills_paths_and_keeps_what_is_yours(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve() / "copy"
            here = Path(__file__).resolve().parent
            shutil.copytree(here / "examples", repo / "factory" / "examples")
            shutil.copy(here / "setup.sh", repo / "factory")
            run = lambda: subprocess.run(["sh", str(repo / "factory" / "setup.sh")], check=True, capture_output=True)
            run()
            for made in ("claude-hooks.json", "front-desk-hooks.json", "layouts/factory.json"):
                text = (repo / "factory" / made).read_text()
                self.assertNotIn("__REPO__", text)
                self.assertIn(str(repo), text)
            floors = repo / "factory" / "my" / "floors.json"
            floors.write_text('{"floors": []}')
            run()
            self.assertEqual(floors.read_text(), '{"floors": []}')


class Profile(unittest.TestCase):
    def test_goes_to_those_who_suggest_work_and_nobody_else(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp).resolve()
            here = Path(__file__).resolve().parent
            factory = tmp / "copy" / "factory"
            shutil.copytree(here, factory, ignore=shutil.ignore_patterns("my", "state", "inbox", "mods", "__pycache__"))
            (factory / "my").mkdir()
            (factory / "my" / "profile.md").write_text("Wants to learn Rust.\n")
            project = tmp / "project"
            subprocess.run(["git", "init", "-q", "-b", "main", str(project)], check=True)
            subprocess.run(["git", "-C", str(project), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q",
                            "--allow-empty", "-m", "x"], check=True)
            (factory / "my" / "floors.json").write_text(json.dumps({"floors": [
                {"id": "toy", "name": "Toy", "path": str(project), "local": True, "roles": ["DEV", "BA", "RES"]},
                {"id": "own", "name": "Own", "path": str(project), "local": True, "roles": ["DEV"], "under_building": True}]}))
            hc = tmp / ".local" / "bin" / "hc"
            hc.parent.mkdir(parents=True)
            hc.write_text('#!/bin/sh\n[ "$1" = run ] || exit 1\nfor a; do printf "%s\\n" "$a"; done >"$HOME/run-$5"\n')
            hc.chmod(0o755)
            for floor in ("toy", "own"):
                subprocess.run(["sh", str(factory / "start-floor.sh"), floor], check=True, capture_output=True,
                               env={"HOME": str(tmp), "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"})
            for name, under in (("own-dev", True), ("own-manager", True), ("toy-dev", False)):
                self.assertEqual("under the building manager" in (tmp / f"run-{name}").read_text(), under, name)
            for name, told in (("ba", True), ("res", True), ("manager", True), ("dev", False)):
                self.assertEqual("Wants to learn Rust." in (tmp / f"run-toy-{name}").read_text(), told, name)
            mgr = (tmp / "run-toy-manager").read_text()  # the manager is told who is on its floor
            self.assertIn("toy-dev toy-ba toy-res", mgr)
            self.assertNotIn("toy-ux", mgr)


if __name__ == "__main__":
    unittest.main()


class Permit(unittest.TestCase):
    """One-time permissions: the human allows one exact command, once."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.factory = Path(self.dir.name)
        self.addCleanup(self.dir.cleanup)
        self.command = "git push --force-with-lease=pre-125:abc origin pre-125"

    def ask(self, command=None):
        return permit.ask(self.factory, "lamp", command or self.command, "commit lint fails", now=1000)

    def question(self):
        return desk.questions(self.factory, ["lamp"])[-1]

    def test_the_question_shows_the_whole_command(self):
        self.ask("make deploy | tee log")
        q = self.question()
        self.assertIn("make deploy ¦ tee log", q["question"])
        self.assertEqual(q["choices"], ["Allow once", "No"])

    def test_allowed_command_runs_once(self):
        self.ask()
        self.assertFalse(permit.use(self.factory, "lamp", self.command, now=1001), "not yet allowed")
        self.assertTrue(permit.decide(self.factory, self.question(), "Allow once", now=1002))
        self.assertFalse(permit.use(self.factory, "shop", self.command, now=1003))
        self.assertFalse(permit.use(self.factory, "lamp", self.command + " main", now=1003))
        self.assertTrue(permit.use(self.factory, "lamp", self.command, now=1003))
        self.assertFalse(permit.use(self.factory, "lamp", self.command, now=1004))

    def test_permission_lasts_a_day(self):
        self.ask()
        permit.decide(self.factory, self.question(), "Allow once", now=1002)
        self.assertFalse(permit.use(self.factory, "lamp", self.command, now=1002 + 86401))

    def test_only_the_exact_words_allow(self):
        for answer in ("No", "Yes", "Allow once; No", "allow once but not yet"):
            self.ask()
            permit.decide(self.factory, self.question(), answer, now=1002)
            self.assertFalse(permit.use(self.factory, "lamp", self.command, now=1003), answer)

    def test_a_reworded_question_allows_nothing(self):
        self.ask()
        q = self.question()
        forged = {**q, "question": q["question"].replace("pre-125 ", "main ")}
        self.assertFalse(permit.decide(self.factory, forged, "Allow once", now=1002))

    def test_the_app_answer_counts_only_for_the_text_the_human_saw(self):
        self.ask()
        shown = "Lamp: " + self.question()["question"]
        other = {"tool_response": {"answers": {shown.replace("abc", "abd"): "Allow once"}}}
        permit.answered(self.factory, other, {"lamp": "Lamp"}, now=1002)
        self.assertFalse(permit.allowed(self.factory, self.question()))
        permit.answered(self.factory, {"tool_response": {"answers": {shown: "Allow once"}}}, {"lamp": "Lamp"}, now=1002)
        self.assertTrue(permit.allowed(self.factory, self.question()))

    def test_the_front_desk_cannot_answer_for_the_human(self):
        desk_py = f"python3 -I {permit.FACTORY / 'desk.py'}"
        bash = lambda c: permit.check({"tool_name": "Bash", "tool_input": {"command": c}})
        self.assertIsNone(bash(f'{desk_py} answer 0a1b2c3d "yes; and (later) no"'))
        for command in (f"{desk_py} give 0a1b2c3d 'Allow once'", f"{desk_py} next; {desk_py} give 0a 'x'",
                        f'{desk_py} answer 0a "$(touch x)"', f"{desk_py} next > f"):
            self.assertIsNotNone(bash(command), command)
        self.assertIsNotNone(permit.check({"tool_name": "AskUserQuestion", "tool_input": {"answers": {"q": "Allow once"}}}))

    def test_agents_may_ask_but_never_grant(self):
        ask = f"python3 -I {permit.SCRIPT} ask 'make deploy' 'release is due'"
        self.assertIsNone(guard.refusal(ask, True))
        self.assertIsNone(guard.refusal("sed -n 1,80p factory/permit.py", True), "reading it is harmless")
        self.assertIsNotNone(guard.refusal(ask, False))
        for command in (ask + " && make deploy", ask.replace("'make deploy'", '"$(make deploy)"'),
                        f"python3 -I {permit.SCRIPT} answered", "python3 -I factory/desk.py give ab 'Allow once'",
                        "python3 -I factory/desk.py answer ab 'Allow once'", "echo {} > factory/state/permits.json",
                        "python3 -c 'import permit'"):
            self.assertIsNotNone(guard.refusal(command, True), command)

    def test_desk_subcommands_are_refused_only_when_the_script_is_run(self):
        for command in ("python3 -I factory/desk.py give x", "cd d && python3 desk.py answer x",
                        'echo a; sh -c "desk.py dismiss"', "./desk.py give x", "echo a | desk.py answer x"):
            self.assertIsNotNone(guard.refusal(command, False), command)
        for command in ("grep -n 'desk.py give' factory/guard.py",
                        "cat > f <<'EOF'\nusage: desk.py answer <id> <text>\nEOF",
                        'git commit -m "docs: desk.py dismiss usage"'):
            self.assertIsNone(guard.refusal(command, False), command)


class TaskSend(unittest.TestCase):
    def test_a_task_message_is_matched_so_the_budget_can_refuse_it(self):
        found = guard.TASK_SEND.search('hc send bakery-dev "TASK x"')
        self.assertEqual(found.groups(), ("bakery", "dev", None))
        self.assertEqual(guard.TASK_SEND.search("hc send bakery-infra 'TASK CI y'").group(3), "CI ")
        self.assertIsNone(guard.TASK_SEND.search('hc send bakery-dev "FIX x"'))


class AgentSendHeld(unittest.TestCase):
    """An agent's `hc send` while usage is over the setting is kept in the mailbox (FA-021)."""
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.f = Path(d.name)
        (self.f / "state").mkdir()
        self.told = []

    def usage(self, pct):
        (self.f / "state" / "limits.json").write_text(json.dumps({"five_hour": {"used_percentage": pct}}))

    def send(self, to, text, now=1):
        return guard.held_send(f'hc send {to} "{text}"', "a-dev", self.f, now)

    def test_over_the_limit_a_send_is_stored_and_refused_with_the_not_an_error_text(self):
        self.usage(80)
        said = self.send("a-qa", "REVIEW x")
        self.assertIn("Not an error", said)
        self.assertIn("Do not send it again", said)
        held = holding.listing(self.f, ["a"])
        self.assertEqual(len(held), 1)
        self.assertEqual(self.told, [])

    def test_exempt_kinds_and_supervisors_go_through(self):
        self.usage(80)
        for to, text in (("a-dev", "TASK CI x"), ("a-dev", "FIX x: red"), ("a-manager", "HUMAN DIRECTION x"),
                         ("building-manager", "REPORT"), ("building-care", "x")):
            self.assertIsNone(self.send(to, text), (to, text))
        self.assertEqual(holding.listing(self.f, ["a"]), [])

    def test_under_the_limit_and_non_sends_are_untouched(self):
        self.usage(50)
        self.assertIsNone(self.send("a-qa", "REVIEW x"))
        self.usage(80)
        self.assertIsNone(guard.held_send("ls", "a-dev", self.f, 1))
        self.assertIsNone(guard.held_send('hc send a-qa "x"', "", self.f, 1))  # not an agent

    def test_release_follows_send_order_and_the_panel_lists_it(self):
        self.usage(80)
        for i, now in enumerate((5, 5, 6)):  # two in the same second
            self.send("a-qa", f"M{i}", now)
        self.assertEqual(len(replies.listing(self.f, ["a"])), 3)
        self.assertTrue(all(i["held"] for i in replies.listing(self.f, ["a"])))
        tell = lambda to, message: self.told.append((to, message)) or True
        self.assertEqual(holding.sweep(self.f, {"a"}, tell), [])
        self.usage(10)
        self.assertEqual(len(holding.sweep(self.f, {"a"}, tell)), 3)
        self.assertEqual(len(self.told), 1)
        self.assertEqual(self.told[0][0], "a-qa")
        self.assertLess(self.told[0][1].index("M0"), self.told[0][1].index("M1"))
        self.assertLess(self.told[0][1].index("M1"), self.told[0][1].index("M2"))
