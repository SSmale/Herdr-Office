#!/usr/bin/env python3
"""The meetings record: what each floor's agents met about, who was in, the options and the decision.

  meetings.py json [floor] [word]    every meeting, newest first, as JSON, for the panel

Read from state/<floor>/meetings/<yyyy-mm-dd>-<topic>.md (see roles/_meetings.md for the shape): a `# Topic` heading,
`Chair:` and `Members:` lines, an `## Options` list, and `Decision:` with the reason after it. Old free-form files
still show, by their file name.
"""
import json
import re
import sys
import time
from pathlib import Path

STATE = Path(__file__).resolve().parent / "state"
NAME = re.compile(r"^(\d{4}-\d\d-\d\d)-(.*)$")


ON = 30 * 60  # a meeting with no decision, written within this many seconds, is on


def parse(path, floor, now=None):
    m = NAME.match(path.stem)
    date, slug = (m.group(1), m.group(2)) if m else ("", path.stem)
    topic, members, options, decision, section, why = slug.replace("-", " "), [], [], [], "", False
    for line in path.read_text().splitlines():
        s = line.strip()
        if s.startswith("# ") and not section:
            topic = s[2:].strip()
        elif s.startswith("## "):
            section, why = s[3:].strip().lower(), False
        elif re.match(r"(?i)^(chair|members?)\s*:", s):
            names = [n.strip() for n in s.split(":", 1)[1].split(",") if n.strip()]
            for n in names:
                if n not in members:
                    members.append(n) if s.lower().startswith("members") else members.insert(0, n)
        elif re.match(r"(?i)^decision\s*:", s):
            decision, why = [s.split(":", 1)[1].strip()], True
        elif why and s:
            decision.append(s)
        elif why:
            why = False
        elif section == "options" and s[:1] in ("-", "*"):
            options.append(s[1:].strip())
    out = {"floor": floor, "date": date, "topic": topic, "members": members, "options": options,
            "decision": " ".join(d for d in decision if d)}
    out["active"] = not out["decision"] and (now or time.time()) - path.stat().st_mtime < ON
    return out


def all_meetings(state=STATE, floor="", word=""):
    found = []
    for path in state.glob(f"{floor or '*'}/meetings/*.md"):
        found.append(parse(path, path.parent.parent.name))
    word = word.lower()
    found = [m for m in found if word in json.dumps(m).lower()]
    return sorted(found, key=lambda m: (m["date"], m["topic"]), reverse=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["json"] and len(args) <= 3:
        print(json.dumps(all_meetings(STATE, *args[1:])))
    else:
        sys.exit(__doc__)
