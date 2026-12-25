"""What the human sent (answers and inbox notes) and the reports that name it, for the panel's badges.

One file each, state/<floor>/sent/<name of the inbox file>.json, so a report and the panel never overwrite each
other's items. It goes when the human marks its reply as read.
"""
import json
import re
import time
from pathlib import Path

import history
import holding

WAIT = 15 * 60  # seconds without a reply before an item shows as waiting
CHASES = 2  # FA-055: the most times one unanswered message is chased


BARE = {"", "done", "ok", "okay", "noted", "thanks", "thank you", "got it", "understood", "acknowledged", "ack", "yes", "no"}


def says_nothing_new(reply):
    """`agent: said` where `said` is only an acknowledgement or a few words: no news beyond the report naming the message (UX-051)."""
    said = re.sub(r"[^a-z0-9 ]", "", reply.partition(":")[2].lower()).strip()
    return said in BARE or len(said.split()) <= 3


def is_listed(item):
    """Whether the Messages list shows it: your own answer (`question → answer`) leaves once its reply says nothing new."""
    return not item.get("closed") and not (" → " in item["text"] and item["reply"] and says_nothing_new(item["reply"]))


def path(factory, floor, name):
    return factory / "state" / floor / "sent" / f"{Path(name).stem}.json"


def save(file, item):
    file.parent.mkdir(parents=True, exist_ok=True)
    new = file.with_suffix(".new")
    new.write_text(json.dumps(item))
    new.replace(file)  # the panel never reads half of one


def sent(factory, floor, name, to, text, now):
    """The human sent the inbox file `name` to this agent."""
    save(path(factory, floor, name), {"to": to, "text": text, "reply": "", "at": now})


def in_inbox(factory, floor, name):
    """Whether `name` (a bare file name or a path) is a file of this floor's own inbox."""
    inbox = factory / "inbox" / floor
    file = Path(name) if Path(name).is_absolute() or Path(name).parent != Path(".") else inbox / name
    try:
        return file.resolve().parent == inbox.resolve() and file.is_file()
    except OSError:
        return False


def inbox_text(factory, floor, name):
    """The words of an inbox file below its header."""
    text = (factory / "inbox" / floor / Path(name).name).read_text()
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S).strip()[:300]


def unanswered(factory, floor, agent, now=None):
    """Lines for this agent's own open items: messages with no reply, asks and to-dos."""
    now = time.time() if now is None else now
    lines = []
    for item in reversed(listing(factory, [floor], now)):
        if item["to"] == agent and not item["reply"] and not item["cancelled"]:
            age = f"{int((now - item['at']) // 60)} min" if "at" in item else "age unknown"
            lines.append(f"unanswered {item['id'].partition('/')[2]}.md ({age}): {' '.join(item['text'].split())[:80]}")
    for kind in ("questions", "todos"):
        file = factory / "state" / floor / f"{kind}.md"
        if file.is_file():
            lines += [f"open {kind[:-1] if kind == 'todos' else 'ask'}: {line[6 + len(agent) + 2:][:80]}"
                      for line in file.read_text().splitlines() if line.startswith(f"- [ ] {agent}: ")]
    return lines


def reply(factory, floor, names, agent, said):
    """A report that names these inbox files, by path or file name. Returns the names nothing is listed under."""
    unknown = []
    for name in names:
        file = path(factory, floor, name) if Path(name).stem not in ("", "..") else None
        if file and not file.is_file() and in_inbox(factory, floor, name):  # a DONE-type file the panel never listed
            sent(factory, floor, Path(name).name, agent, inbox_text(factory, floor, name), time.time())
        if file and file.is_file():
            item = {**json.loads(file.read_text()), "reply": f"{agent}: {said}"}
            save(file, item)
            if not is_listed(item):  # it leaves the list, so History keeps it
                history.add(floor, agent, "answer", f"{item['text']}\n{said}", state=factory / "state")
            note = factory / "inbox" / floor / f"{Path(name).stem}.md"
            if note.is_file():  # so the board stops counting it as something to do
                # a held copy was delivered by another way: it leaves held, so Send now and the timer skip it (UX-067)
                note.write_text(re.sub(r"\nstatus: (new|held)\n", "\nstatus: replied\n", note.read_text(), count=1))
        else:
            unknown.append(name)
    return unknown


