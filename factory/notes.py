#!/usr/bin/env python3
"""The manager notes of a floor, for the panel's notes page (UX-026). Read-only; nothing is removed from the file.

  notes.py json <floor>     the last `notes.cap` notes (default 100), oldest first: [{"text": ..., "star": true|false}]

A note is a `- ` line of state/<floor>/notes.md. report.py marks a key note with a leading star (`--note "* finding"` or
`--note "★ finding"`), kept in the file as `- ★ <agent>: <finding>`; the page shows it bold. Notes past the cap leave the
list but stay in the file.
"""
import json
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
STAR = "★ "
DEFAULT_CAP = 100


def starred(note):
    """(the note without its marker, whether it carried one). `*` or `★` followed by a space."""
    note = note.strip()
    for mark in ("*", "★"):
        if note.startswith(mark + " "):
            return note[2:].strip(), True
    return note, False


def parse(text):
    notes = []
    for line in text.splitlines():
        if not line.startswith("- "):
            continue
        body = line[2:]
        star = body.startswith(STAR)
        notes.append({"text": body[len(STAR):] if star else body, "star": star})
    return notes


def cap(budget_path):
    try:
        value = json.loads(Path(budget_path).read_text()).get("notes", {}).get("cap", DEFAULT_CAP)
    except (OSError, ValueError, AttributeError):
        return DEFAULT_CAP
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else DEFAULT_CAP


def last(text, n):
    return parse(text)[-n:]


def main(argv):
    if len(argv) != 2 or argv[0] != "json" or "/" in argv[1] or ".." in argv[1]:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    path = FACTORY / "state" / argv[1] / "notes.md"
    text = path.read_text() if path.exists() else ""
    print(json.dumps(last(text, cap(FACTORY / "my" / "budget.json"))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
