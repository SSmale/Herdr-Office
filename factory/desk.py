#!/usr/bin/env python3
"""The front desk's questions: what the floors are waiting to hear, asked in the Claude app.

  desk.py next                    up to four open questions, as JSON
  desk.py answer <id> "<answer>"  saves the answer, tells whoever asked, ticks the question off
  desk.py skip <id>               not asked again (it stays on the panel)
  desk.py order                   every open question, ranked, and the to-do list, for the panel
  desk.py park <id>               moves a question to the human's to-do list
  desk.py done <id> ["<note>"]    ticks a to-do off and tells whoever left it
  desk.py reply <id> "<message>"  sends a message about a to-do, which stays open
  desk.py give <id> "<answer>"    the panel's answer to a question, on any floor
  desk.py dismiss <id>            closes a question and tells whoever asked
  desk.py moot <id> ["<why>"]     the human or its asker closes a question nothing can act on; recorded in state/closed.jsonl
  desk.py escalate <id>           the human only: tells the floor's manager and the building manager; it stays open
  desk.py outdated <id>           marks a question out of date: tells the floor's manager (STALE), logs it, closes it
  desk.py post [--hold] <floor> "<text>"   the panel's inbox message to a floor's manager
  desk.py post-ba <floor> "<text>"  the same, to the floor's business analyst (a Comment on a ticket)
  desk.py note <floor>            (hook) what the human typed straight into a manager, stdin, goes through the inbox flow
  desk.py type <agent> "<text>"   the panel's chat box, typed to that agent; refused at a prompt, so Enter answers nothing
  desk.py release <floor/name>    Send now: delivers a held message (to an off floor, or over the usage limit) at once
  desk.py cancel <floor/name>     cancels a held message: kept as a record, never delivered (UX-068)
  desk.py uncancel <floor/name>   Undo of cancel: held again
  desk.py followup <floor> <agent> "<earlier>" "<its reply>" "<text>"   the reading dialog's Send reply
  desk.py plan-open <ticket id>   FA-050: where that ticket's plan is, as JSON {floor, file, text}
  desk.py plan <ticket id> approve|changes [--again] ["<comments>"]   the plan review's button: sets the plan, tells the floor's manager
  desk.py seen <id>               a reply was opened, so that item leaves the sent list
  desk.py seen-all                 the same for every item with a reply

Only floors with a running manager are asked about. Floors that are switched on come first, then the most critical
questions (security, production, failing builds; then merges and blocks; planning last).
"""
import base64
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # run with -I, which leaves it out
import community  # noqa: E402
import viapath  # noqa: E402
import fresh  # noqa: E402
import holding  # noqa: E402
import permit  # noqa: E402
import proxy  # noqa: E402
import board  # noqa: E402
import plan  # noqa: E402
import question as asking  # noqa: E402
import remote  # noqa: E402
import replies  # noqa: E402
import todo  # noqa: E402

FACTORY = Path(__file__).resolve().parent
viapath.fix()  # a via (docker, ssh) is found even when the panel started this without the shell PATH
HC = os.path.expanduser("~/.local/bin/hc")


def questions(factory, floors, file="questions.md"):
    """Every open question of these floors."""
    found = []
    for floor in floors:
        path = factory / "state" / floor / file
        for line in path.read_text().splitlines() if path.exists() else []:
            match = re.match(r"- \[ \] ([\w-]+): (.+)$", line)
            if match:
                asker, text = match.groups()
                question, *parts = [part.strip() for part in text.split(" | ")]
                choices = [p for p in parts if not re.match(r"(why|pick):", p, re.I)]
                key = hashlib.sha1(f"{floor} {line}".encode()).hexdigest()[:8]
                if any(f["id"] == key for f in found):  # a queue entry written twice is one question
                    continue
                found.append({"id": key, "floor": floor, "from": asker, "question": question, "why": asking.parse(text)["why"],
                              "choices": choices, "line": line})
    return found


URGENT = re.compile(r"secur|leak|expos|vulnerab|cors|production|deploy|data loss|drops? |failing|\bred\b", re.I)
BLOCKING = re.compile(r"merge|push|block|held|hold|wait|refus|retry", re.I)


