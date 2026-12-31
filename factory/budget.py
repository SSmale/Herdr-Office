#!/usr/bin/env python3
"""May a floor start new work? `budget.py <floor>` prints go or hold with the reason; exit 1 means hold. `--ci`: a red CI fix.

Settings are in budget.json: each floor has a pace (the 5-hour window) and a weight; "week" limits the week for all. The percentages are of the Claude plan's own limits, shared with your own use.
"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
WEEK = 7 * 86400


def read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def used(window, now):
    """(percent used, when it resets); a window that has reset counts as unused."""
    if not window:
        return None, None
    reset = window.get("resets_at")
    if isinstance(reset, str):
        reset = datetime.fromisoformat(reset.replace("Z", "+00:00")).timestamp()
    if reset and reset <= now:
        return 0, None
    return window.get("used_percentage"), reset


def pace_of(floor, config):
    """(name, limits) of a floor's pace; limits are None when it is off or the floor is unknown."""
    name = config["floors"].get(floor, {}).get("pace", "off")
    return name, config["paces"].get(name)


FRESH = 30 * 60


def current(allocation, now):
    """The treasurer's sharing, if it is recent."""
    return allocation if allocation and now - allocation.get("at", 0) < FRESH else {}


FIVE_HOURS = 5 * 3600


def ignored(limit, now):
    """Is the weekly limit ignored now? True (always) or a time that has not passed."""
    flag = limit.get("ignore")
    return flag is True or (isinstance(flag, (int, float)) and not isinstance(flag, bool) and flag > now)


def week_full(config, limits, now):
    """BL-166: the week is at its ceiling (`week.max`, default 99) and not ignored. The one rule for what stops then.
    Offline mode (`offline: true` in budget.json, set by the human) holds everything the same way until it is switched off."""
    if (config or {}).get("offline") is True:
        return True
    week, _ = used(limits.get("seven_day"), now)
    limit = (config or {}).get("week", {})
    return week is not None and week >= limit.get("max", 99) and not ignored(limit, now)


def decide(floor, config, limits, tokens, now, allocation=None, nothing_ready=(), ci=False):
    """ci: a fix for a failing check. It skips the pacing and the shares, never a ceiling or a floor that is off."""
    name, pace = pace_of(floor, config)
    if floor not in config["floors"]:
        return False, f"{floor} has no entry in budget.json"
    if not pace:
        return False, f"{floor} is set to {name}"
    five, five_reset = used(limits.get("five_hour"), now)
    week, reset = used(limits.get("seven_day"), now)
    weekly, over = "", False
    if week is not None:  # the same for every pace: the week is set apart from how fast the 5 hours are used
        limit = config["week"]
        elapsed = 1 - (reset - now) / WEEK if reset else 0
        most = min(limit["max"], elapsed * limit["max"] + limit["head_start"])
        weekly, over = f"week {week:.0f}% used (pace allows {most:.0f}% by now)", week >= (limit["max"] if ci else most)
        if ignored(limit, now):  # true, or the time until which the weekly limit is ignored (settings.py)
            weekly, over = f"week {week:.0f}% used (weekly limit ignored)", False
    also = f"; {weekly}" if weekly else ""  # whoever reports the 5 hours reports the week with it
    if five is not None and five >= pace["five_hour_max"]:
        return False, f"5-hour limit {five:.0f}% used, {name} pace stops new work at {pace['five_hour_max']}%{also}"
    if not ci and five is not None and five_reset and "five_hour_head_start" in pace:  # spread the window, to work all of it
        elapsed = max(0, 1 - (five_reset - now) / FIVE_HOURS)
        allowed = min(pace["five_hour_max"], elapsed * pace["five_hour_max"] + pace["five_hour_head_start"])
        if five >= allowed:
            return False, f"5-hour limit {five:.0f}% used, the pace allows {allowed:.0f}% by now{also}"
    if over:
        return False, f"5h {five or 0:.0f}%; {weekly}"
    if ci:
        return True, f"red CI fix, pacing skipped; 5h {five or 0:.0f}%{also}"
    weights = {f: s["weight"] for f, s in config["floors"].items() if config["paces"].get(s["pace"])}
    shared = current(allocation, now).get("weights")
    if shared is not None:  # only floors at work split the day, plus the one asking
        weights = {f: w for f, w in weights.items() if f in shared or f == floor}
    weights = {f: w for f, w in weights.items() if f == floor or f not in nothing_ready}  # no work, no claim on a share
    spent = {f: tokens.get(f, {}).get("used", 0) for f in weights}
    # shares only matter once the 5-hour budget is half gone; before that nobody is short
    if len(weights) > 1 and sum(spent.values()) and (five or 0) >= pace["five_hour_max"] / 2:
        share, fair = spent[floor] / sum(spent.values()), weights[floor] / sum(weights.values())
        if share > fair + 0.1:
            return False, f"{floor} has had {share:.0%} of today's tokens, its share is {fair:.0%}"
    if week is None and five is None:
        return True, "usage limits not seen yet"
    return True, f"5h {five or 0:.0f}%{also or ', week not seen yet'}"


