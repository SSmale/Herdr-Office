#!/usr/bin/env python3
"""Where the tokens went: the figures for a spend retrospective. A script, so it costs no tokens.

Writes factory/state/audit/<date>.md, and the same figures as .json so the next report can show the change.
--days N (default 7) sets the window. --if-older N does nothing when the last report is under N days old.
Shares are weighted by relative cost (WEIGHTS); the plan's own limit formula is not published.
"""
import argparse
import json
import re
import sys
import time
from collections import Counter, namedtuple
from datetime import datetime, timedelta, timezone
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
OUT = FACTORY / "state" / "audit"
LOGS = Path.home() / ".claude" / "projects"
WEIGHTS = {"input_tokens": 1, "cache_creation_input_tokens": 1.25, "cache_read_input_tokens": 0.1, "output_tokens": 5}
Row = namedtuple("Row", "floor agent trigger first at model usage")
# figure, name, the share (or size) above which it is worth acting, what to do
CHECKS = (
    ("building", "Building's share", 15, "start a new building manager session for each request"),
    ("over_200k", "Context over 200k", 10, "clear long-running agents between jobs"),
    ("cold", "Replies after an hour idle", 5, "clear an idle agent before giving it work"),
    ("start", "Typical starting context", 30_000, "trim the tools and plugins agents load"),
)


def weight(usage):
    return sum((usage.get(k) or 0) * w for k, w in WEIGHTS.items())


def context(usage):
    return sum(usage.get(k) or 0 for k in WEIGHTS if k != "output_tokens")


def trigger_of(content):
    """The capitals word a message starts with (TASK, REPORT, ...), else "other"; None when nothing was said."""
    if isinstance(content, list):
        content = " ".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")
    words = re.sub(r"^\s*<hc [^>]*>", "", content or "").split()
    if not words:
        return None
    return words[0].rstrip(":") if re.fullmatch(r"[A-Z]{3,}:?", words[0]) else "other"


def read(folders, since):
    """One Row per reply. folders maps a Claude Code log folder to (floor, agent)."""
    rows = {}
    for folder, (floor, agent) in folders.items():
        for log in folder.rglob("*.jsonl"):
            if log.stat().st_mtime < since.timestamp():
                continue
            trigger, first = "other", True
            with log.open(errors="replace") as lines:
                for line in lines:
                    try:
                        entry = json.loads(line)
                        message = entry.get("message") or {}
                        if entry.get("type") == "user" and not entry.get("isMeta"):
                            said = trigger_of(message.get("content"))
                            if said:
                                trigger, first = said, True
                        usage = message.get("usage")
                        if not usage:
                            continue
                        at = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
                    except (ValueError, KeyError, TypeError, AttributeError):
                        continue
                    if at < since:
                        continue
                    key = (message.get("id"), entry.get("requestId"))
                    known = rows.get(key)
                    rows[key] = Row(floor, agent, trigger, known.first if known else first, at,
                                    message.get("model", ""), usage)
                    first = False
    return sorted(rows.values(), key=lambda r: r.at)


def shares(rows, key, total):
    got = Counter()
    for row in rows:
        got[key(row)] += weight(row.usage)
    return {k: round(100 * v / total, 1) for k, v in got.most_common()}


def figures(rows):
    total = sum(weight(r.usage) for r in rows) or 1
    last, cold = {}, 0
    for r in rows:
        if r.agent in last and r.at - last[r.agent] > timedelta(hours=1):
            cold += weight(r.usage)
        last[r.agent] = r.at
    starts = sorted(context(r.usage) for r in rows if r.first and r.trigger != "other")
    floors = shares(rows, lambda r: r.floor, total)
    agents = {}
    for r in rows:
        agents.setdefault(r.agent, []).append(context(r.usage))
    return {
        "replies": len(rows),
        "weighted": round(total),
        "floors": floors,
        "agents": shares(rows, lambda r: r.agent, total),
        "average_context": {a: sum(c) // len(c) for a, c in agents.items()},
        "models": shares(rows, lambda r: r.model, total),
        "triggers": shares(rows, lambda r: r.trigger, total),
        "building": floors.get("building", 0.0),
        "over_200k": round(100 * sum(weight(r.usage) for r in rows if context(r.usage) >= 200_000) / total, 1),
        "cold": round(100 * cold / total, 1),
        # the smaller quarter of turn starts: what an agent carries when it has been cleared
        "start": starts[len(starts) // 4] if starts else 0,
    }


def show(key, value):
    return f"{value // 1000}k" if key == "start" else f"{value}%"


def report(now, before, days, when):
    lines = [f"# Token spend, {days} days to {when:%Y-%m-%d}", "",
             f"{now['replies']} replies, {now['weighted'] / 1e6:.1f}M weighted tokens.", "", "## Worth acting on"]
    for key, name, limit, action in CHECKS:
        was = f" (was {show(key, before[key])})" if before and key in before else ""
        verdict = f": {action}" if now[key] > limit else ": fine"
        lines.append(f"- {name} {show(key, now[key])}{was}{verdict}")
    for title, key, most in (("Floors", "floors", 10), ("Agents", "agents", 12), ("Models", "models", 6),
                             ("What started the work", "triggers", 10)):
        lines += ["", f"## {title}", "| | share |" + (" average context |" if key == "agents" else ""),
                  "|---|---|" + ("---|" if key == "agents" else "")]
        for name, share in list(now[key].items())[:most]:
            was = (before or {}).get(key, {}).get(name)
            extra = f" {now['average_context'][name] // 1000}k |" if key == "agents" else ""
            lines.append(f"| {name} | {share}%{f' (was {was}%)' if was is not None else ''} |{extra}")
    return "\n".join(lines) + "\n"


def folders(floors, repo, logs=LOGS):
    """The log folders of each floor's factory-* worktrees, and of this repository for the building."""
    slug = lambda path: re.sub(r"[^A-Za-z0-9]", "-", str(path))
    found = {logs / slug(repo): ("building", "building manager and desk")}
    for floor in floors:
        if floor.get("path"):
            prefix = slug(floor["path"] + "/.claude/worktrees/factory-")
            for folder in logs.glob(prefix + "*"):
                found[folder] = (floor["id"], f"{floor['id']} {folder.name[len(prefix):].split('-')[0]}")
    return found


def main():
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--days", type=int, default=7)
    args.add_argument("--if-older", type=float)
    args = args.parse_args()
    earlier = sorted(OUT.glob("*.json"))
    if args.if_older and earlier and time.time() - earlier[-1].stat().st_mtime < args.if_older * 86400:
        return
    now = datetime.now(timezone.utc)
    floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
    got = figures(read(folders(floors, FACTORY.parent), now - timedelta(days=args.days)))
    name = f"{now.astimezone():%Y-%m-%d}"
    older = [p for p in earlier if p.stem < name]
    before = json.loads(older[-1].read_text()) if older else None
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(got) + "\n")
    (OUT / f"{name}.md").write_text(report(got, before, args.days, now.astimezone()))
    print(OUT / f"{name}.md")


if __name__ == "__main__":
    sys.exit(main())
