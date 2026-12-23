"""Move a backlog ticket up or down inside its group: python3 -I factory/reorder.py up|down <ticket id>
Park a ticket as later (writes only its `status:` line): python3 -I factory/reorder.py park <ticket id>

`--demo` tries it on scratch tickets in a temporary folder. Reads state/tickets-<floor>.json (what the panel shows) and swaps the ticket with its neighbour: in the Backlog, within its group
(the `order:` number); in Now, Next, Doing and Review the `priority:` numbers. Exit 1 and a reason when it cannot move.
Writes the new number into the files that changed. Only that one front matter line is touched; the
floor commits the change. No agent, no tokens."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the panel runs this with -I, which leaves it out

import board  # noqa: E402

FACTORY = board.FACTORY


def set_order(path, number, field="order"):
    """Put `<field>: <number>` (`order`, or `priority` outside the Backlog) in the file's front matter, replacing the
    line or adding it before the closing ---."""
    text = Path(path).read_text()
    head = re.match(r"---\n(.*?)\n---", text, re.S)
    if not head:
        raise ValueError(f"{path} has no front matter")
    block = head.group(1)
    if re.search(rf"^{field}:.*$", block, re.M):
        block = re.sub(rf"^{field}:.*$", f"{field}: {number}", block, flags=re.M)
    else:
        block += f"\n{field}: {number}"
    Path(path).write_text(f"---\n{block}\n---" + text[head.end():])


NODE_SET = """import re, sys
p, field, number = sys.argv[1:4]
t = open(p).read()
m = re.match(r"---\\n(.*?)\\n---", t, re.S)
if not m: sys.exit(1)
b = m.group(1)
b = re.sub(rf"^{field}:.*$", f"{field}: {number}", b, flags=re.M) if re.search(rf"^{field}:.*$", b, re.M) else b + f"\\n{field}: {number}"
open(p, "w").write("---\\n" + b + "\\n---" + t[m.end():])
"""  # the same edit as set_order, run on a node by `hc exec --on` (its python3 only)


def write_line(path, number, field, floors=None, run=None):
    """Write the front matter line. A node floor's ticket (a copy under state/<floor>/mirror) is written on the node first,
    then in the copy, so the next copy keeps it. None when written, else why not (the copy is then left as it was)."""
    try:
        parts = Path(path).relative_to(FACTORY / "state").parts
    except ValueError:
        parts = ()
    mirrored = len(parts) > 2 and parts[1] == "mirror"
    if mirrored:
        floor, rel = parts[0], "/".join(parts[2:])
        if floors is None:
            floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
        node = next((f for f in floors if f.get("id") == floor and f.get("machine")), None)
        if not node:
            return f"{floor} is not a node floor in the floor list"
        if run is None:
            import remote
            run = remote.hc_runner()
        if run(["exec", "--on", node["machine"], "python3", "-c", NODE_SET, f"{(node.get('checkout') or '').rstrip('/')}/{rel}", field, str(number)]) is None:
            return f"the node {node['machine']} could not be written: nothing changed"
    set_order(path, number, field)
    return None


def find(sections, which):
    """(section name, its tickets in list order, the ticket) for an id, or None."""
    for s in sections:
        for t in s["tickets"]:
            if t["id"] == which:
                return s["name"], s["tickets"], t
    return None


def field_of(name):
    return "order" if name == "Backlog" else "priority"


def neighbours(sections, which, direction):
    """(group in list order, index of the ticket, index to swap with), or a reason it cannot move (a string)."""
    found = find(sections, which)
    if not found:
        return f"{which} is not in the ticket list"
    name, tickets, mine = found
    if name == "Done":
        return f"{which} is Done: finished tickets are not reordered"
    group = [t for t in tickets if t["group"] == mine["group"]] if name == "Backlog" else tickets
    i = group.index(mine)
    j = i + (1 if direction == "down" else -1)
    if not 0 <= j < len(group):
        return f"{which} is already {'last' if direction == 'down' else 'first'} in {name}" + (" in its group" if name == "Backlog" else "")
    return group, i, j


def move(sections, which, direction):
    """[(file, number)] to write so ticket `which` moves one place; [] at the edge or when unknown (`why_not` says
    which). In the Backlog the number is `order` within the ticket's group; in any other section it is `priority`,
    swapped with the neighbour's, the numbers kept strictly rising when two tickets shared one."""
    got = neighbours(sections, which, direction)
    if isinstance(got, str):
        return []
    group, i, j = got
    name = find(sections, which)[0]
    group = list(group)
    group[i], group[j] = group[j], group[i]
    if name == "Backlog":
        return [(t["file"], n + 1) for n, t in enumerate(group) if t["order"] != n + 1]
    numbers = sorted(t["priority"] for t in group)
    for n in range(1, len(numbers)):
        numbers[n] = max(numbers[n], numbers[n - 1] + 1)
    return [(t["file"], numbers[n]) for n, t in enumerate(group) if t["priority"] != numbers[n]]


