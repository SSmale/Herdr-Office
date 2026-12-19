#!/usr/bin/env python3
"""Turns a floor's `gh_token` reference from floors.json into a GitHub token.

  ghtoken.py --has <floor id>  prints yes when the floor has a reference
  ghtoken.py --merge <floor id>  the same for `merge_token`, which opens and merges the floor's pull requests
  ghtoken.py <floor id>   prints the token on stdout (for start-floor.sh to capture, never to show)
                          prints a plain warning on stderr and nothing on stdout when it cannot resolve.
A floor with no `gh_token` key prints nothing and no warning: it keeps the human's login.
The token is never written to a file or log, and never put in a warning.
"""
import json
import subprocess
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parent


def _run(argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=60)


def resolve(ref, run=_run):
    """(token, warning). No reference: ("", ""). Not resolving: ("", why), the why never holding the token."""
    if not ref:
        return "", ""
    if ref.startswith("keychain:") and len(ref) > len("keychain:"):
        argv = ["security", "find-generic-password", "-w", "-s", ref[len("keychain:"):]]
    elif ref.startswith("op://"):
        argv = ["op", "read", ref]
    else:
        return "", 'the token reference must be "keychain:<service>" or "op://vault/item/field"'
    try:
        done = run(argv)
    except (OSError, subprocess.SubprocessError):
        return "", f"could not run {argv[0]} to read the token"
    token = (done.stdout or "").strip()
    if done.returncode != 0 or not token:
        return "", f"{argv[0]} found no token for {ref}"
    return token, ""


def reference(floor, path=None, key="gh_token"):
    try:
        floors = json.load(open(path or FACTORY / "my" / "floors.json"))["floors"]
    except (OSError, ValueError, KeyError):
        return ""
    return next((f for f in floors if f.get("id") == floor), {}).get(key) or ""


def main(floor, path=None, run=_run, key="gh_token"):
    token, warning = resolve(reference(floor, path, key), run)
    if warning:
        print(f"{floor}: no GitHub token ({warning}); the floor starts with no GitHub login", file=sys.stderr)
    if token:
        sys.stdout.write(token)
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--has":  # prints yes when the floor has a reference
        print("yes" if reference(sys.argv[2]) else "")
        sys.exit(0)
    if len(sys.argv) == 3 and sys.argv[1] == "--merge":  # the write token, for the manager and public.py
        sys.exit(main(sys.argv[2], key="merge_token"))
    sys.exit(main(sys.argv[1]) if len(sys.argv) == 2 else 2)
