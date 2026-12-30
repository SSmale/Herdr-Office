#!/usr/bin/env python3
"""Keeps floors busy: every so often, tells the manager of an idle floor to carry on. Uses no tokens itself.
Also runs ci.py every two minutes and health.py every half hour, whatever the pace,
and sends any message say.py kept back.
triage.py looks for new GitHub issues and pull requests once a day.

Only floors whose pace has nudge_minutes (budget.json), and only when budget.py says go. A nudge that starts no work is not
repeated as often: the wait doubles each time, up to 16 times. A floor with failing builds is told "CI ..." instead of
"NEXT" and goes first, heaviest weight first; a reset of the 5-hour limit drops the waits. Stop it with `hc kill factory-timer`.

A floor is stalled when two nudges start no work. Once per stall: its manager sends one phone notification of the open
questions, its analyst prepares questions for the next epic, and if no other floor can work, the first floor in
budget.json "backups" that is off is turned on at the same pace.
"""
import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves it out
import community
import desk
import flags
import gazette
import history
from history import add as history_add
import holding
import budget
import hourly
import notify_human
import parking
import replies  # noqa: E402
import say

FACTORY = Path(__file__).resolve().parent
HC = os.path.expanduser("~/.local/bin/hc")


# an agent cut off by the usage limit or its connection stays on "error" until someone writes to it
QUIET = ("idle", "done", "error")


def remote_every(path=None):
    """Minutes between copies from the floors on other machines (my/timer.json: {"remote_every": 1}); 5 when not set."""
    try:
        n = int(json.loads((path or FACTORY / "my" / "timer.json").read_text())["remote_every"])
    except (OSError, ValueError, KeyError, TypeError):
        return 5
    return n if n >= 1 else 5


def due(states, go, history, now, minutes, lead="idle", gap=False):
    """Whether to nudge a floor now. states: one per running team member; lead: the manager's. history is updated.

    gap: minutes is the least time between nudges, even after one that started work (the slow pace)."""
    if "working" in states:
        history["misses"] = 0
        history.pop("handled", None)
        return False
    states = [*states, lead] if states else []
    if not states or not go or any(s not in QUIET for s in states):
        return False
    wait = minutes * 60 * 2 ** min(history.get("misses", 0), 4)
    if "at" in history and (gap or history.get("misses")) and now - history["at"] < wait:
        return False
    history.update(at=now, misses=history.get("misses", 0) + 1)
    return True


RETRIES = 3
RETRY_AFTER = 60  # seconds


def retry(state, history, now):
    """Whether to tell one agent to carry on after its connection dropped (state "error"): at most RETRIES times in a row,
    RETRY_AFTER seconds apart, so a flaky connection costs a minute, not the next pace nudge. A good state resets it."""
    if state != "error":
        history.pop("retries", None)
        return False
    got = history.get("retries", {"n": 0, "at": 0})
    if got["n"] >= RETRIES or now - got["at"] < RETRY_AFTER:
        return False
    history["retries"] = {"n": got["n"] + 1, "at": now}
    return True


def stalled(states, history, now):
    quiet = bool(states) and all(s in QUIET for s in states)
    return quiet and history.get("misses", 0) >= 2 and now - history["at"] >= 300


def backup(config, stuck):
    """The floor to turn on, if every floor that is kept busy is in stuck."""
    busy = [name for name, s in config["floors"].items() if (config["paces"].get(s["pace"]) or {}).get("nudge_minutes")]
    if not busy or any(name not in stuck for name in busy):
        return None
    return next((name for name in config.get("backups", []) if config["floors"].get(name, {}).get("pace") == "off"), None)


def order(floors, red):
    """The floors with failing builds first, then the rest; the heaviest weight first within each."""
    return sorted(floors, key=lambda name: (name not in red, -floors[name].get("weight", 0)))


REFRESH = 86400  # FA-027: "near the weekly refresh" is the last 24 hours of the week window


def near_refresh(config, limits, now):
    """The week resets within 24 hours and its use is under the ceiling: budget is left that would otherwise lapse."""
    week, reset = budget.used(limits.get("seven_day"), now)
    return (week is not None and bool(reset) and 0 < reset - now <= REFRESH
            and week < (config or {}).get("week", {}).get("max", 99))


