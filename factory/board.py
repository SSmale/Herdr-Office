#!/usr/bin/env python3
"""Todo, doing and done for every floor, into state/board.json (the panel) and state/board.md (any markdown reader).

A floor's tickets are the markdown files with front matter in its "tickets" folder (default docs/tickets), read from
its main branch as last fetched. A message of yours that nobody has replied to counts as todo. The factory's own
backlog is the private tickets in factory/tickets/, shown on the Building floor and on a floor with "backlog": true,
in `priority` order. Costs no tokens.
"""
import json
import re
import subprocess
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
COLUMNS = ("doing", "todo", "done")


def column(status):
    word = re.split(r"[\s:,;]", status.strip().lower())[0]
    if word in ("done", "closed", "merged"):
        return "done"
    if word in ("cancelled", "dropped", "superseded", "wontfix"):
        return None
    if word in ("todo", "idea", "new", "refine", "ready", "blocked", "proposed", "queued", "later", "backlog", "human", "check", ""):
        return "todo"
    return "doing"


def ticket(text):
    """The front matter's id, title and status, or None for a file that is not a ticket."""
    head = re.match(r"---\n(.*?)\n---", text, re.S)
    if not head:
        return None
    fields = dict(re.findall(r"^(\w+):[ \t]*(.*)$", head.group(1), re.M))
    if "status" not in fields or "id" not in fields:
        return None
    got = {key: fields.get(key, "").strip().strip("\"'") for key in ("id", "title", "status")}
    for key in ("priority", "order"):
        if fields.get(key, "").strip().isdigit():
            got[key] = fields[key].strip()
    group = (fields.get("epic") or fields.get("group") or "").strip().strip("\"'")
    return {**got, "group": group} if group else got


def own_tickets(root=FACTORY):
    """The factory's backlog: private tickets, read as they are on disk."""
    found = ((ticket(p.read_text()), p) for p in sorted((root / "tickets").glob("*.md")))
    return [{**got, "file": str(p)} for got, p in found if got]


def root_of(floor):
    """Where a floor's files are: its checkout, or for a floor on another machine the copy remote.py keeps of them."""
    if floor.get("path"):
        return Path(floor["path"])
    mirror = FACTORY / "state" / floor.get("id", "-") / "mirror"
    return mirror if floor.get("machine") and mirror.is_dir() else None


def git(folder, *args):
    out = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, timeout=60)
    return out.stdout if out.returncode == 0 else ""


def committed(folder):
    """(name, text) of each markdown file in the folder on the main branch, whatever is checked out."""
    if not folder.is_dir():
        return []
    if FACTORY / "state" in folder.parents:  # a node floor's copy: plain files, not a repository
        return [(p.name, p.read_text()) for p in sorted(folder.glob("*.md"))]
    refs = [r for r in ("origin/HEAD", "origin/main", "main", "master") if git(folder, "rev-parse", "-q", "--verify", r)]
    ref = refs[0] if refs else None
    for other in refs[1:]:  # a main that is further on wins: commits not pushed yet, or not pulled yet
        if subprocess.run(["git", "-C", str(folder), "merge-base", "--is-ancestor", ref, other], timeout=60).returncode == 0:
            ref = other
    names = git(folder, "ls-tree", "-z", "--name-only", ref, "./").split("\0") if ref else []
    return [(n, git(folder, "show", f"{ref}:./{n}")) for n in names if n.endswith(".md")]


def sent(floor, root=None):
    """What the human sent this floor that nobody has replied to."""
    root = root or FACTORY
    found = []
    for path in sorted((root / "inbox" / floor).glob("[0-9]*T*.md")):
        if path.stem.endswith(("-answer", "-done", "-message", "-dismissed")):  # replies to questions and to-dos
            continue
        head = re.match(r"---\n(.*?)\n---\s*(.*)", path.read_text(), re.S)
        if head and re.search(r"^status: new$", head.group(1), re.M) and head.group(2).strip():
            found.append({"id": "sent", "title": head.group(2).strip().splitlines()[0][:100], "status": "idea", "file": str(path)})
    return found


