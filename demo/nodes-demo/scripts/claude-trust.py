#!/usr/bin/env python3
"""claude-trust.py <claude.json> <folder>...: pre-answers Claude's first-start prompts on a node.

Marks each folder as trusted (project trust and project onboarding done), sets the autocompact choice and
skips onboarding and the theme screen, so a node agent's first start goes straight to its task. Keeps what is already in the file."""
import json
import os
import sys


def trust(cfg, folders):
    cfg["hasCompletedOnboarding"] = True
    cfg.setdefault("theme", "dark")  # FA-114: the theme screen is a first-run stop; a theme already chosen stays
    cfg["autoCompactEnabled"] = True
    projects = cfg.setdefault("projects", {})
    for f in folders:
        p = projects.setdefault(f, {})
        p["hasTrustDialogAccepted"] = True
        p["hasCompletedProjectOnboarding"] = True
    return cfg


def main(argv):
    path, folders = argv[1], argv[2:]
    try:
        with open(path) as fh:
            cfg = json.load(fh)
    except (OSError, ValueError):
        cfg = {}
    with open(path, "w") as fh:
        json.dump(trust(cfg, folders), fh, indent=2)
    os.chmod(path, 0o600)


if __name__ == "__main__":
    main(sys.argv)
