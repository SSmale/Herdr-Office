#!/usr/bin/env python3
"""The tester's approval of a merge request's latest commit: `signoff.py <group/project> <number> <commit tested>`.

GitLab will not let the account that opened a request approve it, and the agents share that account, so the
approval is recorded here. guard.py allows the merge only while the commit is the one signed off.
"""
import json
import subprocess
import sys
from pathlib import Path

FILE = Path(__file__).resolve().parent / "state" / "signoffs.json"


def latest(repo, number, cwd="."):
    out = subprocess.run(["glab", "api", f"projects/{repo.replace('/', '%2F')}/merge_requests/{number}"], cwd=cwd,
                         capture_output=True, text=True, timeout=30)
    return json.loads(out.stdout)["sha"] if out.returncode == 0 else None


def is_head(tested, head):
    """Whether the commit the tester ran is still the latest."""
    return len(tested) >= 7 and head.startswith(tested)


def records(file=FILE):
    return json.loads(file.read_text()) if file.exists() else {}


def signed(repo, number, sha, file=FILE):
    return bool(sha) and records(file).get(f"{repo}!{number}") == sha


def sign(repo, number, sha, file=FILE):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps({**records(file), f"{repo}!{number}": sha}, indent=1) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("signoff.py <group/project> <number> <commit tested>: git rev-parse HEAD in what you ran")
    repo, number, tested = sys.argv[1], sys.argv[2].lstrip("!"), sys.argv[3]
    sha = latest(repo, number)
    if not sha:
        sys.exit(f"could not read {repo}!{number}")
    if not is_head(tested, sha):
        sys.exit(f"not signed off: {repo}!{number} is now at {sha[:8]}, not the commit you tested; test it again")
    sign(repo, number, sha)
    print(f"signed off {repo}!{number} at {sha[:8]}")
