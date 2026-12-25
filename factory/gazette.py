#!/usr/bin/env python3
"""The Factory Gazette: each digest kept as an edition the panel shows like a newspaper until it is marked read.

  gazette.py json            the editions, newest first, for the panel
  gazette.py read <id|all>   mark one edition (or all) as read

The timer writes an edition each time it sends the phone digest (timer.send_digest). Kept in state/gazette.json, 20 at most.
"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # run with -I, which leaves it out
import history  # noqa: E402

STATE = Path(__file__).resolve().parent / "state"
FILE = STATE / "gazette.json"
KEEP = 20
PER_FLOOR = 4
WAITING = ("needs-you",)


def cut(text, n):
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def plain(text, n):
    """One line of prose: list markers and heading marks stripped, runs of space folded, cut to `n` characters."""
    lines = [re.sub(r"^\s*(?:[-*+]|\d+[.)]|#+)\s+", "", ln) for ln in text.splitlines()]
    return cut(" ".join(" ".join(lines).split()).lstrip("-*+ ").strip(), n)


LINES = 3  # lines a floor gets on the page for each of shipped / doing
BUILDING = 5


def _load(state, name):
    try:
        return json.loads((Path(state) / name).read_text())
    except (OSError, ValueError):
        return {}


def _window(folder, since, now):
    found = []
    for day in sorted({since.date(), now.date()}):
        if (folder / f"{day}.md").exists():
            found += [e for e in history.entries(folder / f"{day}.md")
                      if since < datetime.datetime.fromisoformat(f"{day}T{e['time']}") <= now]
    return [e for e in found if e["text"]]


DONE = ("done", "merged", "closed")


def _floors(state, floors=None):
    if floors is None:
        try:
            floors = json.loads((Path(state).parent / "my" / "floors.json").read_text())["floors"]
        except (OSError, ValueError, KeyError):
            floors = []
    return floors


COMING = 3  # ready tickets a floor adds to Coming Up


def _coming(state, floors=None):
    """{floor: ["ID title", ...]}: each floor's `ready` tickets by `order` (then `priority`), at most COMING."""
    found = {}
    for f in _floors(state, floors):
        root = f.get("path")
        if not root:
            continue
        rows = []
        for path in sorted((Path(root) / f.get("tickets", "docs/tickets")).glob("*.md")):
            try:
                text = path.read_text()
            except OSError:
                continue
            head = text.split("\n---", 1)[0]
            field = lambda k: (re.search(rf"^{k}:\s*(.+)$", head, re.M) or [None, ""])[1].strip()
            if field("status").split(" ")[0].strip(":,;").lower() != "ready":
                continue
            num = lambda k: float(field(k)) if re.fullmatch(r"-?\d+(\.\d+)?", field(k)) else 1e9
            ident = field("id") or path.stem
            rows.append((num("order"), num("priority"), ident, plain(f"{ident} {field('title')}".strip(), 100)))
        if rows:
            found[f["id"]] = [r[3] for r in sorted(rows)[:COMING]]
    return found


def _shipped(state, since, now, floors=None):
    """{floor: ["ID title", ...]}: tickets whose status line became done in a commit between `since` and `now`."""
    floors = _floors(state, floors)
    found = {}
    for f in floors:
        root = f.get("path")
        if not root:
            continue
        folder = f.get("tickets", "docs/tickets")
        try:
            out = subprocess.run(["git", "-C", root, "log", f"--since={since:%Y-%m-%dT%H:%M:%S}", f"--until={now:%Y-%m-%dT%H:%M:%S}",
                                  "-p", "-U0", "--format=", "-G^status:", "--", f"{folder}/*.md"],
                                 capture_output=True, text=True, timeout=30).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        name, was = None, False
        for line in out.splitlines():
            if line.startswith("+++ "):
                name, was = line[6:], False
            elif line.startswith("-status:"):
                was = line[8:].strip().lower().split(" ")[0] in DONE
            elif line.startswith("+status:") and name:
                word = line[8:].strip().lower().split(" ")[0].strip(":,;")
                if word in DONE and not was:
                    path = Path(root) / name
                    text = path.read_text() if path.exists() else ""
                    ident = re.search(r"^id:\s*(.+)$", text, re.M)
                    title = re.search(r"^title:\s*(.+)$", text, re.M)
                    ident = ident.group(1).strip() if ident else Path(name).stem
                    entry = plain(f"{ident} {title.group(1).strip()}" if title else ident, 100)
                    if entry not in found.setdefault(f["id"], []):
                        found[f["id"]].append(entry)
    return found


