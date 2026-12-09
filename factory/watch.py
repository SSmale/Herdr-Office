#!/usr/bin/env python3
"""Watches a merge request so the manager need not. Run from the project: `watch.py <floor> <number>`.

Returns at once. Sends the manager `PIPELINE !<n> success|failed` when the pipeline ends, then waits for the merge
and tells the human (panel note and a Mac notification).
"""
import json
import subprocess
import sys
import time
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(FACTORY))  # run with -I, which leaves it out
import say  # noqa: E402


def from_github(pr):
    """A `gh pr view` in the shape of a GitLab merge request."""
    results = [c.get("conclusion") or c.get("state") or "" if c.get("status", "COMPLETED") == "COMPLETED" else "" for c in pr.get("statusCheckRollup") or []]
    status = ("running" if any(r in ("", "PENDING", "EXPECTED") for r in results) else
              "success" if all(r in ("SUCCESS", "NEUTRAL", "SKIPPED") for r in results) else "failed")
    sha = pr.get("headRefOid")
    return {"state": "opened" if pr.get("state") == "OPEN" else str(pr.get("state", "")).lower(), "title": pr.get("title", ""), "sha": sha,
            "head_pipeline": {"id": sha, "sha": sha, "status": status} if results else None}


def on_github():
    out = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True, timeout=30)
    return "github.com" in out.stdout


def merge_request(number, repo=None):
    if on_github():
        out = subprocess.run(["gh", "pr", "view", str(number), "--json", "state,title,headRefOid,statusCheckRollup", *(["-R", repo] if repo else [])],
                             capture_output=True, text=True, timeout=60)
        return from_github(json.loads(out.stdout)) if out.returncode == 0 else {}
    project = repo.replace("/", "%2F") if repo else ":id"
    out = subprocess.run(["glab", "api", f"projects/{project}/merge_requests/{number}"], capture_output=True, text=True, timeout=60)
    return json.loads(out.stdout) if out.returncode == 0 else {}


def tell(floor, text, who="manager"):
    """Falls back to the manager when that colleague is not running."""
    if not say.send(f"{floor}-{who}", text) and who != "manager":
        tell(floor, text)


def tell_human(floor, text):
    path = FACTORY / "state" / floor / "notes.md"
    if path.exists() and f"- {text}" in path.read_text().splitlines():
        return  # a second watcher on the same merge request
    with path.open("a") as notes:
        notes.write(f"- {text}\n")
    script = f'display notification {json.dumps(text)} with title "Software factory"'
    subprocess.run(["osascript", "-e", script], capture_output=True)


def watch(floor, number, repo=None, hours=3, every=30):
    told, name = None, f"!{number}" + (f" in {repo}" if repo else "")
    for _ in range(int(hours * 3600 / every)):
        mr = merge_request(number, repo)
        if mr.get("state") == "merged":
            return tell_human(floor, f"merged: {name} {mr.get('title', '')}"[:110])
        if mr.get("state") == "closed":
            return
        head = mr.get("head_pipeline") or {}
        done = head.get("status") in ("success", "failed", "canceled") and head.get("sha") == mr.get("sha")
        now = (head.get("id"), head.get("status"))  # a retried job changes the status of the same pipeline
        if done and told != now:
            told = now
            tell(floor, f"PIPELINE {name} {head['status']}", "manager" if head["status"] == "success" else "sup")
        elif not done:
            told = None
        time.sleep(every)
    tell(floor, f"PIPELINE {name} still not merged after {hours} hours")


def main():
    floor, number = sys.argv[1], sys.argv[2].lstrip("!")
    repo = sys.argv[sys.argv.index("-R") + 1] if "-R" in sys.argv else None
    (FACTORY / "state" / floor).mkdir(parents=True, exist_ok=True)
    if "--foreground" in sys.argv:
        return watch(floor, number, repo)
    if not merge_request(number, repo):
        sys.exit(f"cannot read !{number} with glab or gh: you will not be told, check it yourself")
    subprocess.Popen([sys.executable, "-I", __file__, floor, number, *(["-R", repo] if repo else []), "--foreground"], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"watching !{number}; stop now, you will be told")


if __name__ == "__main__":
    main()
