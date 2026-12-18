#!/usr/bin/env python3
"""The Factory Gazette: each digest kept as an edition the panel shows like a newspaper until it is marked read.

  gazette.py json            the editions, newest first, for the panel
  gazette.py read <id|all>   mark one edition (or all) as read

The timer writes an edition each time it sends the phone digest (timer.send_digest). Kept in state/gazette.json, 20 at most.
"""
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # run with -I, which leaves it out
import history  # noqa: E402

STATE = Path(__file__).resolve().parent / "state"
FILE = STATE / "gazette.json"
KEEP = 20
PER_FLOOR = 4
WAITING = ("needs-you",)


def cut(text, n):
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def plain(text, n):
    """One line of prose: list markers and heading marks stripped, runs of space folded, cut to `n` characters."""
    lines = [re.sub(r"^\s*(?:[-*+]|\d+[.)]|#+)\s+", "", ln) for ln in text.splitlines()]
    return cut(" ".join(" ".join(lines).split()).lstrip("-*+ ").strip(), n)


def build(now, since, state=STATE):
    """The edition for what the managers reported after `since` up to `now`, or None when nothing was."""
    stories, asks, floors, finished = [], [], 0, 0
    for folder in sorted(state.glob("*/history")):
        found = []
        for day in sorted({since.date(), now.date()}):
            if (folder / f"{day}.md").exists():
                found += [e for e in history.entries(folder / f"{day}.md")
                          if since < datetime.datetime.fromisoformat(f"{day}T{e['time']}") <= now]
        found = [e for e in found if e["text"]]
        if not found:
            continue
        floors += 1
        finished += sum(e["kind"] == "done" for e in found)
        mine = []
        for e in reversed(found):
            head, _, body = e["text"].partition("\n")
            story = {"floor": folder.parent.name, "headline": plain(head, 100), "text": plain(body, 160 if e["kind"] in WAITING else 240)}
            (asks if e["kind"] in WAITING else mine).append(story)
        stories += mine[:PER_FLOOR]
    if not stories and not asks:
        return None
    return {"id": f"{now:%Y-%m-%dT%H:%M}", "day": f"{now:%Y-%m-%d}", "at": f"{now:%H:%M}", "since": f"{since:%Y-%m-%d %H:%M}",
            "floors": floors, "finished": finished, "waiting": len(asks), "stories": stories, "asks": asks, "read": False}


def editions(file=FILE):
    """Newest first."""
    try:
        found = json.loads(Path(file).read_text())
        return list(reversed(found)) if isinstance(found, list) else []
    except (OSError, ValueError):
        return []


def _save(found, file):
    Path(file).parent.mkdir(parents=True, exist_ok=True)
    Path(file).write_text(json.dumps(found[-KEEP:], indent=1) + "\n")


def publish(edition, file=FILE):
    """Adds the edition (once per slot), numbered within its day. Returns it as kept."""
    found = list(reversed(editions(file)))
    kept = next((e for e in found if e["id"] == edition["id"]), None)
    if kept:
        return kept
    edition = {**edition, "number": 1 + sum(e["day"] == edition["day"] for e in found), "read": False}
    _save(found + [edition], file)
    return edition


def mark_read(which, file=FILE):
    found = list(reversed(editions(file)))
    for e in found:
        if which in ("all", e["id"]):
            e["read"] = True
    _save(found, file)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["json"]:
        print(json.dumps(editions()))
    elif len(args) == 2 and args[0] == "read":
        mark_read(args[1])
    else:
        sys.exit(__doc__)