def _needs(state):
    found = []
    for path in sorted(Path(state).glob("*/questions.md")):
        for line in path.read_text().splitlines():
            m = re.match(r"- \[ \] [\w-]+: (.+)$", line)
            if m:
                found.append({"floor": path.parent.name, "text": plain(m.group(1).split(" | ")[0], 100)})
    return found


def _spend(state):
    limits = _load(state, "limits.json")
    five, week = limits.get("five_hour", {}), limits.get("seven_day", {})
    if not five and not week:
        return ""
    parts = []
    if five:
        parts.append(f"5-hour {round(five.get('used_percentage', 0))}%")
    if week:
        parts.append(f"week {round(week.get('used_percentage', 0))}%")
    samples = limits.get("samples") or []
    if len(samples) >= 2 and samples[-1][0] > samples[0][0]:
        rate = (samples[-1][1] - samples[0][1]) * 3600 / (samples[-1][0] - samples[0][0])
        parts.append(f"{round(max(rate, 0))}% an hour")
    return " · ".join(parts)


def _lines(items):
    return items[:LINES], max(0, len(items) - LINES)


def page(now, since, state=STATE, nxt="", repos=None):
    """The fixed one-page edition: what needs the human, then a few lines per floor, then what changed in the factory."""
    state = Path(state)
    ci = _load(state, "ci.json")
    board = _load(state, "board.json")
    names, shipped, blocked, fixes = set(), _shipped(state, since, now, repos), {}, []
    for folder in sorted(state.glob("*/history")):
        floor, found = folder.parent.name, _window(folder, since, now)
        if found and floor != "building":
            names.add(floor)
        for e in found:
            head = plain(e["text"].partition("\n")[0], 100)
            if e["kind"] == "fix":
                fixes.append(head)
            elif e["kind"] == "blocked" and floor != "building":
                blocked[floor] = head
    names |= set(shipped)
    names |= {f for f, b in board.items() if f != "building" and b.get("doing", {}).get("count")}
    names |= {f for f, got in ci.items() if got.get("red")}
    rows = []
    for floor in sorted(names):
        done, more_done = _lines(shipped.get(floor, []))
        doing, more_doing = _lines(board.get(floor, {}).get("doing", {}).get("top", []))
        problems = ci.get(floor, {}).get("problems") or []
        why = f"CI red: {plain(problems[0], 80)}" if ci.get(floor, {}).get("red") and problems else \
            "CI red" if ci.get(floor, {}).get("red") else blocked.get(floor, "")
        row = {"floor": floor, "shipped": done, "doing": doing, "blocked": why}
        if more_done + more_doing:
            row["more"] = more_done + more_doing
        rows.append(row)
    building = list(dict.fromkeys(fixes + [plain(str(x), 100) for x in _load(state, "health.json").get("found", [])]))
    red = sum(1 for got in ci.values() if got.get("red"))
    return {"finished": sum(len(v) for v in shipped.values()), "day": f"{now:%Y-%m-%d}", "at": f"{now:%H:%M}", "since": f"{since:%Y-%m-%d %H:%M}",
            "spend": _spend(state), "needs": _needs(state), "floors": rows, "coming": _coming(state, repos), "building": building[:BUILDING],
            "footer": (f"Next edition {nxt} · " if nxt else "") + ("timer: nothing stalled" if not red else f"timer: {red} red build{'s' * (red != 1)} first")}


