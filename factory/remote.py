#!/usr/bin/env python3
"""Floors that live on another machine reached with hc (`hc machine ls`): read-only unless the floor has node_agents.

  remote.py discover <machine>            the floors that machine runs (terminals named <floor>-<role>) and this panel lacks
  remote.py add <machine> <floor> [dir]   adds one to floors.json with `machine` and `checkout` instead of `path`; starts nothing
  remote.py ready <floor>                 exit 0 only if the node has every file a start needs, as here (see docs/remote-nodes.md)
  remote.py start <floor> <ROLE>...       starts those roles on the node; only for a floor with "node_agents": true and a ready node
  remote.py live <floor>                  reads the floor's questions, to-dos, notes and the node's inbox now (5 s cache), state/<floor>/live.json
  remote.py state                         writes state/remote/<floor>.json for every machine floor: terminals, branch, last commit

A floor's `via` (a list, e.g. ["docker", "exec", "box"]) is put in front of hc, for a machine only another hc can reach.
It reads, except `start` (agents on the node) and the building-manager mailbox terminal, which only appends lines to a file.
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_floor  # noqa: E402
import gitea_tickets  # noqa: E402
import nodefiles  # noqa: E402
import tokens  # noqa: E402
import viapath  # noqa: E402

viapath.fix()

FACTORY = Path(__file__).resolve().parent
HC = os.environ.get("HC") or os.path.expanduser("~/.local/bin/hc")


def prefix(name):
    return name.split("-", 1)[0] if "-" in name else None


def on(machine, address):
    return address.startswith(f"{machine}/")


def discover(listing, machine, known=()):
    found = {}
    for t in listing.get("terminals", []):
        name = (t.get("name") or "").strip()  # a Windows node can leave a \r behind
        floor = prefix(name)
        if floor and on(machine, t["address"]) and floor not in known:
            found.setdefault(floor, []).append(name)
    return found


def add(root, machine, floor, cwd=""):
    path = Path(root) / "my" / "floors.json"
    data = json.loads(path.read_text())
    if any(f["id"] == floor for f in data["floors"]):
        raise ValueError(f"{floor} is already a floor")
    data["floors"].append({"id": floor, "name": f"{floor.capitalize()} ({machine})", "note": f"On machine {machine}, read-only",
                           "machine": machine, "checkout": cwd, "push": False, "merge": False, "roles": ["BA"]})
    path.write_text(json.dumps(data, indent=2))
    init_floor(root, floor)


def init_floor(root, floor):
    """The same set-up a local floor gets (add_floor.init_floor); floor is its id or its floors.json entry."""
    return add_floor.init_floor(root, floor["id"] if isinstance(floor, dict) else floor)


MIRRORED = ("questions.md", "todos.md", "notes.md")  # what a node's agents leave for the human, shown here like a local floor's


LIVE_TTL = 5  # seconds a live read of a node floor is reused, so the panel does not hammer the node


def closed_here(folder, name, line):
    """Remembers a question or to-do the human closed on this machine: the node's file still has it open (FA: node floors)."""
    path = folder / "closed-here.json"
    try:
        marks = json.loads(path.read_text())
    except (OSError, ValueError):
        marks = {}
    marks.setdefault(name, []).append(line)
    put(path, json.dumps(marks))


def keep_closed(folder, name, text):
    """The node's copy of one file, with what was closed here still ticked. A mark goes once the node no longer has the line open."""
    path = folder / "closed-here.json"
    try:
        marks = json.loads(path.read_text())
    except (OSError, ValueError):
        return text
    lines = text.splitlines(True)
    still = [line for line in marks.get(name, []) if any(x.rstrip("\n") == line for x in lines)]
    if still != marks.get(name, []):
        put(path, json.dumps({**marks, name: still}))
    return "".join(x.replace("- [ ]", "- [x]", 1) if x.rstrip("\n") in still else x for x in lines)