def nudge(problems, startable=(), refresh=False):
    if problems:
        return "CI " + "; ".join(problems) + ". Fix this before any new work."
    more = " The weekly refresh is near and budget is left: take more work, and a second ticket if the floor can." if refresh else ""
    if not startable:
        return "NEXT" + more
    first, rest = startable[0], ", ".join(i["id"] for i in startable[1:])
    return f"NEXT: start {first['id']} {first['title']}" + (f"; then {rest}" if rest else "") + more


def has_work(entry):
    """Whether NEXT is worth sending. A floor whose tickets the board cannot read is nudged as before."""
    if not entry or not entry.get("known"):
        return True
    return bool(entry["startable"]) if "startable" in entry else entry.get("ready", 1) > 0


def idle_note(history, working, sent, sig, now, minutes, held, startable, add):
    """One panel note per idle spell: a floor nudged (or its BA asked), then quiet a full interval with the board unchanged.
    add(text) writes the note. Working again clears the mark."""
    if working:
        history.pop("mark", None)
        history.pop("noted", None)
        return
    mark = history.get("mark")
    if sent and not mark:
        history["mark"] = {"at": now, "sig": sig}
    elif mark and not history.get("noted"):
        if mark["sig"] != sig:
            history["mark"] = {"at": now, "sig": sig}
        elif now - mark["at"] >= minutes * 60:
            history["noted"] = True
            why = ("held by the budget or a limit" if held else
                   "it has startable tickets but the manager did not start" if startable else "no startable ticket")
            add(f"Idle for a full interval after a nudge: {why}.")


def ba_message():
    return ("IDLE: no ticket can be started. First refine any tickets in refine or idea status so they are ready. Otherwise propose "
            "the next work (a ticket or an increment on the roadmap). If nothing is left, say so plainly: report idle with that result.")


def refreshed(histories, end, now):
    """Whether the 5-hour limit has just reset; if so every floor's back-off is dropped, so it is nudged at once."""
    last = histories.get("_window")
    over = bool(last) and now >= last
    if over:
        del histories["_window"]
        for name, history in histories.items():
            history.pop("misses", None)
            history.pop("at", None)
    if end and end > now:
        histories["_window"] = end
    return over


BLOCKED_CHASES = 2


def read(name):
    try:
        return json.loads((FACTORY / "state" / name).read_text())
    except (OSError, ValueError):
        return {}


def hc(*args):
    out = subprocess.run([HC, *args, "--json"], capture_output=True, text=True, timeout=30)
    return json.loads(out.stdout) if out.returncode == 0 else {}


def team(found, lead):
    """A manager running alone is the whole team, so its floor is nudged too."""
    return found or ([lead] if lead else [])


def states(floor, by_name=None):
    """(the team's states, the manager's state or "idle"); by_name, if given, is filled with {terminal: state}"""
    found, lead = [], None
    for terminal in hc("ls").get("terminals", []):
        if (terminal.get("name") or "").startswith(f"{floor}-"):
            got = hc("get", terminal["name"])
            if time.time() - got.get("created_ms", 0) / 1000 < 60:
                state = "starting"  # a message sent this early is lost
            else:
                state = (got.get("status") or {}).get("state") or got.get("labels", {}).get("status") or "idle"
            if by_name is not None:
                by_name[terminal["name"]] = state
            if terminal["name"] == f"{floor}-manager":
                lead = state
            else:
                found.append(state)
    return team(found, lead), lead or "idle"


def revive(floor, history, now):
    """Tells each agent of the floor whose connection dropped to carry on."""
    for terminal in hc("ls").get("terminals", []):
        name = terminal.get("name") or ""
        if not name.startswith(f"{floor}-"):
            continue
        got = hc("get", name)
        state = (got.get("status") or {}).get("state") or got.get("labels", {}).get("status") or "idle"
        if retry(state, history.setdefault("_agents", {}).setdefault(name, {}), now):
            send(name, "Your connection dropped. Carry on from where you stopped; do not start over.")
            print(time.strftime("%H:%M"), name, "told to carry on", flush=True)


def send(name, message):
    subprocess.run([sys.executable, "-I", str(FACTORY / "fresh.py"), name], timeout=90)  # leaves a prompt alone
    say.send(name, message)


def open_questions(floor):
    path = FACTORY / "state" / floor / "questions.md"
    return sum(line.startswith("- [ ]") for line in path.read_text().splitlines()) if path.exists() else 0