def critical(q):
    """How much hangs on a question: higher first."""
    if permit.key_of(q):  # a manager is stopped until this is answered
        return 7
    if q["question"].startswith("EPIC"):  # planning: nothing is waiting on it today
        return 0
    said = f"{q['question']} {q.get('why', '')}"
    score = 5 if URGENT.search(said) else 3 if BLOCKING.search(said) else 1
    return score + (q["from"] in ("manager", "sec"))


def pick(found, skipped, active=None, count=4):
    """Active floors first, then the most critical; equals go one floor after another."""
    waiting = list({q["id"]: q for q in found if q["id"] not in skipped}.values())
    turns, turn = {}, {}
    for q in waiting:
        key = (q["floor"], critical(q))
        turn[q["id"]] = turns[key] = turns.get(key, -1) + 1
    return sorted(waiting, key=lambda q: (active is not None and q["floor"] not in active, -critical(q), turn[q["id"]]))[:count]


def order(found, active):
    """Every question, ranked as the desk asks them, for the panel (which also shows skipped ones)."""
    return [{"floor": q["floor"], "from": q["from"], "text": q["line"].split(": ", 1)[1], "id": q.get("id", "")}
            for q in pick(found, set(), active, count=len(found))]


def drafts_waiting(factory, ids):
    """{floor: n} of community drafts waiting for Send, on floors with `CM` in their roles (UX-112)."""
    floors = json.loads((factory / "my" / "floors.json").read_text())["floors"]
    cm = {f["id"] for f in floors if f["id"] in ids and "CM" in (f.get("roles") or [])}
    return community.waiting(factory / "state", cm)


def labels_today(factory, ids):
    """{floor: n} of label calls the community manager made today (FA-059), on floors with `CM` in their roles."""
    floors = json.loads((factory / "my" / "floors.json").read_text())["floors"]
    return community.labels_waiting(factory / "state", {f["id"] for f in floors if f["id"] in ids and "CM" in (f.get("roles") or [])})


def findings_waiting(factory, ids):
    """{floor: n} of lines in the last `conventions.py sweep` (FA-174), floors with none left out."""
    out = {}
    for i in ids:
        try:
            n = len([x for x in (factory / "state" / i / "conventions-sweep.txt").read_text().splitlines() if x.strip()])
        except OSError:
            n = 0
        if n:
            out[i] = n
    return out


def raised(factory, ids, now):
    """When each open question or to-do was first seen (UX-104), kept in state/raised.json; answered ones are dropped."""
    path = factory / "state" / "raised.json"
    try:
        seen = json.loads(path.read_text())
    except (OSError, ValueError):
        seen = {}
    kept = {i: seen.get(i, int(now)) for i in ids}
    if kept != seen:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(kept))
    return kept


def active_floors(factory=FACTORY):
    """Floors whose pace is not off."""
    config = json.loads((factory / "my" / "budget.json").read_text())
    return {floor for floor, s in config["floors"].items() if config["paces"].get(s["pace"])}


def named(q, factory=FACTORY):
    """The question as the app's box shows it: the floor in front, why under it, and a description on each choice."""
    floors = json.loads((factory / "my" / "floors.json").read_text())["floors"]
    floor = next((f["name"] for f in floors if f["id"] == q["floor"]), q["floor"])
    parsed = asking.parse(q["line"].split(": ", 1)[1])
    why = f"\nWhy: {parsed['why']}" if parsed["why"] else ""
    options = [{"label": c["label"] + (" (Recommended)" if c["recommended"] else ""), "description": c["consequence"] or c["label"]}
               for c in parsed["choices"]]
    return {"id": q["id"], "floor": q["floor"], "from": q["from"], "question": f"{floor}: {q['question']}{why}",
            "multiSelect": parsed["any"], "options": options}


def todos(factory, floors):
    """Every open item on the human's to-do list."""
    return [{**t, "text": t["line"].split(": ", 1)[1]} for t in questions(factory, floors, "todos.md")]


def floors_of(factory):
    try:
        return json.loads((factory / "my" / "floors.json").read_text())["floors"]
    except (OSError, ValueError, KeyError):
        return []


def tick(factory, q, file):
    path = factory / "state" / q["floor"] / file
    ticked = q["line"].replace("- [ ]", "- [x]", 1)  # whole lines: "!1" is not "!12"
    path.write_text("".join(ticked + line[len(q["line"]):] if line.rstrip("\n") == q["line"] else line for line in path.read_text().splitlines(True)))
    if remote_floor(f"{q['floor']}-manager", floors_of(factory)):  # the next read of the node would open it again
        remote.closed_here(path.parent, file, q["line"])


