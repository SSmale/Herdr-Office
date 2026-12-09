#!/usr/bin/env python3
"""A floor's deploy key from floors.json: `ssh_key` is the path of a private key file kept outside the repository.

  sshkey.py --has <floor id>    prints yes when the floor has an `ssh_key`
  sshkey.py --check <floor id>  exits 1 with a reason when the floor is `"public": true` and has no `ssh_key`
  sshkey.py <floor id>          prints the GIT_SSH_COMMAND for that floor's agent (a path, never key material).
                                A key that is not there gives `false` and a warning on stderr: ssh is then not run
                                at all, so the human's own key is never offered.
"""
import json
import os
import shlex
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parent


def resolve(path, exists=os.path.isfile):
    """(GIT_SSH_COMMAND, warning). No key: ("", ""). Key file missing: ("false", why)."""
    if not path:
        return "", ""
    path = os.path.expanduser(path)
    if not exists(path):
        return "false", f"ssh_key {path} does not exist"
    return f"ssh -i {shlex.quote(path)} -o IdentitiesOnly=yes -o IdentityAgent=none", ""


def floor_of(floor, path=None):
    try:
        floors = json.load(open(path or FACTORY / "my" / "floors.json"))["floors"]
    except (OSError, ValueError, KeyError):
        return {}
    return next((f for f in floors if f.get("id") == floor), {})


def problem(floor, path=None):
    """Why the floor may not start, or an empty string. A public repository must have a key scoped to it."""
    f = floor_of(floor, path)
    if f.get("public") is True and not f.get("ssh_key"):
        return f'{floor} is "public": true, so it needs an "ssh_key" (a deploy key for its repository only)'
    return ""


if __name__ == "__main__":
    flag, name = (sys.argv[1:3] if len(sys.argv) == 3 and sys.argv[1].startswith("--") else ("", sys.argv[-1]))
    if len(sys.argv) not in (2, 3):
        sys.exit(2)
    if flag == "--has":
        print("yes" if floor_of(name).get("ssh_key") else "")
    elif flag == "--check":
        why = problem(name)
        if why:
            print(why, file=sys.stderr)
        sys.exit(1 if why else 0)
    else:
        command, warning = resolve(floor_of(name).get("ssh_key") or "")
        if warning:
            print(f"{name}: {warning}; its agents cannot push over SSH", file=sys.stderr)
        sys.stdout.write(command)
