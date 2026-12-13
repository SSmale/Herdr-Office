"""Messages held back: to a floor that is off, or sent while usage is over the limit setting. No agent is woken.

A held message is the inbox file itself with `status: held`, `to:` (who it is for) and `send:` (the text to tell them), so a
panel restart loses nothing. The timer releases it once the floor is running and usage is under the setting (default 75%);
`desk.py release <floor>/<name>` (Send now on the panel) delivers it at once.
"""
import json
import re
import time
from pathlib import Path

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


def must_hold(factory, floor, running, now=None):
    return floor not in running or used(factory, now) >= limit(factory)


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


def release(factory, item, tell):
    """Delivers one held message (id `floor/name`). True when it arrived; it stays held when it did not."""
    floor, _, stem = item.partition("/")
    file = factory / "inbox" / floor / f"{Path(stem).stem}.md"
    if not file.is_file() or not is_held(file):
        return False
    meta = head(file)
    if not tell(meta["to"], json.loads(meta["send"])):
        return False
    file.write_text(file.read_text().replace("\nstatus: held\n", "\nstatus: new\n", 1))
    return True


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


def sweep(factory, running, tell, now=None):
    """The timer's turn: release what may go. Returns the ids sent."""
    sent = []
    for held in listing(factory, sorted(running)):
        if not must_hold(factory, held["floor"], running, now) and release(factory, held["id"], tell):
            sent.append(held["id"])
    return sent