def live(floor, run, local=FACTORY, now=None, ttl=LIVE_TTL):
    """Reads what you act on (questions, to-dos, notes, and the node's own inbox/) from the node now, into state/<floor>/,
    unless it was read less than ttl seconds ago. state/<floor>/live.json says when, and whether the node answered:
    {"at": last try, "ok": did it answer, "copy": when the copy shown was last good}."""
    now = time.time() if now is None else now
    folder = Path(local) / "state" / floor["id"]
    mark = folder / "live.json"
    try:
        seen = json.loads(mark.read_text())
    except (OSError, ValueError):
        seen = {}
    if seen.get("ok") and now - seen.get("at", 0) < ttl:
        return seen
    ok = True
    for name in MIRRORED:
        out = node_read(floor, run, node_factory(floor) + "/state/" + floor["id"] + "/" + name)
        if out is None:
            ok = False
        else:
            put(folder / name, keep_closed(folder, name, out))
    inbox = Path(local) / "inbox" / floor["id"]
    base = f"{node_factory(floor)}/inbox/{floor['id']}"
    if is_windows(floor):
        mails = node_files(floor, run, base, "*.md", r"[\w.-]+\.md")
    else:
        out = run(["exec", "--on", floor["machine"], "sh", "-c", f"cd {shlex.quote(base)} 2>/dev/null; for f in *.md; do [ -f \"$f\" ] && {{ echo \"=====FILE $f\"; cat \"$f\"; }}; done; true"])
        if out is None:
            ok = False
        mails = [(p.partition("\n")[0].strip(), p.partition("\n")[2]) for p in (out or "").split("=====FILE ")[1:]]
    for name, text in mails:
        if re.fullmatch(r"[\w.-]+\.md", name) and ".." not in name and not (inbox / name).exists():
            put(inbox / name, text)  # a message the node's agent wrote; one already here is never replaced
    pull_replies(floor, run, local)
    pull_history(floor, run, local)  # FA-122: History is read when it is opened, not only on the timer
    seen = {"at": now, "ok": ok, "copy": now if ok else seen.get("copy", seen.get("at", 0))}
    put(mark, json.dumps(seen))
    return seen


def live_line(seen, now):
    """The card's line about how fresh the floor's state is; empty when it has never been read live."""
    if not seen:
        return ""
    if seen.get("ok"):
        return f"live {int(now - seen['at'])} s ago"
    return f"node unreachable, showing the copy from {int(now - seen.get('copy', 0))} s ago"


def winpath(path):
    return path.replace("/", "\\")


def node_read(floor, run, path):
    """The text of one file on the node ("" when it is not there), None when the node cannot be asked. On a Windows node
    no sh or cat exists: cmd.exe types the file, and a missing one is no error. Line endings come back as \n (FA-129)."""
    if is_windows(floor):
        p = winpath(path)
        out = run(["exec", "--on", floor["machine"], "cmd", "/c", f'if exist "{p}" type "{p}"'])
    else:
        out = run(["exec", "--on", floor["machine"], "sh", "-c", f"cat {shlex.quote(path)} 2>/dev/null; true"])
    return out.replace("\r\n", "\n") if out is not None else None


def node_files(floor, run, base, pattern, name_ok):
    """[(name, text)] of the files named by pattern (a file name glob) directly in base on a Windows node: one dir call,
    then one type per file, no sh. A name not matching name_ok is dropped."""
    where = winpath(base.rstrip("/\\"))
    out = run(["exec", "--on", floor["machine"], "cmd", "/c", f'if exist "{where}" dir /b "{where}\\{pattern}" 2>nul & exit /b 0'])
    found = []
    for name in (out or "").replace("\r\n", "\n").split("\n"):
        name = name.strip()
        if name and re.fullmatch(name_ok, name) and ".." not in name:
            text = node_read(floor, run, f"{base.rstrip('/')}/{name}")
            if text is not None:
                found.append((name, text))
    return found


def pull_replies(floor, run, local=FACTORY):
    """A message sent from here and answered on the node is answered: else this machine's timer keeps chasing it."""
    state_dir = f"{node_factory(floor)}/state/{floor['id']}"
    folder = Path(local) / "state" / floor["id"]
    for name, text in fetch(floor, run, state_dir, "sent/*.json", r"sent/[\w.-]+\.json"):
        try:
            mine, theirs = json.loads((folder / name).read_text()), json.loads(text)
        except (OSError, ValueError):
            continue  # one the node sent itself is not listed here
        if theirs.get("reply") and not mine.get("reply"):
            put(folder / name, json.dumps({**mine, "reply": theirs["reply"]}))


def pull_history(floor, run, local=FACTORY):
    """The managers' history days of a node floor, so the panel's History view lists its reports like a local floor's."""
    state_dir = f"{node_factory(floor)}/state/{floor['id']}"
    folder = Path(local) / "state" / floor["id"]
    for name, text in fetch(floor, run, state_dir, "history/*.md", r"history/\d{4}-\d\d-\d\d\.md"):
        put(folder / name, text)


