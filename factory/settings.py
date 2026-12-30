#!/usr/bin/env python3
"""The settings page's data and writes (a script, no tokens).

  settings.py show                  the limits, paces and weights as JSON, for the panel
  settings.py set <key> <value>     change one setting in my/budget.json; a bad value is refused (exit 1, the reason on stderr)

Keys: floor.<id>.pace, floor.<id>.weight, week.max, week.head_start, week.ignore (on|off), notes.cap (1 to 1000, the manager notes the notes page lists), desks.shuffle (on|off, default off: desks keep their places). Nothing else is editable here:
safety limits, guard rules and permissions are not in budget.json's editable keys. `week.ignore on` ignores the weekly
limit until the weekly reset, which is stored as the reset's time; after it passes the setting clears itself.
"""
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # run with -I, which leaves it out
import floor_rules  # noqa: E402
import history  # noqa: E402

FACTORY = Path(__file__).resolve().parent
WEIGHT = (0, 10)  # exclusive, inclusive
PERCENT = (0, 100)
NOTES_CAP = (1, 1000)


class Refused(ValueError):
    pass


def number(text, low, high, what, low_open=False):
    try:
        value = float(text)
    except (TypeError, ValueError):
        raise Refused(f"{what} must be a number, not {text!r}")
    if not math.isfinite(value) or value > high or value < low or (low_open and value == low):
        raise Refused(f"{what} must be between {low} and {high}" + (" (above " + str(low) + ")" if low_open else ""))
    return int(value) if value == int(value) else value


def ignored(week, now):
    """Is the weekly limit ignored now? True (always) or a time that has not passed."""
    value = week.get("ignore")
    if value is True:
        return True
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > now


def view(budget, limits, now, floors=None):
    """What the page shows: floors with pace and weight, the week's limits, and the use so far."""
    week = dict(budget.get("week", {}))
    week["ignore"] = week.get("ignore", False) if ignored(week, now) else False
    five = (limits.get("five_hour") or {}).get("used_percentage")
    seven = limits.get("seven_day") or {}
    return {"paces": list(budget.get("paces", {})), "five": five, "week_used": seven.get("used_percentage"),
            "reset": seven.get("resets_at"), "week": week, "notes_cap": budget.get("notes", {}).get("cap", 100),
            "offline": budget.get("offline") is True,
            "shuffle": budget.get("desks", {}).get("shuffle") is True,
            "rules": floor_rules.table(floors, budget),
            "floors": [{"id": f, "pace": v.get("pace", "off"), "weight": v.get("weight", 1)} for f, v in budget.get("floors", {}).items()]}


def save(path, budget):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(budget, indent=2) + "\n")
    os.replace(tmp, path)


def log(old, new, key, state):
    history.add("building", "human", "setting", f"{key}: {old} -> {new}", state=state)


def change(path, key, value, now, reset, state=history.STATE):
    """Set one key and note it in History (old and new). Refuses a bad key or value before anything is written."""
    budget = json.loads(path.read_text())
    parts = key.split(".")
    if len(parts) == 3 and parts[0] == "floor" and parts[2] in ("pace", "weight"):
        entry = budget.get("floors", {}).get(parts[1])
        if entry is None:
            raise Refused(f"no floor {parts[1]!r} in budget.json")
        holder, name = entry, parts[2]
        new = value if name == "pace" else number(value, WEIGHT[0], WEIGHT[1], "weight", low_open=True)
        if name == "pace" and value not in budget.get("paces", {}):
            raise Refused(f"pace must be one of: {', '.join(budget.get('paces', {}))}")
        old = holder.get(name, "off" if name == "pace" else 1)
    elif len(parts) == 2 and parts[0] == "week" and parts[1] in ("max", "head_start", "ignore"):
        holder, name = budget.setdefault("week", {}), parts[1]
        old = holder.get(name, False if name == "ignore" else None)
        if name == "ignore":
            if value not in ("on", "off"):
                raise Refused("ignore must be on or off")
            if value == "on" and not reset:
                raise Refused("the weekly reset is not known yet, so the ignore cannot be timed")
            new = int(reset) if value == "on" else False
            if not ignored(holder, now):
                old = False
        elif name == "max":
            new = number(value, PERCENT[0], PERCENT[1], "max", low_open=True)
        else:
            new = number(value, PERCENT[0], PERCENT[1], "head_start")
    elif key == "notes.cap":
        holder, name = budget.setdefault("notes", {}), "cap"
        new = number(value, NOTES_CAP[0], NOTES_CAP[1], "notes.cap")
        if new != int(new):
            raise Refused("notes.cap must be a whole number")
        old = holder.get(name, 100)
    elif key == "offline":
        if value not in ("on", "off"):
            raise Refused("offline must be on or off")
        holder, name = budget, "offline"
        new = value == "on"
        old = budget.get("offline") is True
    elif key == "desks.shuffle":
        if value not in ("on", "off"):
            raise Refused("desks.shuffle must be on or off")
        holder, name = budget.setdefault("desks", {}), "shuffle"
        new = value == "on"
        old = holder.get(name) is True
    else:
        raise Refused(f"{key!r} is not a setting that can be changed here")
    if old == new:
        return False
    holder[name] = new
    save(path, budget)
    log(old, new, key, state)
    return True


def expire(path, now, state=history.STATE):
    """Clear a timed ignore whose reset has passed; True if it did."""
    budget = json.loads(path.read_text())
    value = budget.get("week", {}).get("ignore")
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value > now:
        return False
    budget["week"]["ignore"] = False
    save(path, budget)
    log(f"until {value}", False, "week.ignore", state)
    return True


def read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def main(argv):
    path = FACTORY / "my" / "budget.json"
    limits = read(FACTORY / "state" / "limits.json")
    now = time.time()
    try:
        if argv[:1] == ["show"]:
            expire(path, now)
            shown = view(read(path), limits, now, read(FACTORY / "my" / "floors.json"))
            if shown["offline"]:  # BL-198: who is still working, so the human knows when it is safe to disconnect
                import offline
                try:
                    shown["working"] = offline.working()
                except (OSError, ValueError, subprocess.SubprocessError):
                    shown["working"] = None
            print(json.dumps(shown))
        elif argv[:1] == ["set"] and len(argv) == 3:
            reset = (limits.get("seven_day") or {}).get("resets_at")
            if isinstance(reset, str):
                from datetime import datetime
                reset = datetime.fromisoformat(reset.replace("Z", "+00:00")).timestamp()
            print("changed" if change(path, argv[1], argv[2], now, reset) else "unchanged")
        else:
            print(__doc__.strip(), file=sys.stderr)
            return 2
    except Refused as e:
        print(f"Not changed: {e}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as e:
        print(f"Not changed: could not read or write budget.json ({e})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
