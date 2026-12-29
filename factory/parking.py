"""FA-175: a floor that reports `idle` twice on an unchanged board is parked: the timer sends it nothing until something changes.

The mark is state/<floor>/parked.json (never in the repository); the panel reads it. No token is spent to park or wake.
Wakes: the floor's board changed, a question of the floor's was answered or dismissed (fewer open), the human wrote to the
floor (a newer file in inbox/<floor>), or an agent of the floor is running again."""
import datetime
import json
from pathlib import Path

import history

PARK_AFTER = 2  # idle reports, on a board that did not change between them
WAKES = "a ticket changes, a question is answered, you write to it, or someone starts it"


def idle_run(entries):
    """The trailing run of `idle` among the manager's reports (oldest first): done, blocked or needs-you end it."""
    run = 0
    for kind in reversed([e["kind"] for e in entries if e["who"] == "manager"]):
        if kind != "idle":
            break
        run += 1
    return run


def reports(state, floor, now):
    """The manager's reports of yesterday and today, oldest first."""
    found = []
    for day in (now - datetime.timedelta(days=1), now):
        file = state / floor / "history" / f"{day:%Y-%m-%d}.md"
        if file.is_file():
            found += history.entries(file)
    return found


def advance(rec, run, sig, opens, human, working, now):
    """The new mark ({base, sig, parked, at, opens}) or None. run: trailing idle reports; sig: the board's change mark;
    opens: open questions; human: when the human last wrote to the floor (seconds, 0 if never); working: anyone running."""
    if not run:
        return None
    rec = dict(rec or {"base": 0, "sig": sig})
    if rec.get("parked"):
        if sig == rec["sig"] and opens >= rec["opens"] and human <= rec["at"] and not working:
            return rec
        return {"base": run, "sig": sig}  # woken: the count starts again from the next idle report
    if run < rec["base"]:
        rec["base"] = 0
    if working:
        return {"base": run, "sig": sig}
    if sig != rec["sig"]:
        rec.update(base=max(rec["base"], run - 1), sig=sig)  # the board moved: only the latest idle report counts
    if run - rec["base"] >= PARK_AFTER:
        rec.update(parked=True, at=now, opens=opens)
    return rec


def human_at(inbox):
    try:
        return max((f.stat().st_mtime for f in Path(inbox).iterdir() if f.is_file()), default=0)
    except OSError:
        return 0


def read(state, floor):
    try:
        return json.loads((state / floor / "parked.json").read_text())
    except (OSError, ValueError):
        return None


def write(state, floor, rec):
    file = state / floor / "parked.json"
    if rec is None:
        file.unlink(missing_ok=True)
    elif rec != read(state, floor):
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps({**rec, "why": "reported idle twice with nothing changed", "wakes": WAKES} if rec.get("parked") else rec))


def update(state, inbox, floor, sig, opens, working, now_ts):
    """Reads the floor's reports, advances its mark, saves it; True when the floor is parked."""
    rec = advance(read(state, floor), idle_run(reports(state, floor, datetime.datetime.fromtimestamp(now_ts))), sig, opens,
                  human_at(inbox / floor), working, now_ts)
    write(state, floor, rec)
    return bool(rec and rec.get("parked"))