def pull(floor, run, local=FACTORY):
    """Copies the floor's open questions, to-dos and notes from the node into state/<floor>/, so the panel lists them as a local floor's.
    One way: the node's file wins. A file that cannot be read is left as it was."""
    folder = Path(local) / "state" / floor["id"]
    for name in MIRRORED:
        out = node_read(floor, run, node_factory(floor) + "/state/" + floor["id"] + "/" + name)
        if out is not None:
            folder.mkdir(parents=True, exist_ok=True)
            (folder / name).write_text(keep_closed(folder, name, out))
    pull_replies(floor, run, local)
    pull_history(floor, run, local)
    state_dir = f"{node_factory(floor)}/state/{floor['id']}"
    # meetings: meetings.py reads state/<floor>/meetings/, so the Meetings view and the meeting room need nothing more
    for name, text in fetch(floor, run, state_dir, "meetings/*.md", r"meetings/[\w.-]+\.md"):
        put(folder / name, text)
    # the tickets, roadmap and other docs: board.py reads this copy as a local floor's checkout (Board, Tickets, Docs views)
    tickets = floor.get("tickets", "docs/tickets").strip("/")
    docs = tickets.rpartition("/")[0] or "."
    where = "" if docs == "." else docs + "/"
    sha, found = fetch_main(floor, run, floor.get("checkout") or "/", [where, tickets + "/", where + "adr/"], r"[\w./-]+\.md")
    issues = gitea_issues(floor, run, tickets) if floor.get("gitea") is True else []
    if found or issues:
        shutil.rmtree(folder / "mirror", ignore_errors=True)  # a ticket the node deleted goes too
        put(folder / "mirror-from.txt", f"main at {sha}\n" if sha else "")  # the card says which commit the copy is from
        for name, text in found:
            put(folder / "mirror" / name, text)
        for name, text in issues:  # on a Gitea floor the issue is the ticket: it wins over a file of the same id
            put(folder / "mirror" / tickets / name, text)
    # today's tokens of this floor on the node, so the budget counts its spend
    out = node_read(floor, run, node_factory(floor) + "/state/tokens.json")
    try:
        mine = json.loads(out)["floors"][floor["id"]] if out else None
        if mine:
            mine["agents"] = [{k: v for k, v in a.items() if k != "floor"} for a in json.loads(out).get("agents", []) if a.get("floor") == floor["id"]]
            put(folder / "tokens.json", json.dumps({"date": json.loads(out)["date"], **mine}))
            return
    except (ValueError, KeyError, TypeError):
        pass
    counted = count_logs(floor, run)
    if counted is not None:  # a node that cannot be reached leaves the copy as it was; tokens.py shows a stale copy as unknown
        put(folder / "tokens.json", json.dumps(counted))


def count_logs(floor, run, today=None):
    """Today's spend of the floor, counted here from the node's Claude session logs (read with hc exec), for a node
    without tokens.py. {"date", "used", "cached", "opus"}, {"date", "unknown": reason} when the logs cannot be read,
    None when the node cannot be reached at all."""
    from datetime import date
    today = today or date.today()
    base = {"date": today.isoformat()}
    if not floor.get("checkout"):
        return None  # no checkout to find the logs by: tokens.py shows it as unknown
    if is_windows(floor):  # the session logs are read with find and grep: no sh there, so the spend is shown as unknown
        return {**base, "unknown": "token counting from session logs is not available on a Windows node"}
    pre = re.sub(r"[^A-Za-z0-9]", "-", floor["checkout"].rstrip("/") + "/.claude/worktrees/factory-")
    out = run(["exec", "--on", floor["machine"], "sh", "-c",
               f"cd \"$HOME/.claude/projects\" 2>/dev/null || {{ echo =====NOLOGS; exit 0; }}; "
               f"for d in {shlex.quote(pre)}*; do [ -d \"$d\" ] && find \"$d\" -name '*.jsonl' -newermt {today.isoformat()} "
               "-exec grep -h '\"usage\"' {} +; done; true"])
    if out is None:
        return None
    if out.startswith("=====NOLOGS"):
        return {**base, "unknown": "the node has no Claude session logs"}
    return {**base, **tokens.totals(tokens.usages(out.splitlines(), today).values())}


def gitea_issues(floor, run, tickets):
    """[(ID.md, ticket text)] of the floor's Gitea issues. Read with Gitea's REST API from the node (the node's tea 0.9.2
    crashes and has no `api`), the tea list only as a fallback. Nothing when it cannot be read."""
    issues = []
    for page in range(1, 9):
        out = run(api_argv(floor, f"repos/{{repo}}/issues?state=all&type=issues&limit=50&page={page}"))
        try:
            got = json.loads(out) if out else None
        except ValueError:
            got = None
        if not isinstance(got, list):
            break
        issues += got
        if len(got) < 50:
            return gitea_tickets.tickets_from(json.dumps(issues))
    if issues:
        return gitea_tickets.tickets_from(json.dumps(issues))
    out = run(["exec", "--on", floor["machine"], "--cwd", floor.get("checkout") or "/", "tea", "issues", "list", "--state", "all",
               "--output", "json", "--fields", "index,title,body,labels,assignees,state", "--limit", "200"])
    return gitea_tickets.tickets_from(out) if out else []


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def from_line(sha):
    """The card's words for the commit of main the copied tickets come from; empty when unknown."""
    return f"from main at {sha}" if sha else ""