def park(factory, q):
    """Moves a question to the to-do list, for when the human can get to it."""
    todo.add(factory / "state" / q["floor"], q["from"], todo.from_question(q["from"], q["question"], q["choices"], q["why"]))
    tick(factory, q, "questions.md")


def finish(factory, item, note, tell, now):
    """The human has done a to-do: tell whoever left it."""
    return record(factory, item, note or "Done.", tell, now, "DONE", "todos.md")


def reply(factory, item, message, tell, now):
    """The human has something to say about a to-do: tell whoever left it, and keep it listed."""
    return record(factory, item, message, tell, now, "MESSAGE", None, mine=True)


def record(factory, q, answer, tell, now, word="ANSWER", list_file="questions.md", mine=False, running=None, hold=False):
    """tell(agent name, message) says whether it arrived. The question stays open if it did not.
    mine: the human's own answer, so it is listed with what they sent.
    hold: the human chose snailmail (UX-064): held whatever the floor and the limit."""
    stamp = time.strftime("%Y-%m-%dT%H-%M-%S", time.gmtime(now)) + f"-{q['id']}"
    inbox = factory / "inbox" / q["floor"]
    inbox.mkdir(parents=True, exist_ok=True)
    file = inbox / f"{stamp}-{word.lower()}.md"
    asked = q["line"].split(": ", 1)[1]
    label = {"ANSWER": ("Question", "Answer"), "DISMISSED": ("Question", "Dismissed")}.get(word, ("To-do", "The human says"))
    file.write_text(f"---\nfloor: {q['floor']}\nstatus: new\n---\n\n{label[0]} from {q['from']}: {asked}\n\n{label[1]}: {answer}\n")
    message = f"{word} {file}"
    if not list_file:
        message += " (the human wrote about your to-do; it stays on their list)"
    if mine and running is not None and (hold or holding.must_queue(factory, q["floor"], running, now)):
        holding.hold(file, f"{q['floor']}-{q['from']}", message)
    elif not (tell(f"{q['floor']}-{q['from']}", message) or tell(f"{q['floor']}-manager", message)):
        return False
    if mine:
        replies.sent(factory, q["floor"], file.name, q["from"], f"{asked.split(' | ')[0]} → {answer}", now)
    if mine and word == "ANSWER" and not permit.key_of(q):  # the proxy owner learns from it (factory/proxy.py)
        try:
            found = asking.parse(asked)
            proxy.log(factory, q["floor"], found["question"], answer, found["why"], now)
        except OSError:
            pass  # never stops an answer from being sent
    if list_file:
        tick(factory, q, list_file)
    return True


def answer(factory, q, said, tell, now, panel, running=None, hold=False):
    """The human's answer. A permission is granted here only from the panel; the app's is read from the box itself."""
    if permit.key_of(q):
        if panel:
            permit.decide(factory, q, said, now)
        if permit.allowed(factory, q):
            said = f"{permit.ALLOW}. Run exactly that command, on its own, within 24 hours."
        elif said == permit.ALLOW:
            return False
        else:
            said = f"Not allowed. {said}"
    return record(factory, q, said, tell, now, mine=True, running=running, hold=hold)


def dismiss(factory, q, tell, now):
    """Closes a question the human will not answer. Says whether the asker heard."""
    if permit.key_of(q):
        permit.decide(factory, q, "Dismissed", now)
    told = record(factory, q, "No answer is coming: the human dismissed this. Carry on without it; do not ask again.",
                  tell, now, "DISMISSED")
    if not told:
        tick(factory, q, "questions.md")
    return told


def moot(factory, q, by, why, now):
    """A question nothing can act on any more is closed, by the human or its asker only. Records who and why."""
    if by != "the human" and by != f"{q['floor']}-{q['from']}":
        return False, "only the human or its asker may close it"
    if permit.key_of(q):
        permit.decide(factory, q, "Closed (moot)", now)
    (factory / "state").mkdir(parents=True, exist_ok=True)
    with (factory / "state" / "closed.jsonl").open("a") as out:
        out.write(json.dumps({"at": int(now), "floor": q["floor"], "from": q["from"], "by": by, "why": why,
                              "question": q["question"]}) + "\n")
    tick(factory, q, "questions.md")
    return True, "closed"


