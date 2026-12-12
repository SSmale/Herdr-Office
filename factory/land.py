#!/usr/bin/env python3
"""Lands a Herdr floor branch: fast-forward the public repo's main to it, pull it here, gate, reload the panel, commit.

  land.py <branch>     e.g. land.py merge/ux-011

Stops at the first failure. Never merges (fast-forward only), never pushes.
"""
import subprocess
import sys

from public import PUBLIC, REPO


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if r.returncode:
        sys.exit(f"land.py: {' '.join(cmd)} failed:\n{r.stdout}{r.stderr}")
    return r.stdout.strip()


def main(branch):
    if run(["git", "status", "--porcelain"], REPO):
        sys.exit("land.py: this checkout has uncommitted changes")
    run(["git", "merge", "--ff-only", branch], PUBLIC)
    head = run(["git", "log", "--oneline", "-1"], PUBLIC)
    run([sys.executable, "public.py", "pull"], REPO / "factory")
    run(["sh", "factory/check.sh"], REPO)
    for name in ("main", "factory"):
        run(["herdr-app", "do", "layout.switch", "--name", name], REPO)
    version = (REPO / "VERSION").read_text().strip()
    run(["git", "add", "-A", "factory", "docs", "CHANGELOG.md", "VERSION"], REPO)
    run(["git", "commit", "-m", f"chore: pull Herdr v{version} ({head})\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"], REPO)
    print(f"landed {branch}: {head}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