def floor_items(floor):
    items = []
    if root_of(floor):
        folder = root_of(floor) / floor.get("tickets", "docs/tickets")
        for name, text in committed(folder):
            got = ticket(text)
            if got:
                items.append({**got, "file": str(folder / name)})
    return items + sent(floor["id"])


def backlog_of(floor):
    return own_tickets() if floor.get("backlog") else []


def ready(items):
    """How many tickets someone could work on now."""
    waiting = ("idea", "refine", "blocked", "proposed", "later", "human")
    return sum(column(i["status"]) in ("todo", "doing") and re.split(r"[\s:,;]", i["status"].strip().lower())[0] not in waiting for i in items)


def increment(roadmap, items):
    """What the roadmap says is being built now, and how many of its tickets are done."""
    now = re.search(r"^## Now:[ \t]*(.+)$((?:\n(?!## ).*)*)", roadmap, re.M)
    if not now:
        return None
    listed = " ".join(re.findall(r"^[ \t]*[-*] .*$", now.group(2), re.M))
    found = [column(i["status"]) for i in items if re.search(rf"(?<![\w-]){re.escape(i['id'])}(?![\w-])", listed)]
    found = [c for c in found if c]
    return {"goal": now.group(1).strip(), "done": found.count("done"), "total": len(found)}


def floor_increment(floor, items):
    if not (floor.get("increments") and root_of(floor)):
        return None
    folder = (root_of(floor) / floor.get("tickets", "docs/tickets")).parent  # roadmap.md sits beside the tickets
    return increment(dict(committed(folder)).get("roadmap.md", ""), items)


TABS = (("Roadmap", "roadmap.md"), ("Options", "options.md"), ("Product", "product.md"), ("Operations", "operations.md"))
OWN = (("Ideas", "ideas.md"), ("Documents", "my/documents-proposal.md"), ("Planning", "my/planning-proposal.md"))


def readable(text):
    """A ticket's front matter as a list: a markdown view draws the --- lines as rules and runs the fields together."""
    return re.sub(r"\A---\n(.*?)\n---\n", lambda m: "".join(f"- {line}\n" for line in m.group(1).splitlines()) + "\n", text, flags=re.S)


def documents(floor, tickets_page):
    """What the panel shows behind a floor's Board button: {tabs: [{name, path}], files: {path: markdown}}."""
    tabs, files = [], {}
    if root_of(floor):
        tickets = root_of(floor) / floor.get("tickets", "docs/tickets")
        base = tickets.parent
        for folder in (base, base / "adr"):  # the tickets folder is read when a link to a ticket is followed
            files.update({str(folder / name): readable(text) for name, text in committed(folder)})
        tabs = [{"name": tab, "path": str(base / name)} for tab, name in TABS if str(base / name) in files]
        page = str(tickets / "_board")
    else:
        for tab, name in OWN:
            if (FACTORY / name).exists():
                tabs.append({"name": tab, "path": str(FACTORY / name)})
                files[str(FACTORY / name)] = (FACTORY / name).read_text()
        page = str(FACTORY / "_board")
    files[page] = tickets_page  # its links are full paths, so they open in the panel too
    board = {"name": "Backlog" if not root_of(floor) or floor.get("backlog") else "Tickets", "path": page}
    return {"tabs": [*tabs, board] if root_of(floor) else [board, *tabs], "files": files}


LANES = ("idea", "refine", "ready", "doing", "review", "check", "human", "done", "later")  # the workflow, in order
LANE_OF = {"blocked": "human", "closed": "done", "merged": "done", "new": "idea", "proposed": "idea", "todo": "idea",
           "queued": "idea", "backlog": "idea", "": "idea"}


def lane(status):
    """The workflow lane a status belongs to: its first word when that is a lane, else the nearest."""
    word = re.split(r"[\s:,;]", status.strip().lower())[0]
    return word if word in LANES else LANE_OF.get(word, "doing")


SECTIONS = ("Doing", "Now", "Next", "Backlog", "Review", "Done")