def digest_text(p):
    """The phone digest from the page: NEEDS YOU, then each floor's shipped line."""
    needs = "; ".join(f"{n['floor']}: {n['text']}" for n in p["needs"])
    out = [f"NEEDS YOU: {needs}" if needs else "NOTHING NEEDS YOU"]
    out += [f"{f['floor']}: shipped {s}" for f in p["floors"] for s in f["shipped"]]
    out += [f"{f['floor']}: blocked {f['blocked']}" for f in p["floors"] if f["blocked"]]
    return "; ".join(out)


ITEM = 600  # characters of a floor's own item


def _items(state):
    """The floors' own items: `state/<floor>/gazette/*.md`, `# Title` then body. Moved to `used/` so each shows once;
    a file with no title or no body is skipped (and left where it is)."""
    found = []
    for path in sorted(Path(state).glob("*/gazette/*.md")):
        try:
            head, _, body = path.read_text().strip().partition("\n")
        except (OSError, ValueError):
            continue
        title = plain(head, 100) if head.startswith("#") else ""
        text = plain(body, ITEM)
        if not title or not text:
            continue
        found.append({"floor": path.parent.parent.name, "headline": title, "text": text})
        try:
            (path.parent / "used").mkdir(exist_ok=True)
            path.replace(path.parent / "used" / path.name)
        except OSError:
            pass
    return found


def build(now, since, state=STATE, nxt="", repos=None):
    """The edition for what the managers reported after `since` up to `now`, or None when nothing was."""
    stories, asks, floors, finished = [], [], 0, 0
    for folder in sorted(state.glob("*/history")):
        found = []
        for day in sorted({since.date(), now.date()}):
            if (folder / f"{day}.md").exists():
                found += [e for e in history.entries(folder / f"{day}.md")
                          if since < datetime.datetime.fromisoformat(f"{day}T{e['time']}") <= now]
        found = [e for e in found if e["text"]]
        if not found:
            continue
        floors += 1
        finished += sum(e["kind"] == "done" for e in found)
        mine = []
        for e in reversed(found):
            head, _, body = e["text"].partition("\n")
            story = {"floor": folder.parent.name, "headline": plain(head, 100), "text": plain(body, 160 if e["kind"] in WAITING else 240)}
            (asks if e["kind"] in WAITING else mine).append(story)
        stories += mine[:PER_FLOOR]
    stories += _items(state)
    if not stories and not asks:
        return None
    pg = page(now, since, state, nxt, repos)
    finished = pg.pop("finished")  # tickets shipped, not manager reports
    return {"id": f"{now:%Y-%m-%dT%H:%M}", "day": f"{now:%Y-%m-%d}", "at": f"{now:%H:%M}", "since": f"{since:%Y-%m-%d %H:%M}",
            "floors": floors, "finished": finished, "waiting": len(asks), "stories": stories, "asks": asks, "read": False, "page": pg}


def editions(file=FILE):
    """Newest first."""
    try:
        found = json.loads(Path(file).read_text())
        return list(reversed(found)) if isinstance(found, list) else []
    except (OSError, ValueError):
        return []


def _save(found, file):
    Path(file).parent.mkdir(parents=True, exist_ok=True)
    Path(file).write_text(json.dumps(found[-KEEP:], indent=1) + "\n")


def publish(edition, file=FILE):
    """Adds the edition (once per slot), numbered within its day. Returns it as kept."""
    found = list(reversed(editions(file)))
    kept = next((e for e in found if e["id"] == edition["id"]), None)
    if kept:
        return kept
    edition = {**edition, "number": 1 + sum(e["day"] == edition["day"] for e in found), "read": False}
    _save(found + [edition], file)
    return edition


def mark_read(which, file=FILE):
    found = list(reversed(editions(file)))
    for e in found:
        if which in ("all", e["id"]):
            e["read"] = True
    _save(found, file)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["json"]:
        print(json.dumps(editions()))
    elif len(args) == 2 and args[0] == "read":
        mark_read(args[1])
    else:
        sys.exit(__doc__)