def remind(factory, floor, agent, names):
    """This agent's messages with no reply that a report does not name, as (file name, text), each only once."""
    named = {Path(name).stem for name in names}
    found = []
    for item in reversed(listing(factory, [floor])):  # oldest first
        stem = item["id"].partition("/")[2]
        if item["to"] != agent or item["reply"] or item.get("reminded") or stem in named:
            continue
        file = path(factory, floor, stem)
        save(file, {**json.loads(file.read_text()), "reminded": True})
        found.append((f"{stem}.md", item["text"]))
    return found


def listing(factory, floors, now=None):
    """Everything sent and not yet read back, newest first. `waiting`: no reply after WAIT, and not told to stop."""
    now = time.time() if now is None else now
    found = [(file.stem, floor, file) for floor in floors for file in (factory / "state" / floor / "sent").glob("*.json")]
    items = [{"id": f"{floor}/{stem}", "floor": floor, **json.loads(file.read_text())} for stem, floor, file in sorted(found, reverse=True)]
    for item in items:
        # one stored before send times were kept has no `at`, and never waits
        item["listed"] = is_listed(item)
        item["held"] = holding.is_held(factory / "inbox" / item["floor"] / f"{item['id'].rpartition('/')[2]}.md")
        item["cancelled"] = holding.is_cancelled(factory / "inbox" / item["floor"] / f"{item['id'].rpartition('/')[2]}.md")
        item["waiting"] = not item["cancelled"] and not item["reply"] and not item["held"] and not item.get("quiet") and "at" in item and now - item["at"] >= WAIT
    return items


def chase(factory, floors, send, now=None):
    """Asks the floor manager to review each message that has had no reply for WAIT, again after another WAIT, at most CHASES
    times in all (an old `chased: true` counts as 1). send(name, message) says if it arrived."""
    for item in listing(factory, floors, now):
        floor, _, stem = item["id"].partition("/")
        count = item.get("chases", 1 if item.get("chased") else 0)
        if not item["waiting"] or count >= CHASES:
            continue
        now_ = time.time() if now is None else now
        if count and now_ - item.get("chased_at", item.get("at", 0)) < WAIT:
            continue
        report = f"python3 -I {factory}/report.py done \"<your answer>\" --re {stem}.md"
        who = f" to {item['to']}" if item["to"] != "manager" else ""
        if send(f"{floor}-manager", f"REVIEW {factory}/inbox/{floor}/{stem}.md: the human's message{who} has had no reply for "
                f"{WAIT // 60} minutes. Read it and what has happened since. If it still needs an answer, get it: "
                f"answer it yourself, or tell the agent it was sent to. If nothing more is needed, close it: {report} "
                "(say 'no answer needed' and why)."):
            file = path(factory, floor, stem)
            save(file, {**json.loads(file.read_text()), "chases": count + 1, "chased_at": now_})


def stop(factory, item):
    """Stop waiting: this item never shows as waiting again. It stays listed."""
    floor, _, stem = item.partition("/")
    if any(x["id"] == item for x in listing(factory, [floor])):
        file = path(factory, floor, stem)
        save(file, {**json.loads(file.read_text()), "quiet": True})


def close(factory, item):
    """Close (UX-095): stop waiting and leave the list. History keeps the message; the inbox file stays."""
    floor, _, stem = item.partition("/")
    if any(x["id"] == item for x in listing(factory, [floor])):
        file = path(factory, floor, stem)
        saved = json.loads(file.read_text())
        save(file, {**saved, "quiet": True, "closed": True})
        history.add(floor, "human", "closed", saved["text"], state=factory / "state")


def seen(factory, item):
    """The human marked this item as read. It goes once it has a reply; says whether it went."""
    floor, _, stem = item.partition("/")
    found = next((x for x in listing(factory, [floor]) if x["id"] == item), None)
    if not found or not found["reply"]:
        return False
    path(factory, floor, stem).unlink()
    return True


def seen_all(factory, floors):
    """Marks every replied item as read; those still waiting for a reply stay."""
    for item in listing(factory, floors):
        seen(factory, item["id"])
