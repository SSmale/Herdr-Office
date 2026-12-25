"""UX-163: what a blocked agent's desk says about it: flagged to its manager, being handled, or not flagged yet.

The timer writes state/<floor>/flagged.json ({agent: {"line": text, "red": bool}}) each tick; the panel only reads it.
Names and times only, never text from a message."""
import json
import time
from pathlib import Path

import history


def acted(state, floor, name, at):
    """True when an entry in the floor's history after `at` names the agent (the manager reported or replied about it)."""
    day = time.strftime("%Y-%m-%d", time.localtime(at))
    file = state / floor / "history" / f"{day}.md"
    if not file.is_file():
        return False
    mark = time.strftime("%H:%M", time.localtime(at))
    short = name.partition("-")[2] or name
    return any(e["time"] > mark and e["who"] != short and name in e["text"] for e in history.entries(file))


def line(name, spell, replied):
    """spell: the timer's record for this blocked agent ({"n", "at", "to"}) or None."""
    if not spell or not spell.get("n"):
        return {"line": "not flagged yet", "red": True}
    if replied:
        return {"line": "manager is on it", "red": False}
    return {"line": f"flagged to {spell['to']} at {time.strftime('%H:%M', time.localtime(spell['at']))}", "red": False}


def write(state, floor, agents, spells):
    """agents: {name: state}; spells: the timer's `_blocked` record."""
    got = {n: line(n, spells.get(n), spells.get(n, {}).get("n") and acted(state, floor, n, spells[n]["at"])) for n, s in agents.items() if s == "blocked"}
    file = state / floor / "flagged.json"
    if got or file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(got))
