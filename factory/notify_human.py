#!/usr/bin/env python3
"""Shows a macOS notification when more questions wait for the human than the last time it looked.

Called by the timer each tick; the count it last saw is kept in factory/state/notified.json, so a question that stays
open tells once. A count that falls (answers given) is remembered silently.
"""
import json
import subprocess
from pathlib import Path

FACTORY = Path(__file__).resolve().parent


def waiting(root=FACTORY):
    """Open questions over all floors: {floor: count}."""
    found = {}
    for path in sorted((root / "state").glob("*/questions.md")):
        count = sum(line.startswith("- [ ]") for line in path.read_text().splitlines())
        if count:
            found[path.parent.name] = count
    return found


def check(root=FACTORY, show=None):
    """Notifies when the total grew; returns the text shown, or None."""
    seen = root / "state" / "notified.json"
    before = json.loads(seen.read_text()).get("total", 0) if seen.exists() else 0
    found = waiting(root)
    total = sum(found.values())
    seen.write_text(json.dumps({"total": total}))
    if total <= before:
        return None
    text = f"{total} waiting for you: " + ", ".join(f"{floor} {n}" for floor, n in found.items())
    (show or display)(text)
    return text


def display(text):
    script = f'display notification {json.dumps(text)} with title "Software factory"'
    subprocess.run(["osascript", "-e", script], capture_output=True)


if __name__ == "__main__":
    print(check() or "nothing new")
