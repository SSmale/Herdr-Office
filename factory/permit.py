#!/usr/bin/env python3
"""One-time permissions: a manager asks to run one blocked command, and only the human can allow it.

  permit.py ask '<command>' '<why>'   managers only: puts the question to the human
  permit.py answered                  front desk hook: reads the human's own reply from the question box
  permit.py check                     front desk hook: refuses anything that would answer for the human

An allowed command runs once, exactly as written, by that floor's manager, within 24 hours. state/permits.log keeps
every request, decision and use.
"""
import fcntl
import json
import os
import re
import secrets
import shlex
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
SCRIPT = FACTORY / "permit.py"
ALLOW = "Allow once"
LASTS = 24 * 3600
MARK = re.compile(r"\[permit ([0-9a-f]{8})\]$")


@contextmanager
def store(factory):
    """The permits, saved on the way out. Locked: a permission must not be used twice."""
    state = factory / "state"
    state.mkdir(parents=True, exist_ok=True)
    with open(state / "permits.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path = state / "permits.json"
        permits = json.loads(path.read_text()) if path.exists() else {}
        yield permits
        path.write_text(json.dumps(permits, indent=1) + "\n")


def log(factory, now, word, key, p):
    with open(factory / "state" / "permits.log", "a") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now))} {word} {p['floor']} {key}: {p['command']}\n")


def ask(factory, floor, command, why, now):
    """Saves the request and puts it on the floor's questions. The command is shown whole."""
    command, why = command.strip(), " ".join(why.split())
    if not command or "\n" in command or len(command) > 400 or not why or len(why) > 200:
        raise ValueError("give one command on one line (400 characters at most) and why (200 at most)")
    key = secrets.token_hex(4)
    # " | " would split the question into choices
    shown = command.replace(" | ", " ¦ ")
    pipe = " (¦ is a pipe)" if shown != command else ""
    question = f"Allow once? {why.replace(' | ', ' ¦ ')} Run: {shown}{pipe} [permit {key}]"
    with store(factory) as permits:
        permits[key] = {"floor": floor, "command": command, "question": question, "status": "asked", "at": now}
        log(factory, now, "asked", key, permits[key])
    path = factory / "state" / floor / "questions.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(f"- [ ] manager: {question} | {ALLOW} | No\n")
    return key


def key_of(q):
    mark = MARK.search(q["question"])
    return mark.group(1) if mark else None


def decide(factory, q, answer, now):
    """The human's answer to a permission question. Says whether it is now allowed."""
    with store(factory) as permits:
        key = key_of(q)
        p = permits.get(key)
        # what the human read must be what was asked for
        if not p or p["floor"] != q["floor"] or p["question"] != q["question"] or p["status"] == "used":
            return False
        p["status"], p["at"] = "allowed" if answer == ALLOW else "refused", now
        log(factory, now, p["status"], key, p)
        return p["status"] == "allowed"


def allowed(factory, q):
    with store(factory) as permits:
        return permits.get(key_of(q), {}).get("status") == "allowed"


def use(factory, floor, command, now):
    """Spends the permission for exactly this command, if there is one."""
    if not (factory / "state" / "permits.json").exists():
        return False
    with store(factory) as permits:
        for key, p in permits.items():
            if p["floor"] == floor and p["command"] == command.strip() and p["status"] == "allowed" and now - p["at"] <= LASTS:
                p["status"] = "used"
                log(factory, now, "used", key, p)
                return True
    return False


def answered(factory, event, names, now):
    """The question box's own result, so that an agent passing the answer on cannot change it."""
    replies = (event.get("tool_response") or {}).get("answers") or {}
    for shown, answer in replies.items():
        mark = MARK.search(shown)
        if not mark:
            continue
        with store(factory) as permits:
            p = permits.get(mark.group(1))
        if p and shown == f"{names.get(p['floor'], p['floor'])}: {p['question']}":
            decide(factory, {"floor": p["floor"], "question": p["question"]}, answer, now)


def human_may(name, floors):
    """Whether a terminal of this name may answer for the human: no factory agent may."""
    return not any((name or "").startswith(f + "-") for f in [*floors, "building"])


def terminal():
    """This terminal's hc name, or None outside herdr."""
    if not os.environ.get("HC_TERMINAL_ID"):
        return None
    got = subprocess.run([os.path.expanduser("~/.local/bin/hc"), "get", os.environ["HC_TERMINAL_ID"], "--json"],
                         capture_output=True, text=True, check=True, timeout=30)
    return json.loads(got.stdout).get("name")


def one_desk_command(command):
    """desk.py next, answer, skip or park, with nothing chained, redirected or substituted."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        words = list(lexer)
    except ValueError:
        return False
    return (words[:3] == ["python3", "-I", str(FACTORY / "desk.py")] and words[3:4] in (["next"], ["answer"], ["skip"], ["park"])
            and not any(w and set(w) <= set("();<>|&") for w in words) and not re.search(r"\$\(|`|\n", command))


def note_refusal(factory, agent, why, now, command=""):
    """Kept so health.py can tell the building manager when an agent keeps being refused the same thing."""
    try:
        (factory / "state").mkdir(exist_ok=True)
        with open(factory / "state" / "refusals.log", "a") as log:
            log.write(json.dumps({"t": now, "agent": agent, "why": why, "command": command[:300]}) + "\n")
    except OSError:
        pass  # a refusal still stands without its record


def refusals(factory):
    try:
        return [json.loads(line) for line in (factory / "state" / "refusals.log").read_text().splitlines()]
    except (OSError, ValueError):
        return []


def check(event):
    """Why the front desk may not make this call, or None."""
    call = event.get("tool_input") or {}
    if event.get("tool_name") == "AskUserQuestion" and (call.get("answers") or call.get("annotations")):
        return "only the human fills in answers"
    if event.get("tool_name") == "Bash" and not one_desk_command(call.get("command", "")):
        return ("the front desk only runs desk.py next, answer, skip and park. One per command, written as "
                f"python3 -I {FACTORY / 'desk.py'} ...: no cd, && or ;, and run several as separate calls")
    return None


def main(args):
    if args[:1] == ["ask"] and len(args) == 3:
        got = subprocess.run([os.path.expanduser("~/.local/bin/hc"), "get", os.environ["HC_TERMINAL_ID"], "--json"],
                             capture_output=True, text=True, check=True)
        name = json.loads(got.stdout)["name"]
        if not name.endswith("-manager"):
            print("only a floor manager may ask")
            return 1
        try:
            ask(FACTORY, name.removesuffix("-manager"), args[1], args[2], time.time())
        except ValueError as e:
            print(e)
            return 1
        print("asked. Carry on with other work; ANSWER <file> says whether you may run it.")
        return 0
    if args == ["answered"]:
        floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
        if not human_may(terminal(), [f["id"] for f in floors]):
            return 1
        answered(FACTORY, json.load(sys.stdin), {f["id"]: f["name"] for f in floors}, time.time())
        return 0
    if args == ["check"]:
        why = check(json.load(sys.stdin))
        if why:
            note_refusal(FACTORY, "front-desk", why, time.time())
            print(f"Factory rule: {why}.", file=sys.stderr)
            return 2
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