def chase_blocked(floor, agents, opens, history, now, send, held):
    """FA-055: an agent `blocked` with no open ask or to-do gets its manager one message per WAIT, at most BLOCKED_CHASES per
    spell; leaving `blocked` clears the count. agents: {name: state}; opens: names with an open item. Only names are sent."""
    spells = history.setdefault("_blocked", {})
    for name, state in agents.items():
        if state != "blocked":
            spells.pop(name, None)
            continue
        spell = spells.setdefault(name, {"n": 0, "at": 0})
        if held or name in opens or spell["n"] >= BLOCKED_CHASES or (spell["n"] and now - spell["at"] < replies.WAIT):
            continue
        if send(f"{floor}-manager", f"TRIAGE {name} reports blocked with nothing open for the human; find why and get it asked."):
            spell["n"] += 1
            spell["at"] = now
            spell["to"] = f"{floor}-manager"


def park(floor, team, lead, now=None):
    """FA-175: whether the floor is parked now (the mark is updated; nothing is sent, so no token is spent)."""
    state = FACTORY / "state"
    sig = json.dumps(read("board.json").get(floor) or {}, sort_keys=True)
    working = any(s not in QUIET for s in [*team, lead])
    return parking.update(state, FACTORY / "inbox", floor, sig, open_questions(floor), working, now or time.time())


def open_names(floor):
    """Agents with an open ask or to-do on this floor."""
    names = set()
    for kind in ("questions", "todos"):
        file = FACTORY / "state" / floor / f"{kind}.md"
        if file.is_file():
            names |= {f"{floor}-{line[6:].partition(':')[0]}" for line in file.read_text().splitlines() if line.startswith("- [ ] ")}
    return names


def on_stall(floor):
    count = open_questions(floor)
    if count:
        send(f"{floor}-manager", f"STALLED: nothing can start. First run: python3 -c 'import time; time.sleep(100)' (a push is dropped "
             f"while the terminal looks in use). Then send ONE push notification (PushNotification tool), under 200 characters: {floor} is waiting on {count} questions, and the most blocking one. Then report idle and stop.")
    if hc("get", f"{floor}-ba"):
        send(f"{floor}-ba", ba_message())


def turn_on(name, pace):
    config = json.loads((FACTORY / "my" / "budget.json").read_text())
    config["floors"][name]["pace"] = pace
    (FACTORY / "my" / "budget.json").write_text(json.dumps(config, indent=2) + "\n")
    subprocess.run([str(FACTORY / "start-floor.sh"), name], capture_output=True, timeout=600, check=True)


def resume(floors, now):
    """Applies any pace set to change at a later time ("then": {"pace", "at"}). Says whether anything changed."""
    changed = False
    for settings in floors.values():
        if "then" in settings and now >= settings["then"]["at"]:
            settings["pace"] = settings.pop("then")["pace"]
            changed = True
    return changed


def scheduled(entries, now, send):
    """Sends each message in my/schedule.json whose time ("at", local) has come; returns what is still to go."""
    return [e for e in entries if datetime.datetime.fromisoformat(e["at"]).timestamp() > now or not send(e["to"], e["message"])]


def send_scheduled():
    for path in (FACTORY / "my" / "schedule.json", FACTORY / "state" / "parked.json"):
        if not path.exists():
            continue
        entries = json.loads(path.read_text())
        left = scheduled(entries, time.time(), say.send)
        if left != entries:
            path.write_text(json.dumps(left, indent=2) + "\n")


DIGEST_DEFAULT = ["09:00", "17:30"]  # start and end of the work day; my/digest.json overrides


