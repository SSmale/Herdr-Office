#!/usr/bin/env python3
"""Keeps this instance on the released version of `upstream`, in three visible steps: check, tell, apply.

    update.py              what the timer runs every ten minutes: acts on the mode in factory/my/auto-update
    update.py check        fetch now (the panel's "Check for updates"); prints what is available
    update.py apply        apply the available update (the panel's "Update now"): the human's click
    update.py later        skip the offered version; the next one is offered again
    update.py undo         go back to the commit before the last update

The mode is the first word of factory/my/auto-update: `off` (default, also without the file), `notify` (check and
tell only), `ask` (check and tell; apply on the human's click), `auto` (apply when safe). An empty file means `ask`.
Nothing happens without a git remote named `upstream`. Changes to guard.py, permit.py, hooks, permissions or budget
ceilings in the incoming diff are listed and are applied only on a click, in every mode.

Apply, in this order, undone on any failure and reported in the history (floor `building`): clean tree only; merge
into a scratch branch; run the gate there; only then move your branch; run setup.sh. Then the panel restarts once and
each agent that started before the update restarts once it is idle (working or waiting ones are left, asked again).
State: factory/state/update.json.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves it out
import history  # noqa: E402

FACTORY = Path(__file__).resolve().parent
ROOT = FACTORY.parent
HC = os.path.expanduser("~/.local/bin/hc")
QUIET = ("idle", "done")
MODES = ("off", "notify", "ask", "auto")
EVERY_HOURS = 24
SCRATCH = "update-scratch"
# what needs the human's OK to change (CLAUDE.md): rules, hooks, permissions, budget ceilings
GUARDED = ("factory/guard.py", "factory/permit.py", "factory/examples/claude-hooks.json",
           "factory/examples/front-desk-hooks.json", "factory/examples/budget.json", "factory/claude-hooks.json",
           "factory/front-desk-hooks.json", "factory/settings", "factory/budget.py", "factory/hooks")


def mode(factory=FACTORY):
    """off | notify | ask | auto. No file or an unknown word is off; an empty file is ask."""
    try:
        text = (factory / "my" / "auto-update").read_text().split()
    except OSError:
        return "off"
    if not text:
        return "ask"
    return text[0].lower() if text[0].lower() in MODES else "off"


def due(state, now, every_hours=EVERY_HOURS):
    return now - state.get("checked", 0) >= every_hours * 3600


def vkey(version):
    try:
        return tuple(int(p) for p in version.lstrip("v").split("."))
    except ValueError:
        return ()


def changelog_between(text, current, latest):
    """The changelog sections newer than `current` up to `latest`, as one text."""
    out, keep = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            version = line[3:].split()[0] if line[3:].split() else ""
            keep = bool(vkey(version)) and vkey(current) < vkey(version) <= vkey(latest)
        if keep:
            out.append(line)
    return "\n".join(out).strip()


def guarded(files):
    """The changed files that need the human's OK."""
    return sorted(f for f in files if any(f == g or f.startswith(g.rstrip("/") + "/") for g in GUARDED))


def stale(agents, since):
    """Names of agents that started before `since` and are idle: safe to restart now. agents: name -> (created, state)."""
    return sorted(n for n, (created, st) in agents.items() if created < since and st in QUIET)


def floor_of(name, floors):
    for f in floors:
        if name.startswith(f + "-"):
            return f
    return None


def git(*args, root=None):
    return subprocess.run(["git", "-C", str(root or ROOT), *args], capture_output=True, text=True)


def read_state(path=None):
    try:
        return json.loads((path or FACTORY / "state" / "update.json").read_text())
    except (OSError, ValueError):
        return {}


def write_state(state, path=None):
    path = path or FACTORY / "state" / "update.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state))


def has_upstream(root=None):
    return "upstream" in git("remote", root=root).stdout.split()


def check(root=None, state=None):
    """Fetches `upstream` and returns the state with `available` set (or removed). A failed fetch changes nothing."""
    state = dict(state or {})
    if not has_upstream(root) or git("fetch", "upstream", root=root).returncode:
        return state
    state["checked"] = time.time()
    if not git("log", "--oneline", "HEAD..upstream/main", root=root).stdout.strip():
        state.pop("available", None)
        return state
    current = (Path(root or ROOT) / "VERSION").read_text().strip() if (Path(root or ROOT) / "VERSION").exists() else "0"
    latest = git("show", "upstream/main:VERSION", root=root).stdout.strip() or git("rev-parse", "--short", "upstream/main", root=root).stdout.strip()
    files = git("diff", "--name-only", "HEAD...upstream/main", root=root).stdout.split()
    log = git("show", "upstream/main:CHANGELOG.md", root=root).stdout
    state["available"] = {"version": latest, "from": current, "changelog": changelog_between(log, current, latest),
                          "guard": guarded(files)}
    return state


def clean(root=None):
    return not git("status", "--porcelain", root=root).stdout.strip()


def gate(root=None):
    path = "".join(f"{p}:" for p in sorted(Path.home().glob(".nvm/versions/node/*/bin"))[-1:])
    return subprocess.run(["sh", str(FACTORY / "check.sh")], capture_output=True, text=True, cwd=root or ROOT,
                          env={**os.environ, "PATH": path + os.environ.get("PATH", "")}).returncode == 0


def setup(root=None):
    subprocess.run(["sh", str(FACTORY / "setup.sh")], capture_output=True, cwd=root or ROOT)


