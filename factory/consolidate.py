#!/usr/bin/env python3
"""Moving a node floor to the kept node (FA-079, docs/remote-nodes.md). Reads and prints; never changes, stops or deletes anything.

  consolidate.py check <floor>              a node floor is safe to leave: clean tree, nothing unpushed, every ticket a Gitea issue,
                                            no open question or to-do. One line per failed check; exit 1 on any
  consolidate.py plan <floor> <to-node>     the ordered steps and exact commands to move it; runs none of them
"""
import json
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remote  # noqa: E402

FACTORY = Path(__file__).resolve().parent
OPEN = re.compile(r"^- \[ \]", re.M)


def on_node(floor, run, script):
    return run(["exec", "--on", floor["machine"], "--cwd", floor.get("checkout") or "/", "sh", "-c", script])


def check(floor, run, local=FACTORY):
    """The reasons this floor cannot be left yet, one line each; empty when it can. `run(argv)` is hc: stdout, or None when it failed."""
    why = []
    dirty = on_node(floor, run, "git status --porcelain 2>&1")
    if dirty is None:
        return [f"{floor['id']}: cannot read the repo on {floor['machine']}: nothing was checked"]
    if dirty.strip():
        why.append(f"{floor['id']}: uncommitted files in the repo on {floor['machine']}: {len(dirty.strip().splitlines())} file(s)")
    unpushed = on_node(floor, run, "git log --branches --not --remotes --oneline 2>&1")
    if unpushed and unpushed.strip():
        why.append(f"{floor['id']}: {len(unpushed.strip().splitlines())} commit(s) on branches not pushed anywhere")
    tickets = floor.get("tickets", "docs/tickets").strip("/")
    files = {Path(n).stem for n, _ in remote.fetch(floor, run, floor.get("checkout") or "/", f"{tickets}/*.md", r"[\w./-]+\.md")}
    issues = {Path(n).stem for n, _ in remote.gitea_issues(floor, run, tickets)}
    missing = sorted(files - issues)
    if missing:
        why.append(f"{floor['id']}: {len(missing)} ticket(s) not a Gitea issue: {', '.join(missing[:8])}{' ...' if len(missing) > 8 else ''}")
    for name, noun in (("questions.md", "question"), ("todos.md", "to-do")):
        path = Path(local) / "state" / floor["id"] / name
        count = len(OPEN.findall(path.read_text())) if path.exists() else 0
        if count:
            why.append(f"{floor['id']}: {count} open {noun}(s): answer or drop them first")
    return why


def plan(floor, to_node):
    """The steps to move this floor to `to_node`, as [(what, command)]. Nothing here runs."""
    f, old, path = floor["id"], floor["machine"], floor.get("checkout") or "/"
    roles = " ".join(floor.get("roles", ["BA"]))
    return [
        ("Check the floor is safe to leave (stops here on any line it prints)", f"python3 -I factory/consolidate.py check {f}"),
        (f"Create the empty repo on {to_node}'s Gitea", f"hc exec --on {to_node} tea repos create --name {shlex.quote(f)}"),
        (f"Push every branch and tag from {old} to it (replace <url> with that repo's clone URL)",
         f"hc exec --on {old} --cwd {shlex.quote(path)} git push --mirror <url>"),
        (f"Take {f} off {old} in my/floors.json (the old node and its repo stay; this edit is the only undo you need)",
         f"python3 -I -c \"import json,pathlib as p; q=p.Path('factory/my/floors.json'); d=json.loads(q.read_text()); d['floors']=[x for x in d['floors'] if x['id']!='{f}']; q.write_text(json.dumps(d,indent=2))\""),
        (f"Add it on {to_node}", f"python3 -I factory/remote.py add {to_node} {f} {shlex.quote(path)}"),
        (f"Start its agents on {to_node}; their `hc` names (<floor>-<role>) follow them", f"python3 -I factory/remote.py start {f} {roles}"),
        (f"Check it end to end: a ticket, a pull request, a merge on {to_node}; then run check again from there", f"python3 -I factory/remote.py ready {f}"),
        (f"Only now, by hand: stop {old} and delete its volume if you want to (nothing here does)", "# docker compose down   (keeps volumes)"),
    ]


def main(argv):
    floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
    floor = next((f for f in floors if f["id"] == (argv[1:2] or [""])[0] and f.get("machine")), None)
    if argv[:1] not in (["check"], ["plan"]) or not floor:
        sys.exit(__doc__)
    if argv[0] == "check":
        why = check(floor, remote.hc_runner(floor.get("via", ())))
        print("\n".join(why) or f"{floor['id']}: safe to leave")
        sys.exit(1 if why else 0)
    if len(argv) != 3:
        sys.exit(__doc__)
    for n, (what, cmd) in enumerate(plan(floor, argv[2]), 1):
        print(f"{n}. {what}\n   {cmd}")


if __name__ == "__main__":
    main(sys.argv[1:])
