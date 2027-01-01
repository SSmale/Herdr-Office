#!/usr/bin/env python3
"""Lands what the Herdr floor merged on GitHub: fast-forward the public checkout to origin/main, pull it here, gate,
ask the panel to reload (its 30 second banner), commit.

  land.py              the normal way (BL-145): the floor merged a pull request on GitHub
  land.py <branch>     an old local branch, e.g. land.py merge/ux-011

When all that is not yet here is docs/ (with VERSION and CHANGELOG.md), it only updates the public checkout: no
pull, gate, reload or commit. The next code landing brings the docs too.

Stops at the first failure. Never merges (fast-forward only), never pushes. A local main ahead of origin/main stops it:
the floor works only through pull requests.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # run with -I, which leaves it out
from public import PUBLIC, REPO


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if r.returncode:
        sys.exit(f"land.py: {' '.join(cmd)} failed:\n{r.stdout}{r.stderr}")
    return r.stdout.strip()


WAIT = 40  # the banner counts 30 seconds; a little over, then report what is found


def ask_reload(state=None, wait=WAIT, run_app=None, sleep=time.sleep, clock=time.time):
    """Ask the panel to reload through its banner (never switches the layout). Returns "" or "reload pending (<answer>)"."""
    state = state or REPO / "factory/state/reload.json"
    run_app = run_app or (lambda: run(["herdr-app", "do", "factory.reload"], REPO))
    start = int(clock())
    run_app()
    answer = ""
    for _ in range(max(1, int(wait))):
        try:
            d = json.loads(state.read_text())
        except (OSError, ValueError):
            d = {}
        answer = d.get("answer", "") if d.get("at", 0) >= start else ""
        if answer in ("go", "refused", "later", "never"):
            break
        sleep(1)
    return "" if answer == "go" else f"reload pending ({answer or 'no answer'})"


def main(branch=None):
    if (REPO / "factory/state/no-land").exists():  # the human's hold (2026-12-29): the gate starts the test panel, which steals focus
        sys.exit("land.py: held (factory/state/no-land exists)")
    if run(["git", "status", "--porcelain"], REPO):
        sys.exit("land.py: this checkout has uncommitted changes")
    if branch is None:
        run(["git", "fetch", "-q", "origin", "main"], PUBLIC)
        if run(["git", "rev-list", "origin/main..main"], PUBLIC):
            sys.exit("land.py: the public main has commits GitHub does not: the floor must send them as a pull request")
        branch = "origin/main"
    # the panel's Up/Down rewrites ticket priorities in the public checkout without committing; carry them over the merge
    dirty = bool(run(["git", "status", "--porcelain", "--untracked-files=no"], PUBLIC))  # untracked files need no stash; an empty stash would pop an old one
    if dirty:
        run(["git", "stash"], PUBLIC)
    run(["git", "merge", "--ff-only", branch], PUBLIC)
    if dirty:
        run(["git", "stash", "pop"], PUBLIC)
    head = run(["git", "log", "--oneline", "-1"], PUBLIC)
    # everything not yet pulled: a docs-only merge waits there for the next code landing
    pending = run(["git", "diff", "--name-only", "--no-renames", "refs/sync/live", "HEAD"], PUBLIC).split("\n")
    if all(not f or f.startswith("docs/") or f in ("VERSION", "CHANGELOG.md") for f in pending):
        print(f"{branch}: {head}; nothing but docs, checkout updated, not landed")
        return
    run([sys.executable, "public.py", "pull"], REPO / "factory")
    run(["sh", "factory/check.sh"], REPO)
    pending = ask_reload()
    version = (REPO / "VERSION").read_text().strip()
    run(["git", "add", "-A", "factory", "docs", "CHANGELOG.md", "VERSION"], REPO)
    run(["git", "commit", "-m", f"chore: pull Herdr v{version} ({head})"], REPO)
    print(f"landed {branch}: {head}" + (f"; {pending}" if pending else ""))


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit(__doc__)
    main(*sys.argv[1:])
