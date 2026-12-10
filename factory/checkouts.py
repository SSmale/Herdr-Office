#!/usr/bin/env python3
"""Keeps the human's own checkout of every floor on its main branch and up to date, using no tokens.

It only does what loses nothing: fetch, fast-forward, and leaving a finished branch with no changed files. Anything
else (work in the way, commits that are nowhere else) is left as it is and told to the floor's manager once.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves it out
import say

FACTORY = Path(__file__).resolve().parent


def git(folder, *args):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_SSH_COMMAND": "ssh -o BatchMode=yes"}  # never wait for a password
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, timeout=120, env=env)


def out(folder, *args):
    got = git(folder, *args)
    return got.stdout.strip() if got.returncode == 0 else ""


def tidy(folder):
    """Brings the checkout to an up-to-date main branch. None when it is fine, else what is in the way."""
    if not out(folder, "remote"):
        return None  # local only: nothing to be out of step with
    if git(folder, "fetch", "-q", "--prune", "origin").returncode:
        return "git fetch fails (login or network)"
    heads = [out(folder, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").removeprefix("origin/"), "main", "master"]
    main = next((h for h in heads if h and out(folder, "rev-parse", "-q", "--verify", f"origin/{h}")), None)
    if not main:
        return None
    branch = out(folder, "symbolic-ref", "--short", "-q", "HEAD")
    if branch != main:
        changed = out(folder, "status", "--porcelain", "--untracked-files=no")
        merged = git(folder, "merge-base", "--is-ancestor", "HEAD", f"origin/{main}").returncode == 0
        if changed or not merged or git(folder, "switch", "-q", main).returncode:
            why = [f"{len(changed.splitlines())} changed files"] if changed else []
            why += [] if merged else [f"commits that are not on {main}"]
            return f"on {branch or 'no branch'}, not {main}" + (f": {' and '.join(why)}" if why else "")
    ahead, behind = (int(n) for n in out(folder, "rev-list", "--left-right", "--count", f"HEAD...origin/{main}").split())
    if ahead:
        if out(folder, "branch", "-r", "--contains", "HEAD"):
            return None  # pushed, waiting for a merge
        return f"{main} has {ahead} commit{'s' * (ahead > 1)} that are nowhere else" + (f" and is {behind} behind" if behind else "")
    if behind and git(folder, "merge", "-q", "--ff-only", f"origin/{main}").returncode:
        return f"{main} is {behind} behind and local changes block the update"
    return None


def news(found, before):
    """The floors to tell: those with something in the way that they have not been told."""
    return [floor for floor, problems in found.items() if problems and problems != before.get(floor)]


def main():
    floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
    found = {}
    for f in floors:
        if not f.get("path"):
            continue
        found[f["id"]] = []
        for folder in [Path(f["path"]) / r for r in f.get("repos", [])] or [Path(f["path"])]:
            if (folder / ".git").exists():
                try:
                    problem = tidy(folder)
                except subprocess.TimeoutExpired:
                    problem = "git takes too long"
                if problem:
                    found[f["id"]].append(f"{folder}: {problem}")
    saved = FACTORY / "state" / "checkouts.json"
    try:
        before = json.loads(saved.read_text())
    except (OSError, ValueError):
        before = {}
    for floor in news(found, before):
        try:
            say.keep(f"{floor}-manager", "CHECKOUT " + "; ".join(found[floor]))
        except (OSError, subprocess.SubprocessError) as error:
            print(floor, error, flush=True)
    saved.parent.mkdir(exist_ok=True)
    saved.write_text(json.dumps(found, indent=2))
    for floor, problems in found.items():
        for line in problems:
            print(floor, line)


if __name__ == "__main__":
    main()
