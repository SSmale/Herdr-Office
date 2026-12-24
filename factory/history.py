#!/usr/bin/env python3
"""The managers' history: what each manager reported, in full, with the time. The human's window into the work done.

  history.py add <floor> <who> <kind> "text"   append an entry (floor managers: report.py does this; the building manager: use this)
  history.py json <floor> [word] [days]        entries newest first as JSON, for the panel
  history.py digest                            one short line on today's work, for the phone

Kept in state/<floor>/history/<date>.md, one file a day, plain markdown, never trimmed.
"""
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # run with -I, which leaves it out
import redact  # noqa: E402

STATE = Path(__file__).resolve().parent / "state"
HEAD = re.compile(r"^## (\d\d:\d\d) (\S+) (\S+)$")


def add(floor, who, kind, text, now=None, state=STATE):
    now = now or datetime.datetime.now()
    folder = state / floor / "history"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / f"{now:%Y-%m-%d}.md").open("a") as f:
        f.write(f"## {now:%H:%M} {who} {kind}\n{redact.clean(text).strip()}\n\n")


def entries(path):
    found = []
    for line in path.read_text().splitlines():
        head = HEAD.match(line)
        if head:
            found.append({"time": head[1], "who": head[2], "kind": head[3], "text": ""})
        elif found:
            found[-1]["text"] += ("\n" if found[-1]["text"] else "") + line
    for e in found:
        e["text"] = e["text"].strip()
    return found


def days(floor, word="", limit=14, state=STATE):
    """[{day, entries}] newest day first and newest entry first; word keeps entries that contain it."""
    result = []
    for path in sorted((state / floor / "history").glob("*.md"), reverse=True)[:limit]:
        mine = [e for e in reversed(entries(path)) if word.lower() in f"{e['who']} {e['kind']} {e['text']}".lower()]
        if mine:
            result.append({"day": path.stem, "entries": mine})
    return result


def digest(now=None, state=STATE, since=None):
    """One line of what was reported after `since` (default: the start of today)."""
    now = now or datetime.datetime.now()
    since = since or now.replace(hour=0, minute=0, second=0, microsecond=0)
    parts = []
    for folder in sorted(state.glob("*/history")):
        found = []
        for day in {since.date(), now.date()}:
            if (folder / f"{day}.md").exists():
                found += [e for e in entries(folder / f"{day}.md")
                          if since < datetime.datetime.fromisoformat(f"{day}T{e['time']}") <= now]
        if found:
            parts.append((f"{folder.parent.name} {len(found)}: ", found[-1]["text"].splitlines()[0]))
    # every floor gets a place: what is left after the names is shared out between the entries
    room = max(1, (190 - sum(len(head) + 2 for head, _ in parts)) // max(1, len(parts)))
    room = min(50, room)
    text = "; ".join(head + (entry if len(entry) <= room else entry[:room - 1] + "…") for head, entry in parts)
    return text if len(text) <= 190 else text[:189] + "…"


def drafts_line(waiting):
    """"2 drafts waiting on lamp; 1 draft waiting on shop", or "" when none wait."""
    return "; ".join(f"{n} draft{'s' * (n != 1)} waiting on {floor}" for floor, n in sorted(waiting.items()))


def refresh_remote(floor, root=None, run=None):
    """A floor on another machine: read its history from the node now (remote.live, reused for 5 s), so a report shows
    at once and not at the next timer run. A node that cannot be read leaves the last copy."""
    root = root or STATE.parent
    try:
        entry = next(f for f in json.loads((root / "my" / "floors.json").read_text())["floors"] if f["id"] == floor and f.get("machine"))
        import remote
        remote.live(entry, run or remote.hc_runner(entry.get("via", ()), remote.VIA_TIMEOUT), local=root)
    except (OSError, ValueError, KeyError, StopIteration):
        pass


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["add"] and len(args) == 5:
        add(*args[1:])
    elif args[:1] == ["json"] and 2 <= len(args) <= 4:
        refresh_remote(args[1])
        print(json.dumps(days(args[1], *(args[2:3] or [""]), *(int(a) for a in args[3:]))))
    elif args == ["digest"]:
        print(digest())
    else:
        sys.exit(__doc__)
