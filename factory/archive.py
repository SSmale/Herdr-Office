#!/usr/bin/env python3
"""The store room's archive: old reports and messages of closed floors, read-only (a script, no tokens).

  archive.py show      the stored items, newest first, as JSON: [{floor, when, text, at}]

An item is one text file at factory/state/archive/<floor id>/<name>.md. Nothing here writes, moves or deletes: it is
only read. factory/state/ is git-ignored, so an archive never reaches the repository.
"""
import json
import sys
from pathlib import Path

STATE = Path(__file__).resolve().parent / "state"
TEXT = (".md", ".txt")


def show(state=STATE):
    items = []
    for f in sorted((state / "archive").glob("*/*")):
        if f.suffix not in TEXT or not f.is_file():
            continue
        try:
            items.append({"floor": f.parent.name, "when": f.stem, "text": f.read_text(errors="replace"), "at": f.stat().st_mtime})
        except OSError:
            continue
    return sorted(items, key=lambda i: (i["at"], i["when"]), reverse=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["show"]:
        print(json.dumps(show()))
    else:
        sys.exit(__doc__)
