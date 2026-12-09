#!/usr/bin/env python3
"""Status line for floor agents. Claude Code passes it the plan's usage limits; keep them for budget.py and the panel.

Every agent reports what it last saw, so within one window the highest figure wins. Half an hour of 5-hour samples
is kept to show how fast it is being used.
"""
import json
import os
import sys
import time
from pathlib import Path

OUT = Path(__file__).resolve().parent / "state" / "limits.json"


def merge(old, new, now):
    result = {}
    for key in ("five_hour", "seven_day"):
        before, after = old.get(key), new.get(key)
        if before and after and before.get("resets_at") == after.get("resets_at"):
            after = max(before, after, key=lambda w: w["used_percentage"])
        if after or before:
            result[key] = after or before
    samples = old.get("samples", [])
    if old.get("five_hour", {}).get("resets_at") != result.get("five_hour", {}).get("resets_at"):
        samples = []
    if "five_hour" in result and (not samples or now - samples[-1][0] >= 60):
        samples = samples + [[round(now), result["five_hour"]["used_percentage"]]]
    return {**result, "samples": [s for s in samples if now - s[0] <= 1800], "at": now}


def main():
    new = json.load(sys.stdin).get("rate_limits") or {}
    try:
        old = json.loads(OUT.read_text())
    except (OSError, ValueError):
        old = {}
    seen = merge(old, new, time.time())
    if new:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        part = OUT.with_suffix(f".{os.getpid()}.part")
        part.write_text(json.dumps(seen) + "\n")
        part.replace(OUT)
    print(" · ".join(f"{label} {seen[key]['used_percentage']:.0f}%" for key, label in (("five_hour", "5h"), ("seven_day", "week")) if key in seen))


if __name__ == "__main__":
    main()
