#!/usr/bin/env python3
"""Keeps factory/my/ out of git by itself: `myfolder.py` (run by factory/check.sh) writes factory/my/.gitignore (one line, `*`)
when the folder has none, and fails when a my/ file is tracked in a clone whose origin is a public host, unless
factory/my/private-repo exists (an empty marker: this instance backs itself up privately). A private instance deletes the
folder's .gitignore, so `git add factory/my` works without -f; the marker stops the helper writing it back."""
import re
import subprocess
import sys
from pathlib import Path

PUBLIC = ("github.com", "gitlab.com", "bitbucket.org", "codeberg.org")


def ensure(my, private=None):
    """Writes my/.gitignore once, never over an existing one, and not at all in a private instance."""
    my = Path(my)
    my.mkdir(parents=True, exist_ok=True)
    if private is None:
        private = (my / "private-repo").exists()
    if not private and not (my / ".gitignore").exists():
        (my / ".gitignore").write_text("*\n")


def git(root, *args):
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def gate(root):
    """Writes the ignore file where missing; returns the problems (empty when fine)."""
    root = Path(root)
    my = root / "factory" / "my"
    if my.is_dir():
        ensure(my)
    tracked = [f for f in git(root, "ls-files", "factory/my").splitlines() if f != "factory/my/.gitignore"]
    origin = git(root, "remote", "get-url", "origin")
    host = re.search(r"(?:://(?:[^@/]*@)?|@)([^/:]+)", origin)
    public = bool(host) and host.group(1).lower() in PUBLIC
    if tracked and public and not (my / "private-repo").exists():
        return [f"factory/my/ files are tracked in a clone of a public host: {', '.join(tracked)}. "
                "Untrack them, or add the marker factory/my/private-repo if this is a private backup"]
    return []


if __name__ == "__main__":
    problems = gate(Path(__file__).resolve().parent.parent)
    for p in problems:
        print(p)
    sys.exit(1 if problems else 0)
