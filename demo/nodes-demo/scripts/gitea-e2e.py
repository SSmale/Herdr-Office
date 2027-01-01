#!/usr/bin/env python3 -I
"""FA-140: one Gitea floor's whole loop on the demo server, with throwaway tokens it makes itself.

  scripts/gitea-e2e.py [--keep]      stack up (docker compose up); needs python3 only, never a model

Steps: an issue becomes a ticket, a dev opens a pull request, the reviewer comments, the merge is refused for each missing thing
(human approval, red CI, role approval, said which), then every approval and green CI arrive and the manager merges. The floor's
repo is `factory/e2e-<time>`, made and (without --keep) deleted here. Demo accounts only: root = the human, person1 = the dev,
person2 = the reviewer / bot that comments `approved-by: <role>`. Tokens are made, used in memory and deleted; none is printed or stored.
Exit 0 only if every step held. Findings (FA-140): the node's tea 0.9.2 needs GOGC=off and has no `api`; this script uses the REST API."""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "factory"))
import gitea_review as review  # noqa: E402
import gitea_tickets as tickets  # noqa: E402
import merge_rules as rules  # noqa: E402

BASE = None  # use_demo_stack()
ORG, REPO = "factory", f"e2e-{int(time.time())}"
FAILS = []


def call(who, method, path, data=None, ok=(200, 201, 204)):
    """who = (user, secret): a token (str starting 't:') or the demo password. Returns parsed JSON or None; raises on others."""
    user, secret = who
    auth = f"token {secret[2:]}" if secret.startswith("t:") else "Basic " + base64.b64encode(f"{user}:{secret}".encode()).decode()
    req = urllib.request.Request(BASE + path, method=method, data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Authorization": auth, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read()
            return json.loads(body) if body else None
    except urllib.error.HTTPError as e:
        if e.code in ok:
            return None
        raise SystemExit(f"{method} {path}: HTTP {e.code} {e.read()[:200]!r}")
    except OSError as e:
        raise SystemExit(f"the demo Gitea is not reachable at {BASE}: {e}")


def step(name, cond, detail=""):
    print(("ok    " if cond else "FAIL  ") + name + (f": {detail}" if detail else ""))
    if not cond:
        FAILS.append(name)


def token(user):
    who = (user, "toor")
    try:
        call(who, "DELETE", f"/users/{user}/tokens/e2e")
    except SystemExit:
        pass
    t = call(who, "POST", f"/users/{user}/tokens", {"name": "e2e", "scopes": ["all"]})
    return (user, "t:" + t["sha1"])


def verdict(floor, human, ci_statuses, pr_n, dev, bot):
    revs = call(human, "GET", f"/repos/{ORG}/{REPO}/pulls/{pr_n}/reviews") or []
    coms = call(human, "GET", f"/repos/{ORG}/{REPO}/issues/{pr_n}/comments") or []
    approved = rules.approvals_from(revs, coms, {bot[0]}, {human[0]})
    gaps = rules.missing(floor, "fix", approved, rules.ci_state(ci_statuses))
    return approved, gaps


def use_demo_stack():
    """The project and Gitea port demo.sh would use, and its refusals (demo-only.sh)."""
    global BASE
    r = subprocess.run(["sh", "-c", '. scripts/demo-only.sh; echo "$DEMO_GITEA"'], cwd=ROOT / "demo/nodes-demo", stdout=subprocess.PIPE, text=True)
    if r.returncode:
        sys.exit(r.returncode)
    BASE = f"http://localhost:{r.stdout.strip()}/api/v1"


def main():
    use_demo_stack()
    root = ("root", "toor")
    dev, bot = token("person1"), token("person2")
    floor = {"id": "e2e", "gitea": True}
    try:
        call(root, "POST", f"/orgs/{ORG}/repos", {"name": REPO, "private": True, "auto_init": True, "default_branch": "main"})
        for u in ("person1", "person2"):
            call(root, "PUT", f"/repos/{ORG}/{REPO}/collaborators/{u}", {"permission": "write"})
        # protect main: no pushes, only root merges (the merge rule never reads this, it only reports it)
        call(root, "POST", f"/repos/{ORG}/{REPO}/branch_protections", {"branch_name": "main", "enable_push": False,
             "enable_merge_whitelist": True, "merge_whitelist_usernames": ["root"]})
        prot = call(root, "GET", f"/repos/{ORG}/{REPO}/branch_protections/main")
        step("main is protected on the server", rules.protection_known(prot) is True)
        step("protection unknown is 'cannot tell', not a pass", rules.protection_known({"message": "x"}) is None)

        # 1. an issue becomes a ticket
        for lab in ("status/ready", "priority/1"):
            call(root, "POST", f"/repos/{ORG}/{REPO}/labels", {"name": lab, "color": "#00aabb"})
        labs = {l["name"]: l["id"] for l in call(root, "GET", f"/repos/{ORG}/{REPO}/labels")}
        issue = call(root, "POST", f"/repos/{ORG}/{REPO}/issues", {"title": "E2E-1: add notes", "body": "Add a notes file.",
                     "labels": [labs["status/ready"], labs["priority/1"]]})
        text = tickets.from_issue(issue)
        step("the issue reads as a ticket with its labels", "status: ready" in text and "priority: 1" in text, text.splitlines()[1])

        # 2. dev branch and pull request, `Author:` line
        call(dev, "POST", f"/repos/{ORG}/{REPO}/branches", {"new_branch_name": "dev-1", "old_branch_name": "main"})
        call(dev, "POST", f"/repos/{ORG}/{REPO}/contents/notes.txt", {"branch": "dev-1", "message": "feat: notes",
             "content": base64.b64encode(b"hello\n").decode()})
        pr = call(dev, "POST", f"/repos/{ORG}/{REPO}/pulls", {"title": "E2E-1: add notes", "head": "dev-1", "base": "main",
                  "body": f"Closes #{issue['number']}\nAuthor: DEV"})
        n, sha = pr["number"], pr["head"]["sha"]
        step("a dev opened a pull request", bool(n), f"#{n}")
        step("the author line names the dev", review.author_dev(pr, ["DEV", "DEV2"]) == "DEV")

        # 3. the reviewer comments (never approves)
        payload = review.review_payload([{"path": "notes.txt", "line": 1, "body": "[agent] fine"}], "looks good")
        call(bot, "POST", f"/repos/{ORG}/{REPO}/pulls/{n}/reviews", payload)
        revs = call(root, "GET", f"/repos/{ORG}/{REPO}/pulls/{n}/reviews")
        step("the reviewer's comment review is not an approval", all(r["state"] != "APPROVED" for r in revs))

        stat = lambda state: call(root, "POST", f"/repos/{ORG}/{REPO}/statuses/{sha}", {"state": state, "context": "e2e"})
        statuses = lambda: (call(root, "GET", f"/repos/{ORG}/{REPO}/commits/{sha}/status") or {}).get("statuses") or []  # latest per context

        # 4. each missing thing stops the merge and says which
        stat("failure")
        ap, gaps = verdict(floor, root, statuses(), n, root, bot)
        step("red CI, no human, no QA: stopped, says each", set(gaps) == {"the human's approval", "approval from QA", "CI is red"}, "; ".join(gaps))
        call(root, "POST", f"/repos/{ORG}/{REPO}/pulls/{n}/reviews", {"event": "APPROVED", "body": "ok"})
        stat("success")
        ap, gaps = verdict(floor, root, statuses(), n, root, bot)
        step("human and green CI but no role approval: stopped", gaps == ["approval from QA"], "; ".join(gaps))
        call(root, "POST", f"/repos/{ORG}/{REPO}/issues/{n}/comments", {"body": "approved-by: QA"})
        ap, gaps = verdict(floor, root, statuses(), n, root, bot)
        step("a human's `approved-by` comment is only advice", gaps == ["approval from QA"], "; ".join(gaps))
        call(bot, "POST", f"/repos/{ORG}/{REPO}/issues/{n}/comments", {"body": "[agent] checked\napproved-by: QA"})
        ap, gaps = verdict(floor, root, statuses(), n, root, bot)
        step("every approval and green CI: allowed", not gaps and ap == ["HUMAN", "QA"], str(ap))

        # 5. the manager merges (the dev's token must not)
        try:
            call(dev, "POST", f"/repos/{ORG}/{REPO}/pulls/{n}/merge", {"Do": "merge"})
            step("the dev's token cannot merge", False)
        except SystemExit:
            step("the dev's token cannot merge", True)
        for _ in range(10):  # Gitea answers 405 "try again later" while it checks the merge
            try:
                call(root, "POST", f"/repos/{ORG}/{REPO}/pulls/{n}/merge", {"Do": "merge"})
                break
            except SystemExit:
                time.sleep(1)
        step("the pull request is merged", call(root, "GET", f"/repos/{ORG}/{REPO}/pulls/{n}")["merged"] is True)
        call(root, "PATCH", f"/repos/{ORG}/{REPO}/issues/{issue['number']}", {"state": "closed"})
        step("the closed issue reads as done", "status: done" in tickets.from_issue(call(root, "GET", f"/repos/{ORG}/{REPO}/issues/{issue['number']}")))
    finally:
        if "--keep" not in sys.argv:
            try:
                call(root, "DELETE", f"/repos/{ORG}/{REPO}")
            except SystemExit:
                pass
        for u, who in (("person1", dev), ("person2", bot)):
            try:
                call((u, "toor"), "DELETE", f"/users/{u}/tokens/e2e")
            except SystemExit:
                pass
    print("passed" if not FAILS else f"FAILED: {', '.join(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
