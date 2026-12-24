"""Messages held back: to a floor that is off, or sent while usage is over the limit setting. No agent is woken.

A held message is the inbox file itself with `status: held`, `to:` (who it is for) and `send:` (the text to tell them), so a
panel restart loses nothing. The timer releases it once the floor is running and usage is under the setting (default 75%);
`desk.py release <floor>/<name>` (Send now on the panel) delivers it at once; `desk.py cancel <floor>/<name>` keeps it as `status: cancelled`
(never delivered) and `desk.py uncancel` puts it back (Undo).
"""
import json
import re
import time
from pathlib import Path

import budget

OVER = 75  # percent of the 5-hour limit


def limit(factory):
    """The usage setting: `hold_over` in my/budget.json, else OVER."""
    try:
        return json.loads((factory / "my" / "budget.json").read_text()).get("hold_over", OVER)
    except (OSError, ValueError):
        return OVER


def used(factory, now=None):
    """Percent of the 5-hour limit used, 0 when not seen or already reset."""
    try:
        five = json.loads((factory / "state" / "limits.json").read_text()).get("five_hour") or {}
    except (OSError, ValueError):
        return 0
    reset = five.get("resets_at")
    if reset and (time.time() if now is None else now) >= reset:
        return 0
    return five.get("used_percentage", 0)


def week_full(factory, now=None):
    """BL-166: the week is at its ceiling: every message is held, whoever it is for or from."""
    return budget.week_full(budget.read(factory / "my" / "budget.json"), budget.read(factory / "state" / "limits.json"),
                            time.time() if now is None else now)


def must_hold(factory, floor, running, now=None):
    return floor not in running or used(factory, now) >= limit(factory) or week_full(factory, now)


def queue_panel(factory):
    """The `queue_panel` setting in my/budget.json (default true): what the human sends from the panel is queued for the timer."""
    try:
        return bool(json.loads((factory / "my" / "budget.json").read_text()).get("queue_panel", True))
    except (OSError, ValueError, AttributeError):
        return True


def must_queue(factory, floor, running, now=None):
    """A message from the human in the panel: queued by default (UX-076), else held only as `must_hold` says."""
    return queue_panel(factory) or week_full(factory, now) or must_hold(factory, floor, running, now)


def hold(file, to, message):
    """Marks a freshly written inbox file as held."""
    text = file.read_text().replace("\nstatus: new\n", f"\nstatus: held\nto: {to}\nsend: {json.dumps(message)}\n", 1)
    file.write_text(text)


def head(file):
    found = re.match(r"---\n(.*?)\n---", file.read_text(), re.S)
    return dict(line.split(": ", 1) for line in found.group(1).splitlines() if ": " in line) if found else {}


def is_held(file):
    try:
        return head(file).get("status") == "held"
    except OSError:
        return False


def delivered(factory, floor, text):
    """The manager received this text another way: a held copy of it is done, so it is marked replied (UX-067)."""
    for file in sorted((factory / "inbox" / floor).glob("*.md")):
        if is_held(file) and file.read_text().partition("\n---\n")[2].strip() == text.strip():
            file.write_text(file.read_text().replace("\nstatus: held\n", "\nstatus: replied\n", 1))


def listing(factory, floors):
    return [{"id": f"{floor}/{file.stem}", "floor": floor, "age": file.stat().st_mtime}
            for floor in floors for file in sorted((factory / "inbox" / floor).glob("*.md")) if is_held(file)]


def _flip(factory, item, was, now):
    floor, _, stem = item.partition("/")
    file = factory / "inbox" / floor / f"{Path(stem).stem}.md"
    try:
        if not file.is_file() or head(file).get("status") != was:
            return False
        file.write_text(file.read_text().replace(f"\nstatus: {was}\n", f"\nstatus: {now}\n", 1))
    except OSError:
        return False
    return True


def cancel(factory, item):
    """Cancels a held message (UX-068): the file stays as a record with `status: cancelled`, so neither the timer nor Send now delivers it."""
    return _flip(factory, item, "held", "cancelled")