def send_digest(now=None, send=say.send, mark=None):
    """Asks the building manager to push the news to the phone at each time in my/digest.json: {"at": ["06:00", "16:00"]}
    (default 09:00 and 17:30, the start and end of the work day; "off" stops). Covers what was reported since the previous time."""
    now = now or datetime.datetime.now()
    mark = mark or FACTORY / "state" / "digest.json"
    file = FACTORY / "my" / "digest.json"
    mine = json.loads(file.read_text()) if file.exists() else {}
    setting = mine.get("at", DIGEST_DEFAULT)
    if setting == "off":
        return False
    times = sorted([setting] if isinstance(setting, str) else setting)
    due = [t for t in times if f"{now:%H:%M}" >= t]
    if not due:
        return False
    slot = f"{now:%Y-%m-%d} {due[-1]}"
    if mark.exists() and mark.read_text() == slot:
        return False
    if len(due) > 1:
        before = datetime.datetime.fromisoformat(f"{now:%Y-%m-%d}T{due[-2]}")
    else:
        before = datetime.datetime.fromisoformat(f"{now - datetime.timedelta(days=1):%Y-%m-%d}T{times[-1]}")
    nxt = next((t for t in times if t > f"{now:%H:%M}"), times[0])
    edition = gazette.build(now, before, FACTORY / "state", nxt)
    text = gazette.digest_text(edition["page"]) if edition else history.digest(now, since=before)  # the same NEEDS YOU and floor lines
    waiting = history.drafts_line(community.waiting(FACTORY / "state"))
    text = f"{text}; {waiting}" if text and waiting else text or waiting  # drafts are counted from the files, not reported
    if text and mine.get("push", True) and not send("building-manager", f"DIGEST: send this as ONE push notification (PushNotification tool), then nothing else: {text}"):
        return False
    if edition:
        gazette.publish(edition, FACTORY / "state" / "gazette.json")  # the panel shows it as a newspaper until marked read
    mark.write_text(slot)
    return True


def week_full(now=None):
    """BL-166: at the weekly ceiling nothing wakes or starts an agent."""
    return holding.week_full(FACTORY, now)


def tick(histories):
    try:
        notify_human.check()
    except OSError:
        pass  # a notification is a convenience
    if week_full():
        return
    config = json.loads((FACTORY / "my" / "budget.json").read_text())
    if resume(config["floors"], time.time()):
        (FACTORY / "my" / "budget.json").write_text(json.dumps(config, indent=2) + "\n")
    stuck, new, fixing = set(), [], False
    refreshed(histories, read("limits.json").get("five_hour", {}).get("resets_at"), time.time())
    red = {floor: got["problems"] for floor, got in read("ci.json").items() if got.get("red")}
    for floor in order(config["floors"], red):
        sent = False
        settings = config["floors"][floor]
        pace = config["paces"].get(settings["pace"])
        if not pace or not pace["nudge_minutes"]:
            continue
        budget = subprocess.run([sys.executable, "-I", str(FACTORY / "budget.py"), floor], capture_output=True, text=True)
        agents = {}
        team, lead = states(floor, agents)
        history = histories.setdefault(floor, {})
        chase_blocked(floor, agents, open_names(floor), history, time.time(), send, budget.returncode != 0)
        flags.write(FACTORY / "state", floor, {n: st for n, st in agents.items() if n not in open_names(floor)}, history.get("_blocked", {}))
        if budget.returncode == 0:
            revive(floor, history, time.time())
        if floor not in red and budget.returncode == 0 and team and park(floor, team, lead):
            continue  # FA-175: parked, so no nudge, wake or BA grill until something changes
        if fixing and floor not in red:
            continue  # failing builds are started first; the others follow on the next tick
        if floor not in red and not has_work(read("board.json").get(floor)):
            # nothing to hand out: ask for what is missing, once, without waking the manager to find that out
            if "working" in [*team, lead]:
                history.pop("handled", None)
            elif team and budget.returncode == 0 and all(s in QUIET for s in [*team, lead]) and not history.get("handled"):
                history["handled"] = True
                new.append((floor, settings["pace"]))
        elif (sent := due(team, budget.returncode == 0, history, time.time(), pace["nudge_minutes"], lead, pace.get("gap", False))):
            message = nudge(red.get(floor, []), (read("board.json").get(floor) or {}).get("startable", []),
                            near_refresh(config, read("limits.json"), time.time()))
            send(f"{floor}-manager", message)
            fixing = fixing or floor in red
            print(time.strftime("%H:%M"), floor, "nudged", message, flush=True)
            hourly.log(floor, "nudged the manager" + (" (red build)" if floor in red else ""))
        elif budget.returncode == 0 and stalled([*team, lead], history, time.time()):
            if not history.get("handled"):
                history["handled"] = True
                new.append((floor, settings["pace"]))
        entry = read("board.json").get(floor) or {}
        idle_note(history, "working" in [*team, lead], sent or (floor, settings["pace"]) in new, json.dumps(entry, sort_keys=True),
                  time.time(), pace["nudge_minutes"], budget.returncode != 0, bool(entry.get("startable")),
                  lambda text: history_add(floor, "timer", "idle", text))
        if history.get("handled") or not team:
            stuck.add(floor)
    for floor, pace in new:
        print(time.strftime("%H:%M"), floor, "stalled", flush=True)
        hourly.log(floor, "stalled: two nudges started no work; the manager was asked what is missing")
        on_stall(floor)
    # not on a machine that is already struggling
    name = backup(config, stuck) if new and os.getloadavg()[0] < os.cpu_count() else None
    if name:
        print(time.strftime("%H:%M"), name, "turned on", flush=True)
        hourly.log(name.split("-")[0], f"turned on {name} as a backup")
        turn_on(name, new[0][1])