def fetch_main(floor, run, base, dirs, name_ok):
    """(short sha, [(relative name, text)]) of the .md files directly in the dirs on the node repository's main, one hc call,
    read with git so a work branch or an uncommitted edit never shows. main is the branch named main, else the repository's
    default branch (origin/HEAD). Nothing when there is neither, or the node cannot be read."""
    if is_windows(floor):
        return fetch_main_windows(floor, run, base, dirs, name_ok)
    paths = " ".join(shlex.quote(d) for d in dirs if d)
    root = "git ls-tree --name-only $r" if "" in dirs else ""
    lists = f"git ls-tree --name-only $r -- {paths}" if paths else ""
    script = (f"cd {shlex.quote(base)} 2>/dev/null && "
              "r=$(git rev-parse -q --verify 'main^{commit}' || git rev-parse -q --verify 'origin/HEAD^{commit}') && [ -n \"$r\" ] && "
              "{ echo \"=====REF $(git rev-parse --short $r)\"; "
              + ("{ " + (root + "; " if root else "") + lists + "; }" if lists or root else "true")
              + " | while IFS= read -r f; do case \"$f\" in *.md) echo \"=====FILE $f\"; git show \"$r:$f\";; esac; done; }; true")
    out = run(["exec", "--on", floor["machine"], "sh", "-c", script])
    sha = ""
    found = []
    pieces = re.split(r"(?m)^=====(REF|FILE) ", out or "")[1:]
    for kind, part in zip(pieces[::2], pieces[1::2]):
        head, _, text = part.partition("\n")
        if kind == "REF":
            sha = head.strip()
        else:
            name = head.strip()
            if re.fullmatch(name_ok, name) and ".." not in name and not name.startswith("/"):
                found.append((name, text))
    return sha, found


def fetch_main_windows(floor, run, base, dirs, name_ok):
    """fetch_main without sh: git runs directly on the node, one call for the ref, one for the listing, one per file."""
    def git(*args):
        out = run(["exec", "--on", floor["machine"], "--cwd", base, "git", *args])
        return out.replace("\r\n", "\n") if out is not None else None
    ref = ""
    for name in ("main", "origin/HEAD"):
        ref = (git("rev-parse", "-q", "--verify", f"{name}^{{commit}}") or "").strip()
        if ref:
            break
    if not ref:
        return "", []
    sha = (git("rev-parse", "--short", ref) or "").strip()
    paths = [d for d in dirs if d]
    listing = git("ls-tree", "--name-only", ref, *(["--", *paths] if paths else [])) or ""
    if "" in dirs:
        listing += "\n" + (git("ls-tree", "--name-only", ref) or "")
    found = []
    for name in dict.fromkeys(n.strip() for n in listing.split("\n")):
        if name.endswith(".md") and re.fullmatch(name_ok, name) and ".." not in name and not name.startswith("/"):
            text = git("show", f"{ref}:{name}")
            if text is not None:
                found.append((name, text))
    return sha, found


def fetch(floor, run, base, globs, name_ok):
    """[(relative name, text)] of the node's files matching the globs under base, one hc call; a name not matching
    name_ok, or climbing out of base, is dropped. Nothing when the node cannot be read."""
    if is_windows(floor):
        found = []
        for glob in globs.split():
            folder, _, pattern = glob.rpartition("/")
            found += [(f"{folder}/{n}" if folder else n, t) for n, t in node_files(floor, run, f"{base}/{folder}" if folder else base, pattern, r"[^/\\]+")]
        return [(n, t) for n, t in found if re.fullmatch(name_ok, n) and ".." not in n]
    out = run(["exec", "--on", floor["machine"], "sh", "-c",
               f"cd {shlex.quote(base)} 2>/dev/null && for f in {globs}; do [ -f \"$f\" ] && {{ echo \"=====FILE $f\"; cat \"$f\"; }}; done; true"])
    found = []
    for part in (out or "").split("=====FILE ")[1:]:
        name, _, text = part.partition("\n")
        name = name.strip()
        if re.fullmatch(name_ok, name) and ".." not in name and not name.startswith("/"):
            found.append((name, text))
    return found


def is_windows(floor):
    """A floor on a Windows node: `os` says so, or its checkout is a drive path (C:\\... or C:/...). Its ssh shell is cmd.exe (FA-128)."""
    return floor.get("os") == "windows" or bool(re.match(r"[A-Za-z]:[\\/]", floor.get("checkout") or ""))


def state(floor, listing, run):
    machine = floor["machine"]
    terminals = [{"name": t["name"], "agent": t.get("agent", ""), "state": t.get("state", ""), "status": t.get("status", "")}
                 for t in listing.get("terminals", []) if on(machine, t["address"]) and (t.get("name") or "").startswith(floor["id"] + "-")]
    if is_windows(floor):  # no sh on the node: hc exec runs git itself, one call each
        cwd = ["--cwd", floor.get("checkout") or "C:\\"]
        log = (run(["exec", "--on", machine, *cwd, "git", "log", "-1", "--format=%h %s"]) or "").strip()
        branch = (run(["exec", "--on", machine, *cwd, "git", "rev-parse", "--abbrev-ref", "HEAD"]) or "").strip()
        lines = [log, branch] if log and branch else []
    else:
        out = run(["exec", "--on", machine, "--cwd", floor.get("checkout") or "/",
                   "sh", "-c", "git log -1 --format='%h %s' 2>/dev/null; git rev-parse --abbrev-ref HEAD 2>/dev/null"])
        lines = (out or "").strip().split("\n") if out else []
    return {"machine": machine, "terminals": terminals, "commit": lines[0] if len(lines) > 1 else "", "branch": lines[1] if len(lines) > 1 else ""}