def why_not(sections, which, direction):
    """Why a press cannot reorder: '' when it can."""
    got = neighbours(sections, which, direction)
    return got if isinstance(got, str) else ""


NOT_PARKED = ("doing", "review", "check", "done", "later")  # an agent may be working on these (or it is parked already)


def park(sections, which):
    """The ticket's file when it may be parked as later, else the reason (a string without a path)."""
    found = find(sections, which)
    if not found:
        return f"{which} is not in the ticket list"
    lane = found[2].get("lane") or board.lane(found[2].get("status", ""))
    if lane in NOT_PARKED:
        return f"{which} is {lane}: it cannot be parked"
    return found[2]["file"]


def run(args, say=print):
    if len(args) != 2 or args[0] not in ("up", "down", "park"):
        say(__doc__)
        return 2
    sections = board.read_ticket_list()
    if args[0] == "park":
        got = park(sections, args[1])
        if not Path(got).is_absolute():
            say(got)
            return 1
        why = write_line(got, "later", "status")
        if why:
            say(why)
            return 1
        board.write_ticket_list()
        say(f"{args[1]} parked as later")
        return 0
    changes = move(sections, args[1], args[0])
    if not changes:
        say(why_not(sections, args[1], args[0]) or f"{args[1]} did not move: its neighbour has the same number")
        return 1
    field = field_of(find(sections, args[1])[0])
    for path, number in changes:
        why = write_line(path, number, field)
        if why:
            say(why)
            return 1
    board.write_ticket_list()
    say(f"{len(changes)} ticket(s) changed")
    return 0


def main(args):
    """Run, and leave the outcome in state/ticket-move.json ({ok, id, way, error}) for `herdr-app do` callers, which the
    mod API gives no other way to tell (the command answers ok once delivered)."""
    said = []
    try:
        code = run(args, said.append)
    except Exception as e:  # a missing list or an unwritable file is a failed move, not a crash with no trace
        code = 1
        said.append(f"{type(e).__name__}: {e}")
    text = "\n".join(said).strip()
    print(text)
    result = {"ok": code == 0, "way": args[0] if args else "", "id": args[1] if len(args) > 1 else "",
              "error": "" if code == 0 else text}
    try:
        (board.FACTORY / "state").mkdir(exist_ok=True)
        (board.FACTORY / "state" / "ticket-move.json").write_text(json.dumps(result) + "\n")
    except OSError:
        pass
    return code


def demo():
    """`reorder.py --demo`: move and park two scratch tickets in a temporary state folder and print what
    ticket-move.json said each time. Nothing live is read or written, so QA can see Up, Down and Park work."""
    import tempfile
    from unittest import mock
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "state").mkdir()
        items = []
        for n in (1, 2):
            f = root / f"D-{n}.md"
            f.write_text(f"---\nid: D-{n}\ntitle: Demo {n}\nstatus: ready\npriority: {n}\n---\n## Why\nDemo.\n")
            items.append({"id": f"D-{n}", "group": "", "order": 999, "priority": n, "lane": "ready", "floor": "demo", "file": str(f)})
        (root / "state" / "tickets-demo.json").write_text(json.dumps([{"name": "Backlog", "tickets": items}]))
        failed = 0
        with mock.patch.object(board, "FACTORY", root), mock.patch.object(board, "write_ticket_list"):
            for way, which in (("down", "D-1"), ("park", "D-2")):
                code = main([way, which])
                result = json.loads((root / "state" / "ticket-move.json").read_text())
                print(f"{way} {which}: ok={result['ok']}")
                failed += code != 0 or not result["ok"]
            print((root / "D-2.md").read_text().split("---")[1].strip().replace("\n", " | "))
        return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(demo() if sys.argv[1:] == ["--demo"] else main(sys.argv[1:]))