def from_box(factory, floors, q, said, tell, now):
    """The human's own choice in the Claude-app box: "Escalate", or "Close: <why>". None for any other answer.
    The choice is the authority; the front desk never picks either by itself (its role text)."""
    word = said.strip()
    if word.lower() == "escalate":
        return escalate(factory, floors, q["id"], tell, now, again=True)
    if re.match(r"close\b", word, re.I):
        return moot(factory, q, "the human", word[5:].lstrip(" :-") or "no longer applies", now)
    return None


def out_of_date(factory, q, tell, now):
    """UX-065: the human marks a question out of date. The floor's manager is told (STALE) to update or withdraw it;
    the mark is logged with the question's age and who asked, for the weekly review. Closed only if the manager heard."""
    path = factory / "state" / q["floor"] / "questions.md"
    age = int(now - path.stat().st_mtime) if path.exists() else 0  # the file's last change: the question's age at most
    if not tell(f"{q['floor']}-manager", f"STALE {q['question']} (asked by {q['from']}): out of date; update or withdraw it, and report why it was still open"):
        return False
    log = factory / "state" / "stale.jsonl"
    with log.open("a") as out:
        out.write(json.dumps({"at": int(now), "floor": q["floor"], "from": q["from"], "question": q["question"],
                              "age_s": max(age, 0)}) + "\n")
    tick(factory, q, "questions.md")
    return True


def post(factory, floor, text, tell, now, running=None, role="manager", hold=False):
    """Saves what the human typed and tells the floor's manager (or another role, e.g. the analyst). The file is kept either way.
    running: the floors with a manager; a message to another, or sent over the usage limit, is held (holding.py).
    hold: the human chose snailmail (UX-064): held whatever the floor and the limit."""
    inbox = factory / "inbox" / floor
    inbox.mkdir(parents=True, exist_ok=True)
    file = inbox / f"{time.strftime('%Y-%m-%dT%H-%M-%S', time.gmtime(now))}.md"
    file.write_text(f"---\nfloor: {floor}\nstatus: new\n---\n\n{text}\n")
    replies.sent(factory, floor, file.name, role, text, now)
    if running is not None and (hold or holding.must_queue(factory, floor, running, now)):
        holding.hold(file, f"{floor}-{role}", f"INBOX {file}")
        return True
    return tell(f"{floor}-{role}", f"INBOX {file}")


def follow_up(factory, floor, to, earlier, reply, text, tell, now):
    """The human answers an agent's reply: the file holds the earlier message, the reply and the new text.
    It goes to the agent it was sent to, else the floor's manager. Nothing is kept if nobody was reached."""
    text = text.strip()
    if not text:
        return False
    inbox = factory / "inbox" / floor
    inbox.mkdir(parents=True, exist_ok=True)
    file = inbox / f"{time.strftime('%Y-%m-%dT%H-%M-%S', time.gmtime(now))}-reply.md"
    file.write_text(f"---\nfloor: {floor}\nstatus: new\n---\n\nEarlier message from the human: {earlier}\n\n"
                    f"Your reply: {reply}\n\nThe human now writes: {text}\n")
    for who in dict.fromkeys([to, "manager"]):
        if tell(f"{floor}-{who}", f"INBOX {file}"):
            replies.sent(factory, floor, file.name, who, text, now)
            return True
    file.unlink()
    return False


MACHINE = re.compile(r"^\s*(<|[A-Z]{3,}( |:|$)|\[)")  # INBOX, ANSWER, HEALTH, DIGEST, TRIAGE, STAFF, IDEA, an <hc> tag


def note(factory, floor, text, now):
    """A message the human typed straight into a manager (Claude app or terminal), put through the panel's inbox flow:
    saved, listed under Your messages, and answered by `report.py --re`. Returns the file, or None for machine text."""
    text = text.strip()
    if not text or MACHINE.match(text) or text.startswith("/"):
        return None
    inbox = factory / "inbox" / floor
    inbox.mkdir(parents=True, exist_ok=True)
    holding.delivered(factory, floor, text)
    file = inbox / f"{time.strftime('%Y-%m-%dT%H-%M-%S', time.gmtime(now))}.md"
    file.write_text(f"---\nfloor: {floor}\nstatus: new\n---\n\n{text}\n")
    replies.sent(factory, floor, file.name, "manager", text, now)
    return file


