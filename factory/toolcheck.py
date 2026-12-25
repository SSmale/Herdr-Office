#!/usr/bin/env python3
"""UX-101: checks the tools and skills the roles expect (factory/tools.json) and says what is missing.

  toolcheck.py [list.json]    prints present and missing; exit 0 always (missing is a warning, never a stop)

Only checks (no network, nothing installed). When something is missing it leaves one line in
state/building/notes.md for the building manager; a complete machine removes that line.
"""
import json
import os
import shutil
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
MARK = "- toolcheck:"


def load(path):
    """The tool entries of the list; ValueError when the file is not a usable list."""
    try:
        tools = json.loads(Path(path).read_text())["tools"]
    except (OSError, ValueError, KeyError, TypeError) as err:
        raise ValueError(f"{path}: not a tool list ({err})")
    if not isinstance(tools, list):
        raise ValueError(f"{path}: tools must be a list")
    for t in tools:
        if not (isinstance(t, dict) and t.get("name") and t.get("install") and (t.get("command") or t.get("skill"))):
            raise ValueError(f"{path}: each tool needs name, install and command or skill: {t!r}")
    return tools


def has_skill(name, home):
    base = Path(home) / ".claude"
    if (base / "skills" / name).is_dir():
        return True
    plugins = base / "plugins"
    return plugins.is_dir() and any(p.is_dir() for p in plugins.glob(f"**/skills/{name}"))


def check(tools, home=None, path=None):
    """[(tool, present)] in list order."""
    home = home or Path.home()
    found = []
    for t in tools:
        if t.get("command"):
            cmds = [t["command"]] if isinstance(t["command"], str) else t["command"]
            ok = any(shutil.which(c, path=path) for c in cmds)
        else:
            ok = has_skill(t["skill"], home)
        found.append((t, ok))
    return found


def report(found):
    missing = [t for t, ok in found if not ok]
    if not missing:
        return [f"all {len(found)} tools present"]
    lines = [f"missing: {t['name']} ({', '.join(t.get('used_by', []))}) - {t['install']}" for t in missing]
    return lines + [f"{len(found) - len(missing)} present; the factory still works, those steps are skipped"]


def leave_note(found, notes):
    """One line for the building manager while something is missing; removed once nothing is."""
    notes = Path(notes)
    old = notes.read_text().splitlines() if notes.exists() else []
    keep = [line for line in old if not line.startswith(MARK)]
    missing = [t["name"] for t, ok in found if not ok]
    if missing:
        keep.append(f"{MARK} missing {', '.join(missing)} - run factory/toolcheck.py")
    if keep != old:
        notes.parent.mkdir(parents=True, exist_ok=True)
        notes.write_text("".join(line + "\n" for line in keep))


def main(argv):
    listing = Path(argv[0]) if argv else FACTORY / "tools.json"
    try:
        found = check(load(listing))
    except ValueError as err:
        print(f"toolcheck: {err}")
        return 0
    print("\n".join(report(found)))
    try:
        leave_note(found, FACTORY / "state" / "building" / "notes.md")
    except OSError:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
