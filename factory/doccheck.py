#!/usr/bin/env python3
"""Says where a floor's roadmap has drifted from its tickets, using no tokens.

Only floors with "increments" have a roadmap in the building's format. Findings go to the floor's manager once, and
again only when they change.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves it out
import board
import checkouts
import say

FACTORY = Path(__file__).resolve().parent


def problems(roadmap, options, files):
    """What is out of step. files: (name, text) of each file in the tickets folder."""
    tickets = {t["id"]: board.column(t["status"]) for t in (board.ticket(text) for _, text in files) if t}
    names = {name for name, _ in files}
    found = []
    if not re.search(r"^Updated .*\d", roadmap, re.M):
        found.append("no 'Updated <date>' line under the title")
    for heading in ("Now", "Next"):
        part = re.search(rf"^## {heading}:.*$((?:\n(?!## ).*)*)", roadmap, re.M)
        if not part:
            found += ["no '## Now:' heading"] if heading == "Now" else []
            continue
        listed = [i for i in tickets if mentions(part.group(1), i)]
        if heading == "Now" and not listed:
            found.append("Now lists no ticket")
        elif heading == "Now" and all(tickets[i] == "done" for i in listed):
            found.append("Now is finished: move Next up")
        elif heading == "Next":
            found += [f"Next lists {i}, already done" for i in listed if tickets[i] == "done"]
    both = f"{roadmap}\n{options}"
    gone = sorted({n for n in re.findall(r"\]\((?:\./)?tickets/([^)#/]+\.md)", both) if n not in names})
    found += [f"links to a ticket that does not exist: {', '.join(gone)}"] if gone else []
    loose = sorted(i for i, where in tickets.items() if where in ("todo", "doing") and not mentions(both, i))
    if loose:
        found.append(f"open tickets on neither the roadmap nor options: {', '.join(loose[:8])}"
                     + (f" and {len(loose) - 8} more" if len(loose) > 8 else ""))
    return found


def mentions(text, ticket):
    return re.search(rf"(?<![\w-]){re.escape(ticket)}(?![\w-])", text) is not None


def main():
    floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
    found = {}
    for f in floors:
        if not (f.get("increments") and f.get("path")):
            continue
        folder = Path(f["path"]) / f.get("tickets", "docs/tickets")
        pages = dict(board.committed(folder.parent))  # roadmap.md sits beside the tickets
        if "roadmap.md" in pages:
            found[f["id"]] = problems(pages["roadmap.md"], pages.get("options.md", ""), board.committed(folder))
    saved = FACTORY / "state" / "doccheck.json"
    try:
        before = json.loads(saved.read_text())
    except (OSError, ValueError):
        before = {}
    for floor in checkouts.news(found, before):
        try:
            say.keep(f"{floor}-manager", "DRIFT " + "; ".join(found[floor]))
        except (OSError, subprocess.SubprocessError) as error:
            print(floor, error, flush=True)
    saved.parent.mkdir(exist_ok=True)
    saved.write_text(json.dumps(found, indent=2))
    for floor, lines in found.items():
        for line in lines:
            print(floor, line)


if __name__ == "__main__":
    main()
