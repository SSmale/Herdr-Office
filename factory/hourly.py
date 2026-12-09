#!/usr/bin/env python3
"""The hourly log item: what the building did in the last hour, and why anything is idle. Costs no tokens: the timer runs it.
Written to the building's history (the panel's History button), so the human can read it without asking anyone.

  hourly.py                 write the item now
  hourly.py log <floor> <text>   the timer records what it did (a nudge, a stall, a backup turned on)

The building manager adds its own fixes to the same history: history.py add building building-manager fix "..."
"""
import datetime
import json
import subprocess
import sys
import time
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
EVENTS = FACTORY / "state" / "timer-events.jsonl"
sys.path.insert(0, str(FACTORY))
import history  # noqa: E402


def log(floor, text, now=None, path=EVENTS):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps({"at": now or time.time(), "floor": floor, "text": text}) + "\n")


def events_since(since, path=EVENTS):
    found = []
    try:
        for line in path.read_text().splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("at", 0) >= since:
                found.append(e)
    except OSError:
        pass
    return found


def why_idle(counts, verdict, has_work, nudge_minutes):
    """One phrase for a floor with nobody working, or None when someone is."""
    if counts.get("working"):
        return None
    if not counts.get("total"):
        return "no agents running"
    if not nudge_minutes:
        return "manual pace: it is never nudged, it works when you tell it to"
    if verdict:
        return verdict
    if not has_work:
        return "nothing ready on its board; the timer asks the manager for more work"
    return f"nothing is holding it; the next nudge is due within {nudge_minutes} minutes"


def report(floors, events, now):
    """floors: {id: {counts, verdict, has_work, nudge_minutes}}; events: what the timer did this hour."""
    lines = []
    for floor, f in floors.items():
        c = f["counts"]
        head = f"- {floor}: {c.get('working', 0)} working, {c.get('idle', 0)} idle" + (f", {c['error']} in error" if c.get("error") else "")
        reason = why_idle(c, f["verdict"], f["has_work"], f["nudge_minutes"])
        did = [f"{datetime.datetime.fromtimestamp(e['at']):%H:%M} {e['text']}" for e in events if e["floor"] == floor]
        lines.append(head + (f". Idle: {reason}" if reason else "") + (f". Timer: {'; '.join(did)}" if did else ""))
    return "\n".join(lines) or "No floors."


def gather(now=None):
    now = now or time.time()
    try:
        config = json.loads((FACTORY / "my" / "budget.json").read_text())
        board = json.loads((FACTORY / "state" / "board.json").read_text())
        listing = json.loads(subprocess.run([str(Path.home() / ".local/bin/hc"), "ls", "--json"], capture_output=True, text=True, timeout=30).stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return "Could not read the building (budget, board or hc)."
    floors = {}
    for floor, settings in config["floors"].items():
        counts = {"total": 0}
        for t in listing.get("terminals", []):
            if (t.get("name") or "").startswith(f"{floor}-"):
                counts["total"] += 1
                state = t.get("status") or "idle"
                counts[state] = counts.get(state, 0) + 1
        run = subprocess.run([sys.executable, "-I", str(FACTORY / "budget.py"), floor], capture_output=True, text=True)
        entry = board.get(floor) or {}
        floors[floor] = {"counts": counts, "verdict": run.stdout.strip().splitlines()[0] if run.returncode else None,
                         "has_work": not entry or not entry.get("known") or entry.get("ready", 1) > 0,  # as timer.has_work
                         "nudge_minutes": (config["paces"].get(settings["pace"]) or {}).get("nudge_minutes")}
    return report(floors, events_since(now - 3600), now)


if __name__ == "__main__":
    if sys.argv[1:2] == ["log"] and len(sys.argv) == 4:
        log(sys.argv[2], sys.argv[3])
    else:
        history.add("building", "timer", "hourly", gather())