def needed_clis(floor):
    """The CLIs this floor's agents use on the node: hc, git, python3 and the agent's own CLI, and its forge's, if any.
    Gitea floors use the bundle's own client, so they need neither gh nor glab; a floor that merges locally needs none."""
    clis = ["hc", "git", "python" if is_windows(floor) else "python3", "codex" if floor.get("agent") == "codex" else "claude"]
    if floor.get("gitea") is True or floor.get("local") is True:
        return clis
    if floor.get("gitlab") is True:
        return clis + ["glab"]
    if floor.get("push") or floor.get("merge") is True:
        return clis + ["gh"]
    return clis


def node_factory(floor):
    return floor.get("node_factory") or (floor.get("checkout") or "").rstrip("/") + "/factory"


def ready(floor, run, local=FACTORY, clis=None):
    """Why this node may not run agents yet, or "" when its guard is the same as ours."""
    if not floor.get("machine"):
        return f"{floor['id']} is not a machine floor"
    if floor.get("node_agents") is not True:
        return f"{floor['id']}: node_agents is off, the floor stays read-only"
    asked = clis if clis is not None else needed_clis(floor)
    if is_windows(floor):
        return ready_windows(floor, run, asked)
    compared = nodefiles.compare(floor, run, node_factory(floor), local,
                                 f"for c in {' '.join(asked)}; do command -v $c >/dev/null || echo missing:$c; done; "
                                 # start-floor.sh and the hooks call hc by this path, whatever the PATH holds
                                 '[ -x "$HOME/.local/bin/hc" ] || echo "missing:~/.local/bin/hc"')
    if compared is None:
        return f"{floor['id']}: {floor['machine']} is unreachable; check `hc machine ls`, then that it is on and connected"
    wrong = nodefiles.describe(floor, compared)
    if wrong:
        hint = f"run factory/sync-nodes.py {floor['id']}" if floor.get("container") else "install them first"
        return f"{floor['id']}: {'; '.join(wrong)}; {hint}"
    missing = [l.split(":", 1)[1] for l in compared["rest"] if l.startswith("missing:")]
    if missing:
        return f"{floor['id']}: {', '.join(missing)} not installed on {floor['machine']}; install {'it' if len(missing) == 1 else 'them'} there"
    return ""


def ready_windows(floor, run, asked):
    """A Windows node (cmd.exe, no sh): look for each CLI with where.exe, and never call it ready. Its guard hooks run `python3 -I guard.py`
    and its agents start through gateway-env.sh (sh), so the guard cannot be proven the same as ours; docs/windows-node.md has the rows (FA-128)."""
    machine, fid = floor["machine"], floor["id"]
    if run(["exec", "--on", machine, "cmd", "/c", "echo", "ok"]) is None:
        return f"{fid}: {machine} is unreachable; check `hc machine ls`, then that it is on and connected"
    missing = []
    for cli in asked:
        found = run(["exec", "--on", machine, "where.exe", cli])
        if not found or (cli.startswith("python") and "WindowsApps" in found):  # the Microsoft Store stub is not a Python
            missing.append(cli)
    if missing:
        return f"{fid}: {', '.join(missing)} not installed on {machine}; install {'it' if len(missing) == 1 else 'them'} there"
    return f"{fid}: agents cannot start on {machine} yet: Windows has no sh, so the guard hooks and gateway-env.sh do not run (docs/windows-node.md)"


# FA-140: the node's tea (0.9.2) has no `api`: ask Gitea's REST API from the node with the login git already has there
# (git credential fill), so no token leaves the node. $1 is the API path; the repo's origin gives the server.
API_SH = ('url=$(git remote get-url origin) || exit 1; base=${url%/*/*}; '
          'c=$(printf "url=%s\\n\\n" "$url" | git credential fill) || exit 1; '
          'u=$(printf %s "$c" | sed -n "s/^username=//p"); p=$(printf %s "$c" | sed -n "s/^password=//p"); '
          'repo=${url#"$base"/}; repo=${repo%.git}; path=$(printf %s "$1" | sed "s#{repo}#$repo#"); '
          'curl -fsS -u "$u:$p" "$base/api/v1/$path"')


