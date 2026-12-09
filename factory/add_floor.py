#!/usr/bin/env python3
"""Adds a floor: `add_floor.py <name> <folder> [note]`. The folder is a git repository, or holds several.

Writes floors.json, gives it manual pace and an equal budget weight and makes its inbox. Starts nothing.
"""
import json
import re
import sys
from pathlib import Path


def add(root, name, path, note):
    """Returns the new floor's id, or raises ValueError saying what is missing."""
    floor = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not floor:
        raise ValueError("Give the floor a name")
    floors_file = root / "my" / "floors.json"
    data = json.loads(floors_file.read_text())
    for taken in [f["id"] for f in data["floors"]] + ["building", "factory"]:
        # agents are found by "<floor id>-", so one id may not start another
        if floor == taken or floor.startswith(f"{taken}-") or taken.startswith(f"{floor}-"):
            raise ValueError(f"The name clashes with {taken}")
    folder = Path(path.strip()).expanduser()
    if not path.strip() or not folder.is_dir():
        raise ValueError("Give the full path of an existing folder")
    folder = folder.resolve()
    entry = {"id": floor, "name": name.strip(), "note": note.strip(), "path": str(folder), "merge": False}
    if not (folder / ".git").exists():
        entry["repos"] = sorted(p.name for p in folder.iterdir() if (p / ".git").exists())
        if not entry["repos"]:
            raise ValueError("That folder is not a git repository and holds none")
    data["floors"].append(entry)
    floors_file.write_text(json.dumps(data, indent=2) + "\n")
    budget_file = root / "my" / "budget.json"
    budget = json.loads(budget_file.read_text())
    budget["floors"][floor] = {"pace": "manual", "weight": 1}
    budget_file.write_text(json.dumps(budget, indent=2) + "\n")
    (root / "inbox" / floor).mkdir(parents=True, exist_ok=True)
    return floor


def main():
    try:
        print(add(Path(__file__).resolve().parent, sys.argv[1], sys.argv[2], " ".join(sys.argv[3:])))
    except (ValueError, IndexError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
