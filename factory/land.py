#!/usr/bin/env python3
"""Lands a Herdr floor branch: fast-forward the public repo's main to it, pull it here, gate, ask the panel to reload (its 30 second banner), commit.

  land.py <branch>     e.g. land.py merge/ux-011

Stops at the first failure. Never merges (fast-forward only), never pushes.
"""
import json
import subprocess
import sys
import time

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


def main(branch):
    if run(["git", "status", "--porcelain"], REPO):
        sys.exit("land.py: this checkout has uncommitted changes")
    run(["git", "merge", "--ff-only", branch], PUBLIC)
    head = run(["git", "log", "--oneline", "-1"], PUBLIC)
    run([sys.executable, "public.py", "pull"], REPO / "factory")
    run(["sh", "factory/check.sh"], REPO)
    pending = ask_reload()
    version = (REPO / "VERSION").read_text().strip()
    run(["git", "add", "-A", "factory", "docs", "CHANGELOG.md", "VERSION"], REPO)
    run(["git", "commit", "-m", f"chore: pull Herdr v{version} ({head})"], REPO)
    print(f"landed {branch}: {head}" + (f"; {pending}" if pending else ""))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
