#!/usr/bin/env python3
"""The break room's starred answers and reports (a script, no tokens). Kept on this machine only.

  pins.py show                                  the pins, newest first, as JSON
  pins.py toggle <kind> <floor> <time> <text> [reply]
                                                star it, or unstar it if already starred; prints starred|unstarred.
                                                reply (an answer's reply, as in Your messages) is kept in the pin as
                                                it was when starred; it is not part of the id
  pins.py starred <kind> <floor> <time> <text>  prints yes|no

kind is `answer` or `report`. The file is factory/state/pins.json: factory/state/ is git-ignored and check.sh fails if
anything in it is committed, so a pin never reaches the repository.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

STATE = Path(__file__).resolve().parent / "state"
KINDS = ("answer", "report")


def key(kind, floor, when, text):
    return hashlib.sha1("\0".join((kind, floor, when, text)).encode()).hexdigest()[:16]


def load(state=STATE):
    try:
        data = json.loads((state / "pins.json").read_text())
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def show(state=STATE):
    return sorted(load(state), key=lambda p: p.get("at", 0), reverse=True)


def starred(kind, floor, when, text, state=STATE):
    return any(p.get("id") == key(kind, floor, when, text) for p in load(state))


def toggle(kind, floor, when, text, state=STATE, now=None, reply=None):
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}")
    pins, id = load(state), key(kind, floor, when, text)
    kept = [p for p in pins if p.get("id") != id]
    result = "unstarred"
    if len(kept) == len(pins):
        pin = {"id": id, "kind": kind, "floor": floor, "when": when, "text": text, "at": now if now is not None else time.time()}
        if reply:
            pin["reply"] = reply
        kept.append(pin)
        result = "starred"
    state.mkdir(parents=True, exist_ok=True)
    (state / "pins.json").write_text(json.dumps(kept, indent=1) + "\n")
    return result


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if a[:1] == ["show"]:
            print(json.dumps(show()))
        elif a[:1] == ["toggle"] and len(a) in (5, 6):
            print(toggle(*a[1:5], reply=a[5] if len(a) == 6 else None))
        elif a[:1] == ["starred"] and len(a) == 5:
            print("yes" if starred(*a[1:]) else "no")
        else:
            sys.exit(__doc__)
    except ValueError as e:
        sys.exit(str(e))
