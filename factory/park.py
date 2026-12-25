#!/usr/bin/env python3
"""Parks what is in the way of the human's own checkout, losing nothing, so the floor manager can keep it clean.

`python3 -I factory/park.py <folder>`: changed and untracked files (not ignored ones) and commits that are nowhere else go
onto a branch `wip/<date>`, then the checkout is on main, brought up to date. A finished branch already merged into
main is deleted. A real conflict (a merge or rebase in progress, unmerged paths) is left as it is and printed as
`CONFLICT <why>`. Never discards, never pushes: the manager pushes the wip branch where its floor may.
"""
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves it out
from checkouts import git, out


class Conflict(str):
    """Why a checkout cannot be parked safely."""


def main_branch(folder):
    heads = [out(folder, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").removeprefix("origin/"), "main", "master"]
    return next((h for h in heads if h and out(folder, "rev-parse", "-q", "--verify", f"origin/{h}")), None)


def free_name(folder, day):
    name, n = f"wip/{day}", 0
    while out(folder, "rev-parse", "-q", "--verify", f"refs/heads/{name}"):
        n += 1
        name = f"wip/{day}-{n:02d}"
    return name


def park(folder, day=None):
    """None when nothing was in the way, the wip branch name when work was parked, a Conflict when it cannot be."""
    folder = Path(folder)
    day = day or date.today().isoformat()
    main = main_branch(folder)
    if not main:
        return Conflict("no main branch on origin")
    gitdir = out(folder, "rev-parse", "--absolute-git-dir")
    for marker in ("MERGE_HEAD", "rebase-merge", "rebase-apply", "CHERRY_PICK_HEAD", "REVERT_HEAD"):
        if gitdir and (Path(gitdir) / marker).exists():
            return Conflict(f"a {marker.lower().replace('_', ' ')} is in progress")
    if out(folder, "diff", "--name-only", "--diff-filter=U"):
        return Conflict("unmerged files")
    branch = out(folder, "symbolic-ref", "--short", "-q", "HEAD")
    dirty = out(folder, "status", "--porcelain")
    unpushed = out(folder, "rev-list", "--count", "HEAD", "--not", f"origin/{main}") != "0"
    if branch and branch != main and not dirty and not unpushed:  # finished and merged
        if git(folder, "switch", "-q", main).returncode:
            return Conflict(f"cannot switch to {main}")
        git(folder, "branch", "-d", branch)
        git(folder, "merge", "-q", "--ff-only", f"origin/{main}")
        return None
    if not dirty and not unpushed and branch == main:
        git(folder, "merge", "-q", "--ff-only", f"origin/{main}")
        return None
    name = free_name(folder, day)
    if git(folder, "switch", "-q", "-c", name).returncode:  # also works on a detached HEAD
        return Conflict(f"cannot create {name}")
    if dirty:
        if git(folder, "add", "-A").returncode:
            return Conflict("cannot add the changed files")
        done = git(folder, "-c", "user.name=factory", "-c", "user.email=factory@localhost", "-c", "commit.gpgsign=false",
                   "commit", "-q", "-m", f"chore: parked from the checkout on {day}")
        if done.returncode:
            git(folder, "switch", "-q", branch or "--detach")
            git(folder, "branch", "-D", name)
            return Conflict("cannot commit the changed files: " + (done.stderr or done.stdout).strip()[:200])
    if git(folder, "switch", "-q", main).returncode:
        return Conflict(f"cannot switch to {main}")
    if branch == main:
        git(folder, "reset", "-q", "--hard", f"origin/{main}")  # its commits are safe on the wip branch
    else:
        git(folder, "merge", "-q", "--ff-only", f"origin/{main}")
        if branch and out(folder, "rev-parse", "-q", "--verify", f"origin/{main}") and \
                git(folder, "merge-base", "--is-ancestor", branch, f"origin/{main}").returncode == 0:
            git(folder, "branch", "-d", branch)  # nothing of it is left to keep
    if git(folder, "rev-parse", "-q", "--verify", "HEAD").stdout.strip() != out(folder, "rev-parse", f"origin/{main}"):
        git(folder, "merge", "-q", "--ff-only", f"origin/{main}")
    return name


def main():
    got = park(sys.argv[1])
    print(f"CONFLICT {got}" if isinstance(got, Conflict) else f"PARKED {got}" if got else "NOTHING")
    return 1 if isinstance(got, Conflict) else 0


if __name__ == "__main__":
    sys.exit(main())
