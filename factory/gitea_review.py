"""Pull request review on a Gitea floor: the reviewer's line comments and one summary, the human's comments reaching the dev.

  gitea_review.py poll <floor>     new human comments on open pull requests go to the dev that should answer them (timer)
  gitea_review.py poll-all         the same for every floor with "gitea": true; the timer runs this every few minutes

The author of a pull request is the dev named by an `Author: DEV<n>` line in its description (the first dev if none).
A comment wakes a role only when it @-mentions it (`@qa`, `@<floor>-qa`) or sits in a review thread on a pull request, which goes to its author dev (a mention in the thread wins); any other comment wakes nobody (FA-141). A review is always posted as
a comment review, never an approval; `may_approve` is the rule that nobody approves the code they wrote.
Agents mark what they post with `[agent]`, so their own text is never sent back as the human's. Polling, no webhook:
the node has no public address. Standard library only; `tea api` does the talking."""
import json
import re
import sys
from pathlib import Path

MARK = "[agent]"
AUTHOR = re.compile(r"^\s*Author:\s*(DEV\d*)\s*$", re.I | re.M)


def author_dev(pr, devs):
    m = AUTHOR.search(pr.get("body") or "")
    dev = m.group(1).upper() if m else ""
    return dev if dev in devs else devs[0]


def tagged(text, devs, floor=""):
    """The dev a comment tags (`@dev2`, `@<floor>-dev2`), if it is one of devs."""
    for m in re.finditer(r"(?<![\w.@])@(?:" + (re.escape(floor.lower()) + "-)?" if floor else ")?") + r"(dev\d*)\b(?!\.)", text or "", re.I):
        if m.group(1).upper() in devs:
            return m.group(1).upper()
    return None


def target(pr, text, devs, floor=""):
    return tagged(text, devs, floor) or author_dev(pr, devs)


def mentioned(text, roles, floor=""):
    """The first role of the floor a comment @-mentions (`@qa`, `@<floor>-qa`), or None."""
    pat = r"(?<![\w.@])@(?:" + (re.escape(floor.lower()) + "-)?" if floor else ")?") + r"([a-z]+\d*)\b(?!\.)"
    for m in re.finditer(pat, text or "", re.I):
        if m.group(1).upper() in roles:
            return m.group(1).upper()
    return None


def route(pr, text, roles, floor="", thread=False):
    """Who a comment wakes (FA-141): the role it @-mentions; else, in a review thread, the pull request's author; else nobody."""
    devs = [x for x in roles if re.fullmatch(r"DEV\d*", x)] or ["DEV"]
    return mentioned(text, roles, floor) or (author_dev(pr, devs) if thread else None)


def may_approve(reviewer, dev, floor):
    """False for the agent that wrote the code: `<floor>-<dev>` is that author."""
    return reviewer.strip().lower() != f"{floor}-{dev}".lower()


def fresh(comments, seen, agents):
    return [c for c in comments if c["id"] not in seen and (c.get("user") or {}).get("login") not in agents
            and not (c.get("body") or "").startswith(MARK)]


def review_payload(findings, summary):
    """The body of a Gitea review: line findings as line comments, the rest and the summary as one body. Never approves."""
    lines = [f for f in findings if f.get("line")]
    loose = [f for f in findings if not f.get("line")]
    body = f"{MARK} {summary}" + "".join(f"\n- {f['path']}: {f['body']}" for f in loose)
    return {"event": "COMMENT", "body": body,
            "comments": [{"path": f["path"], "new_position": f["line"], "body": f["body"]} for f in lines]}


def message(pr, comment):
    return (f"REVIEW {pr.get('html_url', '')}: the human commented: {(comment.get('body') or '').strip()}\n"
            f"Read the pull request ({comment.get('html_url', '')}), fix what is asked, push, and reply on the comment. "
            f"Start your reply with {MARK}.")


def poll(floor, run, deliver, root, agents=("",)):
    """run(argv) -> JSON text from `tea api`; deliver(role, text) tells that dev. Seen comments are kept in root/state/<floor>/review-seen.json."""
    devs = [x for x in floor.get("roles", []) if re.fullmatch(r"DEV\d*", x)] or ["DEV"]
    repo = floor.get("repo", "")
    mark = Path(root) / "state" / floor["id"] / "review-seen.json"
    try:
        seen = set(json.loads(mark.read_text()))
    except (OSError, ValueError):
        seen = set()
    roles = [x.upper() for x in floor.get("roles", [])] or ["DEV"]
    pulls = json.loads(run(["tea", "api", f"repos/{repo}/pulls?state=open"]) or "[]")
    for pr in pulls:
        n = pr["number"]
        batches = [(json.loads(run(["tea", "api", f"repos/{repo}/issues/{n}/comments"]) or "[]"), False)]
        for rv in json.loads(run(["tea", "api", f"repos/{repo}/pulls/{n}/reviews"]) or "[]"):
            batches.append((json.loads(run(["tea", "api", f"repos/{repo}/pulls/{n}/reviews/{rv['id']}/comments"]) or "[]"), True))
        for comments, thread in batches:
            for c in fresh([{**c, "id": f"t{c['id']}"} if thread else c for c in comments], seen, set(agents) - {""}):
                who = route(pr, c.get("body"), roles, floor["id"], thread)
                if who:
                    deliver(who, message(pr, c))
                seen.add(c["id"])
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text(json.dumps(sorted(seen)))


def gitea_floors(floors):
    """The ids of the floors whose repository is on Gitea, local or on a node."""
    return [f["id"] for f in floors if f.get("gitea") is True and f.get("id")]


def main(argv):
    import subprocess
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    factory = Path(__file__).resolve().parent
    if argv[1:2] not in (["poll"], ["poll-all"]) or len(argv) != (3 if argv[1] == "poll" else 2):
        print(__doc__)
        return 2
    try:
        floors = json.loads((factory / "my" / "floors.json").read_text())
    except (OSError, ValueError):
        return 1
    floors = floors if isinstance(floors, list) else floors.get("floors", [])
    if argv[1] == "poll-all":
        for fid in gitea_floors(floors):
            main([argv[0], "poll", fid])
        return 0
    floor = next((f for f in floors if f.get("id") == argv[2]), None)
    if not floor or floor.get("gitea") is not True:
        return 1

    def run(args):
        done = subprocess.run(args, capture_output=True, text=True, timeout=60)
        return done.stdout if done.returncode == 0 else None

    def deliver(role, text):
        subprocess.run(["hc", "send", f"{floor['id']}-{role.lower()}", text], capture_output=True, text=True, timeout=30)

    poll(floor, run, deliver, factory)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
