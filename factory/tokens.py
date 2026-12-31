#!/usr/bin/env python3
"""Adds up the tokens each floor's agents used today and writes factory/state/tokens.json for the panel.

Reads Claude Code's own session logs for the floor's factory-* worktrees, so your other sessions in the
same project are not counted. --if-older N does nothing when the last result is under N seconds old.
"""
import json
import os
import re
import sys
import time
from datetime import date, datetime
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
OUT = FACTORY / "state" / "tokens.json"
LOGS = Path.home() / ".claude" / "projects"


def usages(lines, today, seen=None):
    """Usage of each reply made today in these log lines. A reply is logged several times, so key it and keep the last."""
    seen = {} if seen is None else seen
    for line in lines:
        try:
            entry = json.loads(line)
            message = entry["message"]
            usage = {**message["usage"], "model": message.get("model", "")}
            when = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
        except (ValueError, KeyError, TypeError):
            continue
        if when.astimezone().date() == today:
            seen[(message.get("id"), entry.get("requestId"))] = usage
    return seen


def totals(found):
    """{"used", "cached", "opus"} of usage dicts."""
    used = cached = opus = 0
    for u in found:
        spent = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "output_tokens"))
        used += spent
        opus += spent if "opus" in u.get("model", "") else 0
        cached += u.get("cache_read_input_tokens") or 0
    return {"used": used, "cached": cached, "opus": opus}


def agent_row(role, found):
    """One agent's day: turns, largest and mean context of a reply (input + cache read + cache creation), cached tokens,
    fresh tokens (input + output) and the ratio cached to fresh. None without a turn."""
    if not found:
        return None
    ctx = [sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")) for u in found]
    cached = sum(u.get("cache_read_input_tokens") or 0 for u in found)
    fresh = sum((u.get("input_tokens") or 0) + (u.get("output_tokens") or 0) for u in found)
    return {"role": role, "turns": len(found), "max_context": max(ctx), "mean_context": sum(ctx) // len(ctx),
            "cached": cached, "fresh": fresh, "ratio": round(cached / fresh, 1) if fresh else 0}


def worst_first(rows):
    """Rows ({"floor", "role", ...}) ordered by cached tokens, the most first."""
    return sorted(rows, key=lambda r: (-r["cached"], r["floor"], r["role"]))


def replies(folder, today):
    """Usage of each reply made today in a folder of session logs."""
    midnight = datetime.combine(today, datetime.min.time()).timestamp()
    seen = {}
    for log in folder.rglob("*.jsonl"):  # includes subagent logs
        if log.stat().st_mtime < midnight:
            continue
        with log.open(errors="replace") as lines:
            usages(lines, today, seen)
    return seen.values()


def main():
    if "--if-older" in sys.argv:
        age = int(sys.argv[sys.argv.index("--if-older") + 1])
        if OUT.exists() and time.time() - OUT.stat().st_mtime < age:
            return
    today = date.today()
    floors = {}
    agents = []
    for floor in json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]:
        used = cached = opus = 0
        unknown = ""
        if floor.get("path"):
            prefix = re.sub(r"[^A-Za-z0-9]", "-", floor["path"] + "/.claude/worktrees/factory-")
            for folder in LOGS.glob(prefix + "*"):
                found = list(replies(folder, today))
                for u in found:
                    t = totals([u])
                    used, cached, opus = used + t["used"], cached + t["cached"], opus + t["opus"]
                row = agent_row(folder.name[len(prefix):], found)
                if row:
                    agents.append({"floor": floor["id"], **row})
        if floor.get("machine"):  # a floor on another machine: the node's own count, copied by remote.py
            try:
                mine = json.loads((FACTORY / "state" / floor["id"] / "tokens.json").read_text())
                if mine.get("date") == today.isoformat():
                    used, cached, opus = mine.get("used", 0), mine.get("cached", 0), mine.get("opus", 0)
                    unknown = mine.get("unknown", "")
                    agents += [{"floor": floor["id"], **a} for a in mine.get("agents", [])]
                else:
                    unknown = "no count of today from the node yet"
            except (OSError, ValueError):
                unknown = "no copy of the node's spend yet"
        floors[floor["id"]] = {"used": used, "cached": cached, "opus": opus}
        if unknown:
            floors[floor["id"]]["unknown"] = f"spend unknown: {unknown}"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    part = OUT.with_suffix(f".{os.getpid()}.part")
    part.write_text(json.dumps({"date": today.isoformat(), "floors": floors, "agents": worst_first(agents)}) + "\n")
    part.replace(OUT)
    try:  # FA-178: what each role loads at start, for the same screen
        import startup_weight
        startup_weight.main([])
    except Exception:
        pass


if __name__ == "__main__":
    main()