def escalated(factory):
    """The ids of what the human has already escalated (UX-095)."""
    file = factory / "state" / "escalated.json"
    return json.loads(file.read_text()) if file.is_file() else []


def escalate(factory, floors, item, tell, now, again=False):
    """Sends a question, to-do or message of the human to its floor's manager and the building manager, with where it came from.
    Marks it escalated; it stays open. A second time needs `again`. Returns (ok, what to say)."""
    found = next((x for x in questions(factory, floors) if x["id"] == item), None)
    kind = "question"
    if not found:
        found, kind = next((x for x in todos(factory, floors) if x["id"] == item), None), "to-do"
    if found:
        text, who, age = found.get("question") or found["text"], found["from"], None
    else:
        found, kind = next((x for x in replies.listing(factory, floors, now) if x["id"] == item), None), "message"
        if not found:
            return False, "no open item with that id"
        text, who, age = found["text"], found["to"], int((now - found["at"]) // 60) if "at" in found else None
    if item in escalated(factory) and not again:
        return False, "already escalated: press again to send it once more"
    where = f"{kind} on floor {found['floor']}, with {who}" + (f", {age} min old" if age is not None else "")
    if kind == "message":
        where = f"message the human sent to {who} on floor {found['floor']}" + (f", {age} min without a reply" if age is not None and not found["reply"] else "")
    message = f"ESCALATE from the human: {where}. It stays open for whoever it was meant for. Text: {' '.join(text.split())[:1500]}"
    names = list(dict.fromkeys([f"{found['floor']}-manager", "building-manager"] if found["floor"] != "building" else ["building-manager"]))
    reached = [n for n in names if tell(n, message)]
    if not reached:
        return False, "not sent: nobody could be told"
    (factory / "state").mkdir(parents=True, exist_ok=True)
    (factory / "state" / "escalated.json").write_text(json.dumps(sorted(set(escalated(factory)) | {item})))
    return True, "escalated to " + " and ".join(reached)


def asked(factory, ids):
    """Remembers what is in the front desk's box."""
    path = factory / "state" / "asked.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ids))


def stale(factory, found):
    """Whether a question in the box has been closed somewhere else. found: the open questions."""
    path = factory / "state" / "asked.json"
    ids = json.loads(path.read_text()) if path.exists() else []
    return bool(set(ids) - {q["id"] for q in found})


def remote_floor(name, floors=None):
    """The floor of a machine that an agent named <floor>-<role> belongs to, or None."""
    if floors is None:
        try:
            floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
        except (OSError, ValueError):
            return None
    return next((f for f in floors if f.get("machine") and name.startswith(f["id"] + "-")), None)


def remote_tell(floor, name, message, run, root=None):
    """Tells an agent on a node. A file the message names (INBOX/ANSWER <file>) is copied to the node's inbox first and the path
    made the node's own, since the node cannot read this machine's. run(argv) is the floor's hc; returns its stdout or None."""
    root = Path(root or FACTORY)
    try:
        listing = json.loads(run(["ls", "--json"]) or "{}")
        found = next(t for t in listing.get("terminals", []) if t.get("name") == name and t["address"].startswith(floor["machine"] + "/"))
        if (found.get("status") or "") == "blocked":
            return False
    except (StopIteration, ValueError, KeyError):
        return False
    base = floor.get("node_factory") or (floor.get("checkout") or "").rstrip("/") + "/factory"
    for word in message.split():
        path = Path(word)
        if path.is_absolute() and path.is_file() and root / "inbox" in path.parents:
            there = f"{base}/inbox/{floor['id']}/{path.name}"
            body = base64.b64encode(path.read_bytes()).decode()  # in the command, as a hub's exec passes no stdin
            if run(["exec", "--on", floor["machine"], "sh", "-c", f"mkdir -p {shlex.quote(base + '/inbox/' + floor['id'])} && echo {body} | base64 -d > {shlex.quote(there)}"]) is None:
                return False
            message = message.replace(word, there)
    return run(["send", found["address"], message]) is not None


def tell(name, message):
    floor = remote_floor(name)
    if floor:
        via = floor.get("via") or []

        def run(argv):
            try:
                done = subprocess.run([*via, "hc" if via else HC, *argv], capture_output=True, text=True, timeout=30)
                return done.stdout if done.returncode == 0 else None
            except (OSError, subprocess.SubprocessError):
                return None
        return remote_tell(floor, name, message, run)
    got = subprocess.run([HC, "get", name, "--json"], capture_output=True, text=True, timeout=30)
    # a message ends with Enter, which would answer a prompt the agent is showing
    if got.returncode or (json.loads(got.stdout).get("status") or {}).get("state") == "blocked":
        return False
    fresh.clear(name, idle=3600)  # its cache has gone by now, and the file says what it needs
    return subprocess.run([HC, "send", name, message], capture_output=True, timeout=30).returncode == 0


RELEASE_SAYS = {
    "sent": "sent",
    "gone": "Already sent: the agent has it. The list was out of date.",
    "not running": "{who} is not running: start it, or leave the message queued; it goes out when the agent is up.",
    "prompt open": "{who} is showing a prompt: answer it first, then press Send now again.",
}


def plan_of(ticket, floors, factory=FACTORY):
    """FA-050: (floor id, plan file) of the first floor whose tickets folder holds <ticket>.plan.md, else (None, None)."""
    for f in floors:
        root = board.root_of(f) or (factory.parent if f["id"] == "building" else None)  # a node floor's copy, never its files
        file = root / f.get("tickets", "docs/tickets") / f"{ticket}.plan.md" if root else None
        if file and file.is_file():
            return f["id"], file
    return None, None


def tell_why(name):
    """Why `tell` could not deliver: a prompt is open, or the agent is not running."""
    try:
        got = subprocess.run([HC, "get", name, "--json"], capture_output=True, text=True, timeout=30)
        if not got.returncode and (json.loads(got.stdout).get("status") or {}).get("state") == "blocked":
            return "prompt open"
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return "not running"


def hc_for(target, floors=None):
    """The hc to run for a terminal: this machine's, or for `machine/tN` that floor's own (its `via`, a hub that reaches the node)."""
    if "/" not in target:
        return [HC]
    if floors is None:
        floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
    via = next((f.get("via") for f in floors if f.get("machine") and target.startswith(f["machine"] + "/")), None)
    return [*via, "hc"] if via else [HC]


def type_to(name, text):
    """Types text to one agent's terminal. Returns (sent, why not). Never at a prompt: the Enter would answer it."""
    hc = hc_for(name)
    text = " ".join(text.split())  # a line break would send early
    if not text:
        return False, "nothing to send"
    got = subprocess.run([*hc, "get", name, "--json"], capture_output=True, text=True, timeout=30)
    if got.returncode:
        return False, f"not sent: {name} is not running"
    if (json.loads(got.stdout).get("status") or {}).get("state") == "blocked":
        return False, f"not sent: {name} is showing a prompt, and Enter would answer it. Use its terminal"
    if "/" not in name:
        fresh.clear(name, idle=3600)
    if subprocess.run([*hc, "send", name, text], capture_output=True, timeout=30).returncode:
        return False, f"not sent: hc could not reach {name}"
    return True, "sent"


def running_floors():
    out = subprocess.run([HC, "ls", "--json"], capture_output=True, text=True, timeout=30)
    names = [t.get("name") or "" for t in json.loads(out.stdout).get("terminals", [])]
    found = [n.removesuffix("-manager") for n in names if n.endswith("-manager")]  # building-manager gives "building"
    try:  # a floor on a node is always counted: its manager is reached through that floor's hc
        found += [f["id"] for f in json.loads((FACTORY / "my" / "floors.json").read_text())["floors"] if f.get("machine") and f.get("node_agents")]
    except (OSError, ValueError):
        pass
    return found


def skipped(factory=FACTORY):
    path = factory / "state" / "desk.json"
    return set(json.loads(path.read_text())) if path.exists() else set()


def main(args):
    hold = "--hold" in args  # snailmail (UX-064): post and give keep the message in the mailbox
    args = [a for a in args if a != "--hold"]
    ids = [f["id"] for f in json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]] + ["building"]
    if args[:1] == ["order"]:  # every floor, running or not; the building's own staff are always on
        ranked, items = order(questions(FACTORY, ids), active_floors() | {"building"}), todos(FACTORY, ids)
        at = raised(FACTORY, [x["id"] for x in ranked + items], time.time())
        print(json.dumps({"questions": [{**q, "at": at[q["id"]]} for q in ranked],
                          "todos": [{**{k: t[k] for k in ("floor", "from", "text", "id")}, "at": at[t["id"]]} for t in items],
                          "sent": replies.listing(FACTORY, ids),
                          "escalated": escalated(FACTORY),
                          "drafts": drafts_waiting(FACTORY, ids), "labels": labels_today(FACTORY, ids),
                          "findings": findings_waiting(FACTORY, ids)}))
        return 0
    if args[:1] == ["type"]:
        ok, why = type_to((args[1:2] or [""])[0], " ".join(args[2:]))
        print(why)
        return 0 if ok else 1
    if args[:1] == ["release"]:  # Send now: a held message goes at once
        item = (args[1:2] or [""])[0]
        why = holding.release_why(FACTORY, item, tell, tell_why)
        print(RELEASE_SAYS.get(why, why).format(who=holding.who(FACTORY, item)))
        return 1 if why in ("not running", "prompt open") else 0
    if args[:1] in (["cancel"], ["uncancel"]):
        ok = (holding.cancel if args[0] == "cancel" else holding.restore)(FACTORY, (args[1:2] or [""])[0])
        print(args[0] + "led" if ok and args[0] == "cancel" else "held again" if ok else "nothing to do: not held under that id (already sent, or cancelled)")
        return 0 if ok else 1
    if args[:1] == ["seen"]:
        replies.seen(FACTORY, (args[1:2] or [""])[0])
        return 0
    if args[:1] == ["seen-all"]:
        replies.seen_all(FACTORY, ids)
        return 0
    if args[:1] == ["close"]:
        replies.close(FACTORY, (args[1:2] or [""])[0])
        return 0
    if args[:1] == ["escalate"]:
        if not permit.human_may(permit.terminal(), ids):
            print("only the human escalates")
            return 1
        ok, why = escalate(FACTORY, ids, (args[1:2] or [""])[0], tell, time.time(), again="--again" in args)
        print(why)
        return 0 if ok else 1
    if args[:1] == ["moot"]:  # the human, or the asker, closes a question nothing can act on any more
        item = next((x for x in questions(FACTORY, ids) if x["id"] == (args[1:2] or [""])[0]), None)
        if not item:
            print("no open question with that id")
            return 1
        by = "the human" if permit.human_may(permit.terminal(), ids) else permit.terminal()
        ok, why = moot(FACTORY, item, by, " ".join(args[2:]).strip() or "no longer applies", time.time())
        print(why)
        return 0 if ok else 1
    if args[:1] == ["stop"]:
        replies.stop(FACTORY, (args[1:2] or [""])[0])
        return 0
    if args[:1] == ["followup"]:  # floor, agent, earlier message, its reply, new text
        floor, to, earlier, said, text = (args[1:] + [""] * 5)[:5]
        if floor not in ids or not text.strip():
            print("needs a floor and a message")
            return 1
        ok = follow_up(FACTORY, floor, to or "manager", earlier, said, text, tell, time.time())
        print("sent" if ok else f"not sent: neither {to} nor {floor}-manager could be reached")
        return 0 if ok else 1
    if args[:1] == ["note"]:  # the UserPromptSubmit hook of a manager: prints what the agent needs to know
        floor, text = (args[1:2] or [""])[0], sys.stdin.read() if len(args) < 3 else " ".join(args[2:])
        file = note(FACTORY, floor, text, time.time()) if floor in ids else None
        if file:
            print(f"Tracked in the panel as {file}. When you have answered, finish with report.py done|needs-you ... --re {file}")
            open_items = [line[6:].strip()[:140] for name in ("questions.md", "todos.md")
                          for line in (FACTORY / "state" / floor / name).read_text().splitlines() if line.startswith("- [ ] ")
                          ] if (FACTORY / "state" / floor).is_dir() else []
            if open_items:
                print("Open on this floor. If the message answers or finishes any, close it in that report with --drop \"<words from it>\":")
                print("\n".join(f"- {item}" for item in open_items if item))
        return 0
    if args[:1] in (["plan-open"], ["plan"]):
        floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
        floor, file = plan_of((args[1:2] or [""])[0], floors)
        if not file:
            print("no plan file for that ticket")
            return 1
        if args[0] == "plan-open":
            print(json.dumps({"floor": floor, "file": str(file), "text": file.read_text()}))
            return 0
        ok, message = plan.review(file, (args[2:3] or [""])[0], " ".join(a for a in args[3:] if a != "--again"), "--again" in args)
        if not ok:
            print(message)
            return 1
        sent = post(FACTORY, floor, message, tell, time.time(), running_floors(), "manager", hold)
        print("sent" if sent else f"saved, but {floor}-manager was not told: it is not running or is showing a prompt")
        return 0 if sent else 1
    if args[:1] in (["post"], ["post-ba"]):
        role = "ba" if args[0] == "post-ba" else "manager"
        floor, text = (args[1:2] or [""])[0], " ".join(args[2:]).strip()
        if floor not in ids or not text:
            print("needs a floor and a message")
            return 1
        ok = post(FACTORY, floor, text, tell, time.time(), running_floors(), role, hold)
        print("sent" if ok else f"saved, but {floor}-{role} was not told: it is not running or is showing a prompt")
        return 0 if ok else 1
    if args[:1] in (["reply"], ["give"], ["dismiss"], ["outdated"], ["answer"]) and not permit.human_may(permit.terminal(), ids):
        print("only the human answers")
        return 1
    if args[:1] in (["park"], ["done"], ["reply"], ["give"], ["dismiss"], ["outdated"]):  # from the panel too, so any floor
        source = todos if args[0] in ("done", "reply") else questions
        item = next((x for x in source(FACTORY, ids) if x["id"] == (args[1:2] or [""])[0]), None)
        if not item:
            print("no open item with that id")
            return 1
        if args[0] == "park" and permit.key_of(item):  # a to-do could not allow anything
            print("a permission stays a question until you allow or refuse it")
            return 0
        if args[0] == "park":
            path = FACTORY / "state" / "asked.json"
            if path.exists():
                asked(FACTORY, [i for i in json.loads(path.read_text()) if i != item["id"]])
            park(FACTORY, item)
            print("parked on the human's to-do list")
            return 0
        if args[0] == "outdated":
            ok = out_of_date(FACTORY, item, tell, time.time())
            print("marked out of date" if ok else "not marked: the floor's manager could not be told, so the question stays open")
            return 0 if ok else 1
        if args[0] == "dismiss":
            heard = dismiss(FACTORY, item, tell, time.time())
            print("dismissed" if heard else "dismissed; whoever asked could not be told")
            return 0
        said = " ".join(args[2:]).strip()
        if args[0] == "give" and said:
            ok = answer(FACTORY, item, said, tell, time.time(), panel=True, running=set(running_floors()), hold=hold)
            print("sent" if ok else "not sent: nobody is running or free of a prompt, so the question stays open")
            return 0 if ok else 1
        if args[0] in ("reply", "give") and not said:
            print("nothing to send")
            return 1
        ok = (reply if args[0] == "reply" else finish)(FACTORY, item, said, tell, time.time())
        print("sent" if ok else "saved, but nobody could be told: it stays on the list")
        return 0 if ok else 1
    found = questions(FACTORY, running_floors())
    if args[:1] == ["next"]:
        box = pick(found, skipped(), active_floors())
        asked(FACTORY, [q["id"] for q in box])
        print(json.dumps([named(q) for q in box], indent=1))
        return 0
    q = next((q for q in found if q["id"] == (args[1:2] or [""])[0]), None)
    if not q:
        print("no open question with that id")
        return 1
    path = FACTORY / "state" / "asked.json"
    if args[0] in ("skip", "answer") and path.exists():
        asked(FACTORY, [i for i in json.loads(path.read_text()) if i != q["id"]])
    if args[0] == "skip":
        (FACTORY / "state" / "desk.json").write_text(json.dumps(sorted(skipped() | {q["id"]})))
        print("skipped")
        return 0
    if args[0] == "answer" and len(args) == 3 and (chosen := from_box(FACTORY, ids, q, args[2], tell, time.time())):
        print(chosen[1])
        return 0 if chosen[0] else 1
    if args[0] == "answer" and len(args) == 3:
        ok = answer(FACTORY, q, args[2], tell, time.time(), panel=False)
        print("sent" if ok else "not sent: the question stays open, on the panel")
        return 0 if ok else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