def api_argv(floor, path):
    if is_windows(floor):  # no sh there; a Windows node's tea is the newer one
        return ["exec", "--on", floor["machine"], "--cwd", floor.get("checkout") or "/", "tea", "api", path]
    return ["exec", "--on", floor["machine"], "--cwd", floor.get("checkout") or "/", "sh", "-c", API_SH, "sh", path]


def ci(floor, run):
    """The build state of a node floor's pull requests, asked through the node: {red, problems, unknown, note}.
    Only a Gitea floor has checks to ask; any other says "no CI". A node that cannot be asked is unknown, never red."""
    out = {"red": False, "problems": [], "unknown": [], "note": ""}
    if floor.get("gitea") is not True or not floor.get("repo"):
        out["note"] = "no CI"
        return out
    def ask(path):
        got = run(api_argv(floor, path))
        return json.loads(got) if got else None
    try:
        pulls = ask(f"repos/{floor['repo']}/pulls?state=open")
        if pulls is None:
            out["unknown"].append(f"{floor['machine']} could not be asked")
            return out
        seen = 0
        for pr in pulls:
            status = ask(f"repos/{floor['repo']}/commits/{pr['head']['sha']}/status") or {}
            seen += status.get("total_count", 0)
            if status.get("state") in ("failure", "error"):
                out["problems"].append(f"{floor['id']}: PR #{pr['number']} is failing")
        out["red"] = bool(out["problems"])
        out["note"] = "" if seen or out["red"] else "no CI"
    except (ValueError, KeyError, TypeError) as error:
        out["unknown"].append(f"{floor['id']}: {error}"[:120])
    return out


def machines_of(run):
    """The machines added to hc here: `hc machine ls --json` is {"machines": [{"name", "state", ...}]} (`hc ls --json` has none). None when it cannot be read."""
    out = run(["machine", "ls", "--json"])
    try:
        return json.loads(out)["machines"] if out else None
    except (ValueError, KeyError, TypeError):
        return None


def machine_reason(floor, machines):
    """Why the floor's machine cannot be reached at all (FA-105): not added to hc here, or added but not connected; "" when it is up,
    when the list could not be read (None) or when the floor goes through a via (that machine belongs to another hc)."""
    if floor.get("via") or not floor.get("machine") or machines is None:
        return ""
    name = floor["machine"]
    known = {m.get("name"): m for m in machines}
    if name not in known:
        return f"machine {name} is not added: run hc machine add {name} <ssh-target>"
    m = known[name]
    state = m.get("state")
    if state == "needs_login":
        return f"machine {name} needs_login: run hc machine login {name}"
    if state == "unreachable":
        if "core" in (m.get("why") or ""):
            return f"machine {name} stale core id: the node was rebuilt; run demo/nodes-demo/scripts/floors.sh setup"
        return f"machine {name} unreachable: check that the node is up, then hc machine login {name}"
    if state != "connected":
        return f"machine {name} is not connected: run hc machine login {name}"
    return ""


def card_reason(floor, run, listing, machines=None):
    """One line for the floor's card when its machine or node is not ready, or ready with nobody running yet; "" when all is well.
    machines is machines_of(...); None skips the machine check."""
    why = machine_reason(floor, machines) or ready(floor, run)
    if why:
        return why
    mine = [t for t in listing.get("terminals", []) if on(floor["machine"], t["address"]) and (t.get("name") or "").startswith(floor["id"] + "-")]
    return "" if mine else f"{floor['id']}: ready, no agents running yet; start the floor"


def write_reason(root, floor_id, why):
    """state/<floor>/not-ready.txt holds the reason the panel shows on the card; no file when there is none."""
    path = Path(root) / "state" / floor_id / "not-ready.txt"
    if why:
        put(path, why + "\n")
    else:
        path.unlink(missing_ok=True)


def prompt_files(floor, role_file):
    """The role texts a node agent gets: what its floor may do decides the push and merge rules."""
    files = ["_floor-rules.md", f"{role_file}.md"]
    files.append("_gitea.md" if floor.get("gitea") is True else "_gitlab.md" if floor.get("gitlab") is True else "_push-branches.md" if floor.get("push") == "branches" else "_no-push.md" if floor.get("push") is not True else "_floor-rules.md")
    if floor.get("merge") is not True:
        files.append("_no-merge.md")
    return list(dict.fromkeys(files))


def start_argv(floor, role, model, effort, prompt):
    """The hc command that starts one agent on the node, with the node's own guard settings."""
    name = f"{floor['id']}-{'manager' if role == 'MGR' else role.lower()}"  # the guard knows a manager by the -manager ending
    claude = ["sh", f"{node_factory(floor)}/gateway-env.sh", "claude", "--name", name, "--model", model, *(["--effort", effort] if effort else []),
              "--permission-mode", "auto", "--settings", f"{node_factory(floor)}/claude-hooks.json",
              "--strict-mcp-config", "--append-system-prompt", prompt]
    if role == "MGR" and floor.get("gitea") and floor.get("merge"):  # auto mode blocks a merge unless allowed, as start-floor.sh does here
        claude[-3:-3] = [a for cmd in ("tea pulls merge", "gt pulls merge", "gt pr merge") for a in ("--allowedTools", f"Bash(*{cmd}*)")]
    return ["run", "--bg", "--on", floor["machine"], "--cwd", floor.get("checkout") or "/", "--name", name,
            "--label", f"floor={floor['id']}", "--label", f"role={role.rstrip('0123456789')}", *claude]


