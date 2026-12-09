#!/usr/bin/env python3
"""Shares the budget out again to match who is working, so allowances do not sit unused. Uses no tokens.

The limits in budget.json stay the ceiling. Floors with nothing going on lend out what they have not used:
- the day's token share is split only between active floors;
- their unused Opus allowance is split between active floors, none getting more than double its own.
Writes factory/state/allocation.json, which budget.py follows while it is under half an hour old.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # run with -I, which leaves it out
import budget  # noqa: E402

from_here = Path(__file__).resolve().parent
OUT = from_here / "state" / "allocation.json"
HC = os.path.expanduser("~/.local/bin/hc")
RECENT = 30 * 60  # a floor that worked this recently still counts as active


def allocate(config, active, spent):
    floors = config["floors"]
    own = {f: s.get("opus_daily_tokens", config.get("opus_daily_tokens", 0)) for f, s in floors.items()}
    used = {f: spent.get(f, {}).get("opus", 0) for f in floors}
    busy = [f for f in floors if f in active]
    spare = sum(max(0, own[f] - used[f]) for f in floors if f not in active)
    # what busy floors have already overspent comes out of what can be lent
    spare = max(0, spare - sum(max(0, used[f] - own[f]) for f in floors))
    opus = {}
    for f in floors:
        if f in active:
            opus[f] = min(2 * own[f], own[f] + spare // len(busy))
        else:
            opus[f] = 0 if busy else own[f]
    return {"weights": {f: floors[f]["weight"] for f in busy}, "opus": opus}


def working_floors(floors):
    out = subprocess.run([HC, "ls", "--json"], capture_output=True, text=True, timeout=30)
    names = [t.get("name") or "" for t in json.loads(out.stdout)["terminals"]]
    found = set()
    for name in names:
        floor = next((f for f in floors if name.startswith(f + "-")), None)
        if floor and floor not in found:
            got = subprocess.run([HC, "get", name, "--json"], capture_output=True, text=True, timeout=30)
            if got.returncode == 0 and (json.loads(got.stdout).get("status") or {}).get("state") == "working":
                found.add(floor)
    return found


def read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def main():
    config = read(from_here / "my" / "budget.json")
    now = time.time()
    seen = read(OUT).get("seen", {})
    seen.update({f: now for f in working_floors(config["floors"])})
    active = {f for f, when in seen.items() if now - when < RECENT and f in config["floors"]}
    plan = allocate(config, active, budget.todays(read(from_here / "state" / "tokens.json")))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({**plan, "seen": seen, "at": now}) + "\n")


if __name__ == "__main__":
    main()