def ask_at_the_desk():
    """Opens the next box at the front desk, if it is running and not already showing one."""
    got = hc("get", "front-desk")
    status = (got.get("status") or {}) if got else {}
    # a question in the box was closed elsewhere: close the box, so the next one can be asked
    if status.get("kind") == "question" and desk.stale(FACTORY, desk.questions(FACTORY, desk.running_floors())):
        subprocess.run([HC, "keys", "front-desk", "esc"], capture_output=True, timeout=30)
        desk.asked(FACTORY, [])
        return
    if not got or status.get("state") not in (None, *QUIET):
        return
    if time.time() - got.get("created_ms", 0) / 1000 >= 60 and desk.pick(desk.questions(FACTORY, desk.running_floors()), desk.skipped()):
        send("front-desk", "ASK")


def main():
    saved = FACTORY / "state" / "timer.json"  # so a restart does not handle a stall twice
    minute = 0
    try:
        histories = json.loads(saved.read_text())
    except (OSError, ValueError):  # none yet, or cut off while being written
        histories = {}
    while True:
        if week_full():  # only this check runs: it notices the reset in limits.json and carries on
            minute += 1
            time.sleep(60)
            continue
        for due_now, script, args, timeout in (
                (minute % 2 == 0, "ci.py", (), 600),  # build status, for the panel and support
                (minute % 5 == 2, "board.py", (), 300),  # todo, doing and done for the panel
                (minute % remote_every() == 0, "remote.py", ("state",), 120),  # floors on another machine: terminals, git, questions, history
                (minute % 10 == 8, "sync-nodes.py", ("--all",), 600),  # FA-184: node containers kept in step with the guard, hooks and budget
                (minute % 3 == 1, "gitea_review.py", ("poll-all",), 120),  # a human's comment on a Gitea pull request, to the dev who answers it
                (minute % 10 == 6, "update.py", (), 1500),  # an update from `upstream`: checked and told, applied only as the mode in my/auto-update says
                (minute % 10 == 0, "machine.py", (), 300),  # disk and load, for the panel and the caretaker
                (minute % 5 == 4, "gateway_usage.py", (), 60),  # a model gateway's budget, as usage numbers (no gateway.env: nothing)
                (minute % 5 == 0, "treasurer.py", (), 120),  # share the budget out to whoever is working
                (minute % 10 == 4, "triage.py", (), 600),  # new GitHub issues and pull requests, once a day
                (minute % 60 == 45, "ageoff.py", ("run",), 300),  # old state files move to the archive, never deleted
                (minute % 15 == 3, "checkouts.py", (), 600),  # your own checkouts: on main and up to date
                (minute % 30 == 7, "doccheck.py", (), 600),  # a roadmap that has drifted from its tickets
                (minute % 30 == 15, "health.py", (), 600),  # trouble the human should not be first to see
                (minute % 60 == 0, "hourly.py", (), 120),  # the hourly log item: what the building did, and why it is idle
                (minute % 60 == 30, "audit.py", ("--if-older", "7"), 600)):  # a weekly report of where the tokens went
            try:
                if due_now:
                    subprocess.run([sys.executable, "-I", str(FACTORY / script), *args], capture_output=True, timeout=timeout)
            except (OSError, subprocess.SubprocessError) as error:  # one slow script must not end the timer
                print(time.strftime("%H:%M"), script, error, flush=True)
        minute += 1
        try:
            say.flush()
            holding.sweep(FACTORY, set(desk.running_floors()), desk.tell)
            send_scheduled()
            send_digest()
            replies.chase(FACTORY, desk.running_floors(), desk.tell)
            tick(histories)
            if minute % 5 == 1:
                ask_at_the_desk()
            saved.write_text(json.dumps(histories))
        except Exception as error:  # a bad read must not end the timer
            print(time.strftime("%H:%M"), error, flush=True)
        time.sleep(60)


if __name__ == "__main__":
    main()