def agent_argv(floor, role, local=FACTORY):
    """start_argv for one of the floor's roles, with the model and role texts it gets now."""
    files = {"BA": "business-analyst", "DEV": "dev", "QA": "qa", "UX": "ux-designer", "SEC": "security", "MGR": "manager"}
    models = json.loads((Path(local) / "models.json").read_text())
    key = "manager" if role == "MGR" else role.lower()
    roles = Path(local) / "roles"
    prompt = "\n".join((roles / f).read_text() for f in prompt_files(floor, files.get(role.rstrip("0123456789"), role.lower())))
    prompt = prompt.replace("__REPO__", node_factory(floor).rsplit("/", 1)[0])  # the building's folder on the node
    m = models.get(key) or models.get(key.rstrip("0123456789"), {"model": "sonnet"})
    return start_argv(floor, role, m["model"], m.get("effort", ""), prompt)


def mailbox_path(floor):
    return f"{node_factory(floor)}/state/{floor['id']}/to-building.txt"


def mailbox_argv(floor):
    """A terminal on the node named building-manager, so a node manager's `hc send building-manager ...` has someone to land on.
    It only appends each line to a file; relay() carries them here."""
    path = mailbox_path(floor)
    loop = f"while IFS= read -r l; do mkdir -p \"$(dirname {shlex.quote(path)})\"; printf '%s\\n' \"$l\" >> {shlex.quote(path)}; done"  # made per line: the node's state folder may be recreated
    return ["run", "--bg", "--on", floor["machine"], "--name", "building-manager", "--cwd", "/", "sh", "-c", loop]


def relay(floor, run, send, local=FACTORY):
    """Sends this machine's building manager the lines the node's mailbox took since last time; send(text) does the sending."""
    out = run(["exec", "--on", floor["machine"], "sh", "-c", f"cat {shlex.quote(mailbox_path(floor))} 2>/dev/null; true"])
    if out is None:
        return
    lines = [l for l in out.split("\n") if l.strip()]
    mark = Path(local) / "state" / floor["id"] / "relayed.n"
    try:
        done = int(mark.read_text())
    except (OSError, ValueError):
        done = 0
    if done > len(lines):
        done = 0  # the file was emptied
    for line in lines[done:]:
        send(f"[from {floor['id']}-manager on {floor['machine']}] {line}")
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text(str(len(lines)))


def edit_text(text, kind, a="", b=""):
    """A ticket's text with one front matter `field: value` set (kind "field", a=field, b=value) or a comment line added
    under `## Comments` (kind "comment", a=text). Self-contained: its source is what the node runs (edit_on_node)."""
    import re
    if kind == "field":
        head = re.match(r"---\n(.*?)\n---", text, re.S)
        if not head:
            raise ValueError("no front matter")
        block = head.group(1)
        if re.search(rf"^{a}:.*$", block, re.M):
            block = re.sub(rf"^{a}:.*$", f"{a}: {b}", block, flags=re.M)
        else:
            block += f"\n{a}: {b}"
        return f"---\n{block}\n---" + text[head.end():]
    line = "- " + " ".join(a.split())
    found = re.search(r"^## Comments[ \t]*$", text, re.M)
    if not found:
        return text.rstrip("\n") + f"\n\n## Comments\n{line}\n"
    nxt = re.search(r"^## ", text[found.end():], re.M)
    end = found.end() + nxt.start() if nxt else len(text)
    return text[:end].rstrip("\n") + f"\n{line}\n" + ("\n" + text[end:] if nxt else "")


def node_ticket_path(floor, local_file):
    """The node checkout's path of a ticket whose copy is local_file (under state/<floor>/mirror/), or None."""
    mirror = FACTORY / "state" / floor["id"] / "mirror"
    try:
        rel = Path(local_file).relative_to(mirror)
    except ValueError:
        return None
    return f"{(floor.get('checkout') or '').rstrip('/')}/{rel}"


