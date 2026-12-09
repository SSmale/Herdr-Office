#!/usr/bin/env python3
"""Status line for floor agents. Claude Code passes it the plan's usage limits; keep them for budget.py and the panel.

Every agent reports what it last saw, and an idle agent keeps repeating an old figure. So each session's figure is
kept, with when it last changed (a changed figure means that session just made a request, so it is current).
The figure that changed most recently wins, which lets an early reset show; a session that only repeats itself, or a
new one on its first report, never wins. Half an hour of 5-hour samples is kept to show how fast it is being used.
"""
import json
import os
import sys
import time
from pathlib import Path

OUT = Path(__file__).resolve().parent / "state" / "limits.json"
KEYS = ("five_hour", "seven_day")
KEEP = 24 * 3600


def merge(old, new, now, sid="-"):
    sessions = {k: v for k, v in old.get("sessions", {}).items() if now - v.get("seen", 0) < KEEP}
    mine = sessions.get(sid, {})
    entry = {"seen": now}
    for key in KEYS:
        window, prev = new.get(key), mine.get(key)
        if not window:
            if prev:
                entry[key] = prev
            continue
        figure = [window["used_percentage"], window.get("resets_at")]
        if prev:
            changed = prev["changed"] if prev["figure"] == figure else now
        else:  # first report: only counts if nobody else has reported yet
            changed = 0 if any(key in other for other in sessions.values()) else now
        entry[key] = {"figure": figure, "changed": changed}
    sessions[sid] = entry
    result = {}
    for key in KEYS:
        seen = [other[key] for other in sessions.values() if key in other]
        if seen:
            used, reset = max(seen, key=lambda w: (w["changed"], w["figure"][0]))["figure"]
            result[key] = {"used_percentage": used, **({"resets_at": reset} if reset is not None else {})}
    samples = old.get("samples", [])
    if old.get("five_hour", {}).get("resets_at") != result.get("five_hour", {}).get("resets_at"):
        samples = []
    if "five_hour" in result and (not samples or now - samples[-1][0] >= 60):
        samples = samples + [[round(now), result["five_hour"]["used_percentage"]]]
    return {**result, "samples": [s for s in samples if now - s[0] <= 1800], "sessions": sessions, "at": now}


def main():
    report = json.load(sys.stdin)
    new = report.get("rate_limits") or {}
    try:
        old = json.loads(OUT.read_text())
    except (OSError, ValueError):
        old = {}
    seen = merge(old, new, time.time(), report.get("session_id") or "-")
    if new:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        part = OUT.with_suffix(f".{os.getpid()}.part")
        part.write_text(json.dumps(seen) + "\n")
        part.replace(OUT)
    print(" · ".join(f"{label} {seen[key]['used_percentage']:.0f}%" for key, label in (("five_hour", "5h"), ("seven_day", "week")) if key in seen))


if __name__ == "__main__":
    main()
