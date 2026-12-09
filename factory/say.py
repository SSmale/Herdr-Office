#!/usr/bin/env python3
"""Messages between scripts and agents. `say.py <name> "<message>"`.

A message ends with Enter, which would answer a prompt the agent is showing. So one for an agent at a prompt waits in
state/outbox.json, and timer.py sends it once the prompt has gone.
"""
import fcntl
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # run with -I, which leaves it out
import fresh  # noqa: E402
import redact  # noqa: E402

BOX = Path(__file__).resolve().parent / "state" / "outbox.json"
HC = os.path.expanduser("~/.local/bin/hc")


def status(name):
    """None when there is no such agent."""
    got = subprocess.run([HC, "get", name, "--json"], capture_output=True, text=True, timeout=30)
    return None if got.returncode else (json.loads(got.stdout).get("status") or {}).get("state") or "idle"


def deliver(name, message):
    return subprocess.run([HC, "send", name, message], capture_output=True, timeout=30).returncode == 0


def edit(box, change):
    """Changes the waiting messages, one writer at a time."""
    box.parent.mkdir(parents=True, exist_ok=True)
    with box.with_suffix(".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        waiting = json.loads(box.read_text()) if box.exists() else []
        box.write_text(json.dumps(change(waiting)))


def keep(name, message, box=BOX):
    """For an agent that is busy: sent when it is free, on a fresh context."""
    edit(box, lambda waiting: waiting if [name, message, "fresh"] in waiting else [*waiting, [name, message, "fresh"]])


def send(name, message, state=status, put=deliver, box=BOX):
    """True when sent or kept for later; False when there is nobody of that name."""
    message = redact.clean(message)
    now = state(name)
    if now is None:
        return False
    if now == "blocked":
        edit(box, lambda waiting: waiting if [name, message] in waiting else [*waiting, [name, message]])
        return True
    return put(name, message)


def flush(state=status, put=deliver, box=BOX, clear=fresh.clear):
    """Sends what was kept, to whoever is free now. A message for an agent that has gone is dropped."""
    def change(waiting):
        kept = []
        started = set()
        for name, message, *new in waiting:
            now = state(name)
            if new and now is not None and (now not in ("idle", "done") or name in started):
                kept.append([name, message, *new])
                continue
            if new and now is not None:
                clear(name)
                started.add(name)
            if now == "blocked" or (now is not None and not put(name, message)):
                kept.append([name, message, *new])
        return kept
    if box.exists():
        edit(box, change)


if __name__ == "__main__":
    send(sys.argv[1], sys.argv[2])
