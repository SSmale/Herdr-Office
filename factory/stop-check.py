#!/usr/bin/env python3
"""Stop hook: an agent that stops with a message of the human's unanswered, or blocked with nothing asked, continues once.

Prints {"decision": "block", "reason": ...} to keep it working. `stop_hook_active` (already continuing because of a
stop hook) gives nothing: that is the one retry. Any error gives nothing, so a broken check never traps an agent.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replies  # noqa: E402


def terminal():
    """(<floor>-<agent>, labels) of this terminal."""
    got = subprocess.run([str(Path.home() / ".local/bin/hc"), "get", os.environ["HC_TERMINAL_ID"], "--json"],
                         capture_output=True, text=True, check=True, timeout=10)
    data = json.loads(got.stdout)
    return data["name"], data.get("labels", {})


def main(factory):
    try:
        if json.loads(sys.stdin.read() or "{}").get("stop_hook_active") or not os.environ.get("HC_TERMINAL_ID"):
            return 0
        name, labels = terminal()
        floor, _, agent = name.rpartition("-")
        if not floor or agent == "manager":
            return 0
        lines = replies.unanswered(factory, floor, agent)
        problems = [x for x in lines if x.startswith("unanswered ")]
        if labels.get("state") == "blocked" and not any(x.startswith("open ") for x in lines):
            problems.append("your last report was blocked and nothing is asked of the human")
        if not problems:
            return 0
        reason = ("You are stopping but: " + "; ".join(problems) + f". Run one report command: python3 -I {factory}/report.py "
                  "done|blocked|needs-you \"<result>\" with --re <file> for each message, and --ask or --todo for what unblocks you.")
        print(json.dumps({"decision": "block", "reason": reason}))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(__file__).resolve().parent))