def summary(text):
    """The first line of a ticket's Why, or of its first section."""
    body = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    why = re.search(r"^## Why[ \t]*\n+(.*?)(?=^## |\Z)", body, re.S | re.M)
    for line in (why.group(1) if why else body).splitlines():
        if line.strip() and not line.startswith("#"):
            return line.strip()[:160]
    return ""


def roadmap_ids(roadmap):
    """The ticket ids listed under Now and under Next in a roadmap."""
    found = {}
    for name in ("Now", "Next"):
        part = re.search(rf"^## {name}:.*$((?:\n(?!## ).*)*)", roadmap, re.M)
        for i in re.findall(r"[A-Z][A-Z0-9]*-\d+", part.group(1) if part else ""):
            found.setdefault(i, name)
    return found


def section(item, listed):
    word = re.split(r"[\s:,;]", item["status"].strip().lower())[0]
    where = column(item["status"])
    if where is None:
        return None
    if where == "done":
        return "Done"
    if item["id"] in listed:
        return listed[item["id"]]
    return word.title() if word in ("doing", "review") else "Backlog" if where == "todo" or word == "ready" else "Doing"


def on_disk(item, key):
    """The ticket's `order` or `priority`, from the file in the floor's working checkout when it is there (the panel
    writes it there), else from the committed copy; 999 when it has none."""
    try:
        got = ticket(Path(item["file"]).read_text()) or {}
    except OSError:
        got = {}
    return int(got.get(key, item.get(key, 999)))


def on_disk_order(item):
    return on_disk(item, "order")


PANEL_FILE_LIMIT = 500_000  # the panel reads a state file whole and the host refuses one near 1 MB: stay well under


def split_by_floor(sections, floor_ids=()):
    """The ticket list as one list of sections per floor id, so no file grows with every floor added."""
    ids = [*floor_ids, *(t["floor"] for s in sections for t in s["tickets"])]
    return {i: [{"name": s["name"], "tickets": [t for t in s["tickets"] if t["floor"] == i]} for s in sections] for i in dict.fromkeys(ids)}


def read_ticket_list(state=None):
    """What write_ticket_list wrote, all floors together again: the sections, each with every floor's tickets."""
    merged = {s: [] for s in SECTIONS}
    for path in sorted((state or FACTORY / "state").glob("tickets-*.json")):
        for s in json.loads(path.read_text()):
            merged.setdefault(s["name"], []).extend(s["tickets"])
    return [{"name": s, "tickets": merged[s]} for s in merged]


def write_ticket_list(floors=None):
    """state/tickets-<floor>.json for each floor (one small file each; the panel loads one floor, or all of them)."""
    floors = floors if floors is not None else json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
    state = FACTORY / "state"
    state.mkdir(exist_ok=True)
    (state / "tickets.json").unlink(missing_ok=True)  # the one big file this replaced
    per = split_by_floor(ticket_list(floors), [f["id"] for f in floors] + ["building"])
    for old in state.glob("tickets-*.json"):
        if old.name[len("tickets-"):-len(".json")] not in per:
            old.unlink()
    for floor, sections in per.items():
        (state / f"tickets-{floor}.json").write_text(json.dumps(sections))


def ticket_list(floors):
    """Every floor's tickets in sections, each {id, title, summary, status, file}, by priority then number. A ticket's
    text is not in the list (it is large): the panel reads the file when the ticket is opened."""
    found = {s: [] for s in SECTIONS}
    sources = [(f, floor_tickets(f)) for f in floors]
    sources.append(({}, [(i, Path(i["file"]).read_text()) for i in own_tickets()]))
    for floor, pairs in sources:
        folder = root_of(floor) / floor.get("tickets", "docs/tickets") if root_of(floor) else None
        listed = roadmap_ids(dict(committed(folder.parent)).get("roadmap.md", "")) if folder else {}
        for item, text in pairs:
            where = section(item, listed)
            if where:
                found[where].append({"id": item["id"], "title": item["title"], "summary": summary(text), "status": item["status"],
                                     "floor": floor.get("id", "building"), "lane": lane(item["status"]),
                                     "mark": where if where in ("Now", "Next") else "",
                                     "file": item["file"], "priority": on_disk(item, "priority"),
                                     "group": item.get("group", ""), "order": on_disk_order(item)})
    for name, items in found.items():
        items.sort(key=(lambda i: (not i["group"], i["group"], i["order"], i["priority"], i["id"])) if name == "Backlog"
                   else (lambda i: (i["priority"], i["id"])))
    return [{"name": s, "tickets": found[s]} for s in SECTIONS]


