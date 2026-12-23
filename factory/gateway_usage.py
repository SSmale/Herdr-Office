#!/usr/bin/env python3
"""Usage numbers from a model gateway, for budget.py and the panel. Uses no tokens.

A gateway (LiteLLM) has no plan windows, so the status line reports none. It does keep a spend and a budget for your
key's team, user or key, read here with the key itself (GET /user/info). The budget's period is a month, and
budget.py paces a week, so the month is written as `seven_day` with a made-up `resets_at`: the same fraction of a week
away as the real reset is of the month. budget.py's own pace rule then fits. The real figures are kept under `gateway`.

Reads factory/my/gateway.env (see gateway-env.sh). No file, no budget or no answer: does nothing, writes nothing.
"""
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
OUT = FACTORY / "state" / "limits.json"
WEEK = 7 * 86400
UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 7 * 86400, "mo": 30 * 86400}


def read_env(path):
    """NAME=value lines, quotes and `export` allowed."""
    found = {}
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return found
    for line in lines:
        match = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)$", line)
        if match:
            value = match.group(2).strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            found[match.group(1)] = value
    return found


def seconds(duration):
    """'30d' -> seconds; None when it is not one."""
    match = re.fullmatch(r"(\d+)(mo|[smhdw])", duration or "")
    return int(match.group(1)) * UNITS[match.group(2)] if match else None


def find_budget(info):
    """The budget that limits you: a team's first, then the user's, then the key's. None when none has one."""
    for entry in [*info.get("teams", []), info.get("user_info") or {}, *info.get("keys", [])]:
        if entry and entry.get("max_budget"):
            return entry
    return None


def window(entry, now):
    """A seven_day entry for budget.py, or None without a size and a reset date to pace against."""
    limit, reset, period = entry.get("max_budget"), entry.get("budget_reset_at"), seconds(entry.get("budget_duration"))
    if not limit or limit <= 0 or not reset or not period:
        return None
    reset = datetime.fromisoformat(reset.replace("Z", "+00:00")).timestamp()
    elapsed = min(1, max(0, 1 - (reset - now) / period))
    return {"used_percentage": min(100, round(100 * (entry.get("spend") or 0) / limit, 2)),
            "resets_at": round(now + (1 - elapsed) * WEEK) if reset > now else round(reset)}


def store(out, seven_day, details):
    try:
        data = json.loads(out.read_text())
    except (OSError, ValueError):
        data = {}
    data["seven_day"], data["gateway"] = seven_day, details
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_suffix(f".{os.getpid()}.part")
    part.write_text(json.dumps(data) + "\n")
    part.replace(out)


def main():
    env = read_env(FACTORY / "my" / "gateway.env")
    base, token = env.get("ANTHROPIC_BASE_URL"), env.get("ANTHROPIC_AUTH_TOKEN")
    if not base or not token:
        return
    request = urllib.request.Request(base.rstrip("/") + "/user/info", headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request, timeout=20) as reply:
            info = json.load(reply)
    except (OSError, ValueError) as error:
        print(f"gateway usage not read: {type(error).__name__}", file=sys.stderr)
        return
    entry, now = find_budget(info), time.time()
    seven_day = window(entry, now) if entry else None
    if not seven_day:
        return
    store(OUT, seven_day, {"spend": entry.get("spend"), "max_budget": entry["max_budget"],
                           "budget_reset_at": entry.get("budget_reset_at"), "at": round(now)})
    print(f"budget {seven_day['used_percentage']:.1f}% used (${entry.get('spend') or 0:.2f} of ${entry['max_budget']:.0f})")


if __name__ == "__main__":
    main()
