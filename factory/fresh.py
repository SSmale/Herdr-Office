#!/usr/bin/env python3
"""Gives an idle agent a fresh context before new work: `fresh.py <name>`. Instructions given at start stay.

Typed as keys: a message sent with `hc send` arrives as text, not as the /clear command. A long-lived agent re-reads
its whole history on every reply, which was the largest part of what managers and developers used.

`fresh.py <name> --when-idle` is for an agent clearing itself: it returns at once, and clears once the agent has
finished and sat quiet for ten minutes. A new turn in that time means the human came back, so nothing is cleared.
"""
import json
import os
import subprocess
import sys
import time

HC = os.path.expanduser("~/.local/bin/hc")


def free(got, now, idle=0):
    """Finished its turn, with no prompt showing, for at least this many seconds."""
    return (got.get("status") or {}).get("state") in ("idle", "done") and now - got.get("status_ms", 0) / 1000 >= idle


def look(name):
    got = subprocess.run([HC, "get", name, "--json"], capture_output=True, text=True, timeout=30)
    return {} if got.returncode else json.loads(got.stdout)


def clear(name, idle=0):
    if not free(look(name), time.time(), idle):
        return False  # never interrupt work or a prompt
    subprocess.run([HC, "keys", name, *"/clear"], capture_output=True, timeout=30)
    subprocess.run([HC, "keys", name, "enter"], capture_output=True, timeout=30)
    time.sleep(3)
    return True


def when_idle(look, clear, sleep, now, quiet=600, limit=12 * 3600):
    start, since = now(), None
    while now() - start < limit:
        got = look()
        if not got:
            return
        if free(got, now()):
            if since is None:
                since = (got.get("status_ms"), now())
            if got.get("status_ms") != since[0]:
                return  # another turn came and went
            if now() - since[1] >= quiet:
                return clear()
        elif since is not None and (got.get("status") or {}).get("state") == "working":
            return
        sleep(30)


if __name__ == "__main__":
    name = sys.argv[1]
    if "--foreground" in sys.argv:
        when_idle(lambda: look(name), lambda: clear(name), time.sleep, time.time)
    elif "--when-idle" in sys.argv:
        subprocess.Popen([sys.executable, "-I", __file__, name, "--foreground"], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"{name} will be cleared after ten quiet minutes")
    else:
        clear(name)
