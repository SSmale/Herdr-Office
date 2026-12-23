#!/usr/bin/env python3
"""Reports for a sandboxed Codex agent: it cannot run `hc`, so it writes a report file and this runs report.py for it.

  codex_outbox.py <floor> <agent>            watch until the launcher's shell is gone (HC_TERMINAL_ID names the agent's terminal)

The agent writes `factory/state/<floor>/outbox-<agent>/<name>.json`:
  {"state": "done|blocked|needs-you|idle", "result": "...", "ask": [], "note": [], "todo": [], "drop": [], "reword_of": [], "re": []}
and reads `<name>.out` for report.py's answer (a refusal says what to change). Nothing here loosens report.py: it checks the
same things it checks for a Claude agent. The file is renamed to `<name>.done` once handled.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
STATES = {"done", "blocked", "needs-you", "idle"}
LISTS = {"ask": "--ask", "note": "--note", "todo": "--todo", "drop": "--drop", "reword_of": "--reword-of", "re": "--re"}


def command(report):
    """The report.py command line for one report file's content; ValueError when the file is not a report."""
    if not isinstance(report, dict) or report.get("state") not in STATES or not isinstance(report.get("result"), str):
        raise ValueError('a report needs "state" (done, blocked, needs-you or idle) and "result" (text)')
    argv = [sys.executable, "-I", str(FACTORY / "report.py"), report["state"], report["result"]]
    for key, flag in LISTS.items():
        items = report.get(key, [])
        if not isinstance(items, list) or not all(isinstance(x, str) for x in items):
            raise ValueError(f'"{key}" must be a list of text')
        for item in items:
            argv += [flag, item]
    return argv


def handle(path, terminal):
    """Run one report file; the answer goes to the .out file beside it."""
    try:
        argv = command(json.loads(path.read_text()))
        got = subprocess.run(argv, capture_output=True, text=True, env={**os.environ, "HC_TERMINAL_ID": terminal})
        answer = (got.stdout + got.stderr).strip() or f"exit {got.returncode}"
    except (ValueError, OSError) as e:
        answer = f"not reported: {e}"
    path.with_suffix(".out").write_text(answer + "\n")
    path.rename(path.with_suffix(".done"))


def main():
    floor, agent = sys.argv[1:3]
    terminal = os.environ["HC_TERMINAL_ID"]
    box = FACTORY / "state" / floor / f"outbox-{agent}"
    box.mkdir(parents=True, exist_ok=True)
    parent = os.getppid()
    while os.getppid() == parent:  # the launcher's shell ended: nobody is left to report for
        for path in sorted(box.glob("*.json")):
            handle(path, terminal)
        time.sleep(2)


if __name__ == "__main__":
    main()