def startable(items, count=3):
    """The top tickets the dev can start now: status ready or doing, by priority then order (id and title only)."""
    word = lambda i: re.split(r"[\s:,;]", i["status"].strip().lower())[0]
    found = sorted((i for i in items if word(i) in ("ready", "doing")),
                   key=lambda i: (int(i.get("priority", 0)), int(i.get("order", 9999)), i["id"]))
    return [{"id": i["id"], "title": i["title"]} for i in found[:count]]


def floor_tickets(floor):
    if not root_of(floor):
        return []
    folder = root_of(floor) / floor.get("tickets", "docs/tickets")
    return [({**got, "file": str(folder / name)}, text) for name, text in committed(folder) if (got := ticket(text))]


def columns(items):
    found = {c: [] for c in COLUMNS}
    for item in items:
        where = column(item["status"])
        if where:
            found[where].append(item)
    for c in ("doing", "todo"):  # no priority (your messages, the floor's own tickets) comes first
        found[c].sort(key=lambda i: int(i.get("priority", 0)))
    found["done"].reverse()  # newest first
    return found


def markdown(boards):
    lines = ["# Board", ""]
    for board in boards:
        lines += [f"## {board['name']}", ""]
        now = board.get("now")
        if now:
            lines += [f"**Now:** {now['goal']} ({now['done']} of {now['total']})", ""]
        lines += [" · ".join(f"{c.title()} {len(board[c])}" for c in COLUMNS), ""]
        for c in COLUMNS:
            shown = board[c][:10] if c == "done" else board[c]
            if shown:
                lines += [f"### {c.title()}"]
                lines += [f"- {'[' + i['id'] + '](<' + i['file'] + '>)' if i.get('file') else i['id']} {i['title']} _({i['status'][:40]})_" for i in shown]
                lines += [""]
    return "\n".join(lines)


def write_markdown(boards, state):
    """board.md holds every floor; board-<floor>.md holds just that one, for the panel's "Open board" on a floor."""
    state.mkdir(exist_ok=True)
    (state / "board.md").write_text(markdown(boards))
    for b in boards:
        (state / f"board-{b['id']}.md").write_text(markdown([b]))


def main():
    floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
    boards = []
    for f in floors:
        items = floor_items(f)
        everything = items + backlog_of(f)
        # what a floor can start on is its own tickets; the backlog is the building manager's to hand out
        boards.append({"id": f["id"], "name": f["name"], "now": floor_increment(f, items), "ready": ready(items),
                       "startable": startable(items), **columns(everything)})
    own = own_tickets() + sent("building")
    boards.append({"id": "building", "name": "Building", "ready": ready(own), "startable": startable(own), **columns(own)})
    write_markdown(boards, FACTORY / "state")
    write_ticket_list(floors)
    for floor, found in zip([*floors, {"id": "building"}], boards):
        (FACTORY / "state" / f"docs-{floor['id']}.json").write_text(json.dumps(documents(floor, markdown([found]))))
    (FACTORY / "state" / "board.json").write_text(json.dumps({
        b["id"]: {**{c: {"count": len(b[c]), "top": [f"{i['id']} {i['title']}" for i in b[c][:4]]} for c in COLUMNS},
                  "known": sum(len(b[c]) for c in COLUMNS), "now": b.get("now"), "ready": b.get("ready", 0), "startable": b.get("startable", [])} for b in boards}))


if __name__ == "__main__":
    main()
