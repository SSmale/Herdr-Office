#!/usr/bin/env python3
"""Notification hook (permission_prompt): records that an agent stopped on a tool permission prompt.

Read-only: it writes one line to factory/state/prompts.jsonl (not committed) with the time, floor, role, tool and the
command shape (the program and, for git-like tools, its subcommand; never arguments, paths or values), and changes
no permission. `promptlog.py report [days]` counts the stops per tool and floor, lists repeated shapes, and works
out each wait from the session log.
"""
import calendar
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
LOG = FACTORY / "state" / "prompts.jsonl"
WITH_SUB = {"git", "gh", "glab", "npm", "npx", "cargo", "docker", "make", "hc", "python3", "sh"}
WORD = re.compile(r"[A-Za-z][A-Za-z0-9_.+-]{0,30}$")


def shape(tool, tool_input):
    """The part of a call that is safe to keep: the tool, and for Bash the program and its subcommand."""
    if tool != "Bash":
        return tool
    words = str((tool_input or {}).get("command", "")).split()
    while words and "=" in words[0]:  # leading VAR=value
        words = words[1:]
    if not words:
        return "Bash"
    prog = os.path.basename(words[0])
    if not WORD.match(prog):
        return "Bash other"
    rest, skip = [], False
    for w in words[1:]:
        if skip:
            skip = False
        elif w in ("-C", "-c", "-R", "--repo"):  # an option that takes a value: the value is a path or setting
            skip = True
        elif not w.startswith("-"):
            rest.append(w)
    if prog in WITH_SUB and rest and WORD.match(rest[0]):
        return f"Bash {prog} {rest[0]}"
    return f"Bash {prog}"


def last_call(transcript):
    """The newest tool call in the session log: (name, input, id), or None."""
    try:
        with open(transcript, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 400_000))
            tail = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return None
    for line in reversed(tail):
        try:
            content = json.loads(line).get("message", {}).get("content")
        except ValueError:
            continue
        for item in reversed(content if isinstance(content, list) else []):
            if isinstance(item, dict) and item.get("type") == "tool_use":
                return item.get("name", ""), item.get("input") or {}, item.get("id", "")
    return None


def who():
    """(floor, role) of this terminal from its herdr labels."""
    try:
        got = subprocess.run([os.path.expanduser("~/.local/bin/hc"), "get", os.environ["HC_TERMINAL_ID"], "--json"],
                             capture_output=True, text=True, timeout=10)
        labels = json.loads(got.stdout).get("labels", {})
        return labels.get("floor", ""), labels.get("role", "")
    except (KeyError, OSError, ValueError, subprocess.SubprocessError):
        return "", ""


def entry(payload, now, floor, role):
    call = last_call(payload.get("transcript_path", ""))
    said = re.search(r"use (\w+)", str(payload.get("message", "")))
    tool = call[0] if call else (said.group(1) if said else "")
    return {"t": now, "floor": floor, "role": role, "tool": tool,
            "shape": shape(tool, call[1]) if call else tool,
            "id": call[2] if call else "", "log": payload.get("transcript_path", "")}


def waits(rows):
    """Seconds each prompt waited: from the prompt to the call's result in the session log."""
    out = []
    for row in rows:
        end = None
        try:
            with open(row["log"], errors="replace") as lines:
                for line in lines:
                    if row["id"] and row["id"] in line and '"tool_result"' in line:
                        stamp = json.loads(line).get("timestamp", "")
                        end = calendar.timegm(time.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S"))
                        break
        except (OSError, ValueError):
            pass
        out.append(max(0, end - row["t"]) if end else None)
    return out


def report(rows, days):
    if not rows:
        return f"No permission prompts logged in the last {days} days.\n"
    first = time.strftime("%Y-%m-%d", time.gmtime(min(r["t"] for r in rows)))
    last = time.strftime("%Y-%m-%d", time.gmtime(max(r["t"] for r in rows)))
    ws = waits(rows)
    out = [f"{len(rows)} prompt stops, {first} to {last}", "", "Per tool:"]
    out += [f"- {k}: {n}" for k, n in Counter(r["tool"] for r in rows).most_common()]
    out += ["", "Per floor:"] + [f"- {k or '?'}: {n}" for k, n in Counter(r["floor"] for r in rows).most_common()]
    out += ["", "Repeated shapes (3 or more stops earn an allow rule):"]
    for k, n in Counter(r["shape"] for r in rows).most_common():
        if n >= 3:
            own = [w for r, w in zip(rows, ws) if r["shape"] == k and w is not None]
            out.append(f"- {k}: {n}" + (f", median wait {sorted(own)[len(own) // 2]:.0f}s" if own else ""))
    known = sorted(w for w in ws if w is not None)
    if known:
        out += ["", f"Waits known for {len(known)}: median {known[len(known) // 2]:.0f}s, longest {known[-1]:.0f}s"]
    return "\n".join(out) + "\n"


def load(days, path=LOG):
    try:
        rows = [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]
    except OSError:
        return []
    return [r for r in rows if r.get("t", 0) >= time.time() - days * 86400]


def main(argv):
    if argv[:1] == ["report"]:
        days = int(argv[1]) if len(argv) > 1 else 14
        sys.stdout.write(report(load(days), days))
        return 0
    try:
        payload = json.load(sys.stdin)
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a") as f:
            f.write(json.dumps(entry(payload, time.time(), *who())) + "\n")
    except Exception:
        pass  # a log must never get in the agent's way
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
