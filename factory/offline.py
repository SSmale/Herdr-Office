#!/usr/bin/env python3
"""FA-181: which agents are still working, so the human knows when it is safe to disconnect in offline mode.

`python3 -I factory/offline.py`: prints a JSON list of the terminal names whose state is not quiet (idle, done, error).
An agent in the middle of a turn cannot be paused from outside; offline mode stops new work, so this list only shrinks.
"""
import json
import os
import subprocess

HC = os.path.expanduser("~/.local/bin/hc")
QUIET = ("idle", "done", "error")


def hc(*args):
    out = subprocess.run([HC, *args, "--json"], capture_output=True, text=True, timeout=30)
    return json.loads(out.stdout) if out.returncode == 0 else {}


def working(ls=hc, get=hc):
    """Names of the agents that are not quiet; each state read as the timer reads it."""
    names = []
    for terminal in ls("ls").get("terminals", []):
        name = terminal.get("name") or ""
        got = get("get", name) if name else {}
        state = (got.get("status") or {}).get("state") or (got.get("labels") or {}).get("status") or "idle"
        if state not in QUIET:
            names.append(name)
    return sorted(set(names))


if __name__ == "__main__":
    try:
        print(json.dumps(working()))
    except (OSError, ValueError, subprocess.SubprocessError):
        print("null")  # not known