def opus(floor, config, tokens, allocation=None, now=0):
    """May the floor start an Opus review? Its own daily limit, else the shared one."""
    limit = config["floors"].get(floor, {}).get("opus_daily_tokens", config.get("opus_daily_tokens", 0))
    limit = current(allocation, now).get("opus", {}).get(floor, limit)  # 0 means none
    spent = tokens.get(floor, {}).get("opus", 0)
    return spent < limit, f"Opus today: {spent:,} of {limit:,} tokens"


OPUS_FIVE_HOUR_MAX = 75  # an Opus job is large: above this it would likely be cut off part way


def parked_until(config, limits, now):
    """When the 5-hour window resets, if it is too used up to start an Opus job; else None."""
    five, reset = used(limits.get("five_hour"), now)
    if five is None or not reset or five < config.get("opus_five_hour_max", OPUS_FIVE_HOUR_MAX):
        return None
    return reset


def park(factory, agent, what, at):
    """timer.py sends it back to the agent once the window has reset."""
    path = factory / "state" / "parked.json"
    entry = {"at": datetime.fromtimestamp(at + 120).isoformat(timespec="seconds"), "to": agent,
             "message": f"PARKED: the 5-hour limit has reset. Run the Opus job that was held: {what}"}
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps([e for e in read(path) or [] if e["message"] != entry["message"]] + [entry], indent=2) + "\n")


def todays(data):
    """The floors' use from tokens.json, unless it is from another day."""
    return data.get("floors", {}) if data.get("date") == time.strftime("%Y-%m-%d") else {}


def main():
    config = read(FACTORY / "my" / "budget.json")
    allocation = read(FACTORY / "state" / "allocation.json")
    if sys.argv[1:] == ["week-full"]:
        sys.exit(0 if week_full(config, read(FACTORY / "state" / "limits.json"), time.time()) else 1)
    if "--opus" in sys.argv:
        go, why = opus(sys.argv[1], config, todays(read(FACTORY / "state" / "tokens.json")), allocation, time.time())
        print(("go: " if go else "hold: ") + why)
        sys.exit(0 if go else 1)
    board = read(FACTORY / "state" / "board.json")
    idle = {f for f, b in board.items() if b.get("known") and not b.get("ready")}  # tickets read, none ready
    go, why = decide(sys.argv[1], config, read(FACTORY / "state" / "limits.json"),
                     todays(read(FACTORY / "state" / "tokens.json")), time.time(), allocation, idle, "--ci" in sys.argv)
    name, pace = pace_of(sys.argv[1], config)
    keep = f" · {name} pace, keep busy: " + ("on" if pace and pace["nudge_minutes"] else "off")
    print(("go: " if go else "hold: ") + why + keep)
    sys.exit(0 if go else 1)


if __name__ == "__main__":
    main()