def apply(state, root=None, run_gate=gate, run_setup=setup):
    """Applies the available update. Returns (state, message); a message not starting with 'updated' means nothing changed."""
    avail = state.get("available")
    if not avail:
        return state, "nothing to apply"
    if not clean(root):
        return state, "the working tree has changes"
    branch = git("rev-parse", "--abbrev-ref", "HEAD", root=root).stdout.strip()
    head = git("rev-parse", "HEAD", root=root).stdout.strip()
    version = avail["version"]
    git("branch", "-D", SCRATCH, root=root)
    if git("checkout", "-q", "-b", SCRATCH, root=root).returncode:
        return state, "could not make a scratch branch"

    def back(reason):
        git("merge", "--abort", root=root)
        git("checkout", "-q", "-f", branch, root=root)
        git("branch", "-D", SCRATCH, root=root)
        return state, reason

    if git("merge", "--no-edit", "upstream/main", root=root).returncode:
        return back(f"merge of {version} conflicts")
    if not run_gate(root):
        return back(f"the gate failed after merging {version}; undone")
    git("checkout", "-q", branch, root=root)
    if git("merge", "--ff-only", SCRATCH, root=root).returncode:
        return back(f"could not move {branch} to {version}")
    git("branch", "-D", SCRATCH, root=root)
    run_setup(root)
    state = {**state, "previous": head, "updated": time.time(), "panel": True, "restart_from": time.time()}
    state.pop("available", None)
    return state, f"updated to {version}"


def undo(state, root=None, run_setup=setup):
    previous = state.get("previous")
    if not previous:
        return state, "nothing to undo"
    if not clean(root):
        return state, "the working tree has changes"
    if git("reset", "--hard", previous, root=root).returncode:
        return state, "could not go back"
    run_setup(root)
    state = {k: v for k, v in state.items() if k not in ("previous", "available")}
    state.update({"panel": True, "restart_from": time.time()})
    return state, f"went back to {previous[:8]}"


def skip(state):
    avail = state.get("available")
    if avail:
        state = {**state, "skipped": avail["version"]}
    return state


def offered(state):
    """The update the banner shows: available and not skipped (a newer version than the skipped one is offered)."""
    avail = state.get("available")
    if not avail:
        return None
    skipped = state.get("skipped")
    if skipped and vkey(avail["version"]) <= vkey(skipped):
        return None
    return avail


def may_auto(avail, waiting):
    """`auto` applies only when no guarded file is touched and nothing waits for the human."""
    return bool(avail) and not avail.get("guard") and not waiting


def waiting_for_human():
    try:
        import notify_human
        return sum(notify_human.waiting().values()) > 0 or open_todos()
    except (OSError, ImportError):
        return True  # cannot tell: not safe


def open_todos():
    for path in (FACTORY / "state").glob("*/todos.md"):
        if any(line.startswith("- [ ]") for line in path.read_text().splitlines()):
            return True
    return False


def agents(floors):
    got = subprocess.run([HC, "ls", "--json"], capture_output=True, text=True)
    out = {}
    for t in json.loads(got.stdout or "{}").get("terminals", []):
        name = t.get("name") if isinstance(t, dict) else None
        if not name or not (floor_of(name, floors) or name in ("building-manager", "building-care")):
            continue
        info = subprocess.run([HC, "get", name, "--json"], capture_output=True, text=True)
        try:
            info = json.loads(info.stdout)
        except ValueError:
            continue
        out[name] = (info.get("created_ms", 0) / 1000, (info.get("status") or {}).get("state") or "idle")
    return out


def restart(names, floors):
    done = set()
    for name in names:
        floor = floor_of(name, floors)
        if floor:
            if floor not in done:
                subprocess.run(["sh", str(FACTORY / "restart-floor.sh"), floor], capture_output=True)
                done.add(floor)
        else:  # detaches, so restarting the manager that runs this is safe
            subprocess.run(["sh", str(FACTORY / "restart-agent.sh"), name], capture_output=True)


def restarts(state):
    """After an update or undo: the panel once, then idle agents that started before it. Returns the state."""
    if state.get("panel"):
        subprocess.run(["herdr-app", "do", "app.restart"], capture_output=True)
        state["panel"] = False
    since = state.get("restart_from")
    if since:
        floors = [f["id"] for f in json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]]
        found = agents(floors)
        late = stale(found, since)
        restart(late, floors)
        if late:
            history.add("building", "update", "fix", "restarted after the update: " + ", ".join(late))
        if not [n for n, (c, _) in found.items() if c < since]:
            state.pop("restart_from", None)
    return state


def report(message):
    kind = "fix" if message.startswith(("updated", "went back")) else "problem"
    history.add("building", "update", kind, message)


def main(argv):
    word = argv[0] if argv else ""
    state = read_state()
    if word in ("check", "apply", "later", "undo"):  # a click: works in every mode but needs an upstream
        if word == "check":
            state = check(state=state)
            avail = offered(state)
            print(f"{avail['version']} is available" if avail else "up to date")
        elif word == "apply":
            state, msg = apply(state)
            report(msg)
            print(msg)
        elif word == "later":
            state = skip(state)
        else:
            state, msg = undo(state)
            report(msg)
            print(msg)
        write_state(state)
        if word in ("apply", "undo"):
            write_state(restarts(read_state()))
        return
    current = mode()
    if current == "off":
        return
    if due(state, time.time()):
        state = check(state=state)
        write_state(state)
    avail = offered(state)
    if current == "auto" and may_auto(avail, waiting_for_human()):
        state, msg = apply(state)
        report(msg)
        if not msg.startswith("updated"):
            state["checked"] = time.time() - EVERY_HOURS * 3600 + 6 * 3600  # try again in six hours
        write_state(state)
    if state.get("restart_from") or state.get("panel"):
        if current == "auto" and waiting_for_human():
            return  # never while something waits for the human
        write_state(restarts(read_state()))


if __name__ == "__main__":
    main(sys.argv[1:])