def restore(factory, item):
    """Undo of a cancel: back to held."""
    return _flip(factory, item, "cancelled", "held")


def is_cancelled(file):
    try:
        return head(file).get("status") == "cancelled"
    except OSError:
        return False


def who(factory, item):
    """The role a held message is for (`dev`), or `the agent` when the file is gone."""
    floor, _, stem = item.partition("/")
    try:
        return head(factory / "inbox" / floor / f"{Path(stem).stem}.md").get("to", "").rpartition("-")[2] or "the agent"
    except OSError:
        return "the agent"


def release_why(factory, item, tell, why=None):
    """Delivers one held message (id `floor/name`) and says what happened (UX-141): `sent`, `gone` (not held any more:
    the sweep or an agent already sent it), `not running` or `prompt open`. `why(to)` tells the last two apart when
    `tell` could not deliver. The message stays held unless it is `sent`."""
    floor, _, stem = item.partition("/")
    file = factory / "inbox" / floor / f"{Path(stem).stem}.md"
    if not file.is_file() or not is_held(file):
        return "gone"
    meta = head(file)
    if not tell(meta["to"], json.loads(meta["send"])):
        return (why(meta["to"]) if why else None) or "not running"
    file.write_text(file.read_text().replace("\nstatus: held\n", "\nstatus: new\n", 1))
    return "sent"


def release(factory, item, tell):
    """True when a held message arrived; it stays held when it did not."""
    return release_why(factory, item, tell) == "sent"


def hold_agent(factory, sender, to, text, now):
    """An agent's `hc send` kept for later (FA-021): one held inbox file on the target's floor, named so that the
    sweep releases them in send order. The panel lists it with the human's held messages."""
    floor = to.rpartition("-")[0]
    inbox = factory / "inbox" / floor
    inbox.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y-%m-%dT%H-%M-%S", time.gmtime(now))
    count = len(list(inbox.glob(f"{stamp}-agent-*.md")))
    file = inbox / f"{stamp}-agent-{count:03d}.md"
    file.write_text(f"---\nfloor: {floor}\nstatus: new\n---\n\n{sender} to {to}: {text}\n")
    hold(file, to, text)
    sent = factory / "state" / floor / "sent"
    sent.mkdir(parents=True, exist_ok=True)
    item = {"to": to.rpartition("-")[2], "text": f"{sender}: {text}", "reply": "", "at": now, "quiet": True}
    (sent / f"{file.stem}.json").write_text(json.dumps(item))


def batch(factory, items, tell, now=None):
    """Delivers several held messages for one agent as one message, in order, each with its age. All are marked
    sent only when it arrives; otherwise all stay held. True when it arrived."""
    now = time.time() if now is None else now
    files = [factory / "inbox" / i.partition("/")[0] / f"{Path(i.partition('/')[2]).stem}.md" for i in items]
    metas = [head(f) for f in files]
    if len(files) == 1:
        text = json.loads(metas[0]["send"])
    else:
        parts = [f"[{n}/{len(files)}, queued {max(0, int(now - f.stat().st_mtime) // 60)} min ago]\n{json.loads(m['send'])}"
                 for n, (f, m) in enumerate(zip(files, metas), 1)]
        text = f"{len(files)} queued messages, in the order sent. Answer them together.\n\n" + "\n\n---\n\n".join(parts)
    if not tell(metas[0]["to"], text):
        return False
    for f in files:
        f.write_text(f.read_text().replace("\nstatus: held\n", "\nstatus: new\n", 1))
    return True


def sweep(factory, running, tell, now=None):
    """The timer's turn: release what may go, one message per agent. Returns the ids sent."""
    groups = {}
    running = set(running) | {"building"}  # the building's own agents (manager, caretaker) are held and released like any
    for held in listing(factory, sorted(running)):
        if not must_hold(factory, held["floor"], running, now):
            groups.setdefault(head(factory / "inbox" / held["id"].partition("/")[0] / f"{held['id'].partition('/')[2]}.md")["to"], []).append(held["id"])
    sent = []
    for ids in groups.values():
        if batch(factory, ids, tell, now):
            sent += ids
    return sent
