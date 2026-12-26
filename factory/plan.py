#!/usr/bin/env python3
"""A plan beside the ticket (FA-050): docs/tickets/<ID>.plan.md, reviewed in the panel before the dev builds. No tokens.

  python3 -I factory/plan.py check [folder]                   lists tickets past `ready` that need a plan and lack one
  python3 -I factory/plan.py review <plan file> approve|changes [--again] [text]
                                                              sets the plan's status or round, prints the message to send

The plan has front matter `plan_for: <ID>`, `status: planned|approved` (and `round: n` once changes were asked) and the
sections Outcome, Steps, Exercise, Not done. It has no `id`, so the board never mistakes it for a ticket.
A ticket with `plan: none` is exempt (work that began before plans, or one with no behaviour to show).
"""
import re
import sys
from pathlib import Path

SKIP = ("docs", "chore")
OPEN = ("doing", "review", "check")


def fields(text):
    head = re.match(r"---\n(.*?)\n---", text, re.S)
    return dict(re.findall(r"^(\w+):[ \t]*(.*)$", head.group(1), re.M)) if head else {}


def problems(folder):
    found = []
    for path in sorted(Path(folder).glob("*.md")):
        if path.name.endswith(".plan.md"):
            continue
        f = fields(path.read_text())
        status = re.split(r"[\s:,;]", f.get("status", "").strip().lower())[0]
        if "id" not in f or status not in OPEN or f.get("category", "").strip().lower() in SKIP or f.get("plan", "").strip() == "none":
            continue
        plan = path.with_name(f"{f['id'].strip()}.plan.md")
        if not plan.is_file():
            found.append(f"{f['id']} is {status} with no plan: write docs/tickets/{f['id']}.plan.md")
        elif not re.search(r"^## Exercise\s*\n\s*\S", plan.read_text(), re.M):
            found.append(f"{f['id']}.plan.md has no ## Exercise (the herdr-app do command that shows it works)")
    return found


def review(path, way, text="", again=False):
    """(ok, message to the ticket's owner) or (False, why). approve sets status: approved; changes counts a round."""
    path = Path(path)
    body = path.read_text()
    f = fields(body)
    if way not in ("approve", "changes") or "plan_for" not in f:
        return False, "not a plan file, or the step is not approve|changes"
    text = text.strip()
    if way == "changes":
        if not text:
            return False, "say what to change"
        done = int(f.get("round", "0").strip() or 0)
        if done and not again:
            return False, "one round only: a second round happens when the human asks for it"
        if re.search(r"^round:", body, re.M):
            body = re.sub(r"^round:.*$", f"round: {done + 1}", body, count=1, flags=re.M)
        else:
            body = re.sub(r"^(status:.*)$", rf"\1\nround: {done + 1}", body, count=1, flags=re.M)
    else:
        body = re.sub(r"^status:.*$", "status: approved", body, count=1, flags=re.M)
    path.write_text(body)
    head = f"PLAN REVIEW {f['plan_for'].strip()}: {way}"
    return True, f"{head}\n{text}" if text else head


def main(args):
    if args[:1] == ["check"]:
        found = problems((args[1:2] or ["docs/tickets"])[0])
        print("\n".join(found))
        return 1 if found else 0
    if args[:1] == ["review"] and len(args) >= 3:
        again = "--again" in args
        rest = [a for a in args[3:] if a != "--again"]
        ok, out = review(args[1], args[2], " ".join(rest), again)
        print(out)
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