def edit_on_node(floor, run, local_file, kind, a="", b=""):
    """Edits the ticket's file in the node checkout (no commit): "" when done, else why not. The copy is not touched here."""
    import inspect
    if floor.get("gitea") is True:
        return f"{floor['id']}'s tickets are Gitea issues: change them there"
    path = node_ticket_path(floor, local_file)
    if not path:
        return f"{local_file} is not a copy of a file on {floor['machine']}"
    script = (inspect.getsource(edit_text) + "import sys\np = sys.argv[1]\n"
              "t = open(p).read()\nopen(p, 'w').write(edit_text(t, *sys.argv[2:]))\nprint('ok')\n")
    out = run(["exec", "--on", floor["machine"], "sh", "-c", f"python3 -c {shlex.quote(script)} {shlex.quote(path)} {kind} {shlex.quote(a)} {shlex.quote(b)}"])
    return "" if out and out.strip().endswith("ok") else f"{floor['machine']} is unreachable or the file is missing there: nothing was changed"


VIA_TIMEOUT = 5  # FA-108: read-only calls (live, listing, state) give up after this; start/ready/add keep hc_runner's 60 s


def _ssh_timeouts(via):
    via = list(via)
    return [via[0], "-o", "ConnectTimeout=3", "-o", "BatchMode=yes", *via[1:]] if via[:1] == ["ssh"] else via


def hc_runner(via=(), timeout=60):
    def run(argv):
        try:
            done = subprocess.run([*_ssh_timeouts(via), HC if not via else "hc", *argv], capture_output=True, text=True, errors="replace",
                                  timeout=timeout)
            return done.stdout if done.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            return None
    return run


def listing_of(run):
    out = run(["ls", "--json"])
    try:
        return json.loads(out) if out else {}
    except ValueError:
        return {}


def main(argv):
    floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
    if argv[:1] == ["discover"] and len(argv) == 2:
        found = discover(listing_of(hc_runner(timeout=VIA_TIMEOUT)), argv[1], [f["id"] for f in floors])
        print(json.dumps(found, indent=2))
    elif argv[:1] == ["add"] and len(argv) >= 3:
        add(FACTORY, argv[1], argv[2], argv[3] if len(argv) > 3 else "")  # the set-up a local floor gets, in add()
    elif argv[:1] == ["ready"] and len(argv) == 2:
        floor = next(f for f in floors if f["id"] == argv[1])
        why = ready(floor, hc_runner(floor.get("via", ())))
        if why:
            sys.exit(why)
    elif argv[:1] == ["start"] and len(argv) >= 3:
        floor = next(f for f in floors if f["id"] == argv[1])
        run = hc_runner(floor.get("via", ()))
        why = ready(floor, run)
        if why:
            sys.exit(why)
        for role in argv[2:]:
            key = "manager" if role == "MGR" else role.lower()
            if '"state":"live"' in (run(["get", f"{floor['id']}-{key}", "--json"]) or ""):
                continue  # left as it is, as on a local floor
            run(agent_argv(floor, role))
    elif argv[:1] == ["live"] and len(argv) == 2:
        floor = next(f for f in floors if f["id"] == argv[1] and f.get("machine"))
        print(json.dumps(live(floor, hc_runner(floor.get("via", ()), VIA_TIMEOUT))))
    elif argv[:1] == ["ci"] and len(argv) == 2:  # FA-140: the pull requests' check state of one floor, asked now (the command that shows it)
        floor = next(f for f in floors if f["id"] == argv[1] and f.get("machine"))
        print(json.dumps(ci(floor, hc_runner(floor.get("via", ()), VIA_TIMEOUT))))
    elif argv == ["state"]:
        out = FACTORY / "state" / "remote"
        out.mkdir(parents=True, exist_ok=True)
        for f in [f for f in floors if f.get("machine")]:
            run = hc_runner(f.get("via", ()))
            quick = hc_runner(f.get("via", ()), VIA_TIMEOUT)  # FA-108: reads that feed the panel
            new = init_floor(FACTORY, f)  # a floors.json entry noticed here gets what add_floor.py gives a local one
            pull(f, run)  # first: what the human acts on (to-dos, questions) must not wait behind the slow reads or a timeout
            (out / f"{f['id']}.json").write_text(json.dumps(state(f, listing_of(quick), quick)))
            write_reason(FACTORY, f["id"], card_reason(f, quick, listing_of(quick), machines_of(hc_runner(timeout=VIA_TIMEOUT))))
            put(FACTORY / "state" / "ci-remote" / f"{f['id']}.json", json.dumps(ci(f, run)))
            if new and f.get("node_agents") is True and not ready(f, run):
                subprocess.run([sys.executable, "-I", __file__, "start", f["id"], *f.get("roles", ["BA"])], capture_output=True, timeout=300)
            if f.get("node_agents") is True:
                listing = listing_of(run)
                if not any(t.get("name") == "building-manager" and on(f["machine"], t["address"]) for t in listing.get("terminals", [])):
                    run(mailbox_argv(f))
                mine = next((t["address"] for t in listing_of(hc_runner()).get("terminals", [])
                             if t.get("name") == "building-manager" and "/" not in t["address"]), None)
                if mine:
                    relay(f, run, lambda text: hc_runner()(["send", mine, text]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
