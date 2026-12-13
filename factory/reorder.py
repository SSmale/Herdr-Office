"""Move a backlog ticket up or down inside its group: python3 -I factory/reorder.py up|down <ticket id>

Reads the Backlog section of state/tickets.json (what the panel shows), swaps the ticket with its neighbour in the same
group and writes the new `order:` number into the files that changed. Only that one front matter line is touched; the
floor commits the change. No agent, no tokens."""
import json
import re
import sys
from pathlib import Path

import board


def set_order(path, number):
    """Put `order: <number>` in the file's front matter, replacing the line or adding it before the closing ---."""
    text = Path(path).read_text()
    head = re.match(r"---\n(.*?)\n---", text, re.S)
    if not head:
        raise ValueError(f"{path} has no front matter")
    block = head.group(1)
    if re.search(r"^order:.*$", block, re.M):
        block = re.sub(r"^order:.*$", f"order: {number}", block, flags=re.M)
    else:
        block += f"\norder: {number}"
    Path(path).write_text(f"---\n{block}\n---" + text[head.end():])


def move(sections, which, direction):
    """[(file, number)] to write so ticket `which` moves one place in its group; [] at the edge or when unknown."""
    backlog = next((s["tickets"] for s in sections if s["name"] == "Backlog"), [])
    mine = next((t for t in backlog if t["id"] == which), None)
    if not mine:
        return []
    group = [t for t in backlog if t["group"] == mine["group"]]
    i = group.index(mine)
    j = i + (1 if direction == "down" else -1)
    if not 0 <= j < len(group):
        return []
    group[i], group[j] = group[j], group[i]
    return [(t["file"], n + 1) for n, t in enumerate(group) if t["order"] != n + 1]


def main(args):
    if len(args) != 2 or args[0] not in ("up", "down"):
        print(__doc__)
        return 2
    sections = json.loads((board.FACTORY / "state" / "tickets.json").read_text())
    changes = move(sections, args[1], args[0])
    for path, number in changes:
        set_order(path, number)
    if changes:
        board.write_ticket_list()
    print(f"{len(changes)} ticket(s) changed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
