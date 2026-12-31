#!/usr/bin/env python3
"""FA-184: brings a node floor in step with this building.

  sync-nodes.py <floor>           copies guard.py, permit.py, the hooks and the floor's budget to the node, then restarts
                                  its idle agents whose start flags differ from what start-floor.sh gives now
  sync-nodes.py <floor> --check   only says what differs
  sync-nodes.py --all             the timer's run: every floor whose node is a container

Everything is read through the floor's via. Writing is done as root with `docker exec` into the floor's `container`, which
the human approved for containers only: a floor with none recorded is compared and reported, never changed.
"""
import base64
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(FACTORY))  # -I leaves it out
import remote  # noqa: E402

QUIET = ("idle", "done")
SHARED_BUDGET = ("paces", "week", "opus_daily_tokens", "opus_five_hour_max")
CHUNK = 60000  # one argument of a Linux command holds at most 128 KiB
CONTAINER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")

# Runs on the node. It may run as root in folders the node's own user can change, so no link is followed, and the file is
# made new and renamed into place: a half-written guard.py would let every command through.
WRITE = """
import base64, os, pwd, secrets, stat, sys
path, owner, *chunks = sys.argv[1:]
*folders, name = path.strip("/").split("/")
root = os.geteuid() == 0
user = pwd.getpwnam(owner) if root else None
here = os.open("/", os.O_RDONLY)
for folder in folders:
    made = False
    try:
        os.mkdir(folder, 0o755, dir_fd=here)
        made = True
    except FileExistsError:
        pass
    here = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=here)
    if made and root:
        os.fchown(here, user.pw_uid, user.pw_gid)
mode = 0o644
try:
    found = os.stat(name, dir_fd=here, follow_symlinks=False)
    if stat.S_ISREG(found.st_mode):
        mode = stat.S_IMODE(found.st_mode) & 0o777
    if not root and not os.access(name, os.W_OK, dir_fd=here):
        sys.exit("not writable")
except FileNotFoundError:
    pass
temp = "." + name + "." + secrets.token_hex(8)
out = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=here)
try:
    with os.fdopen(out, "wb", closefd=False) as f:
        f.write(base64.b64decode("".join(chunks)))
    if root:
        os.fchown(out, user.pw_uid, user.pw_gid)
    os.fchmod(out, mode)
    os.rename(temp, name, src_dir_fd=here, dst_dir_fd=here)
except BaseException:
    os.unlink(temp, dir_fd=here)
    raise
print("ok")
"""


def docker_runner(argv):
    try:
        done = subprocess.run([os.environ.get("DOCKER") or "docker", *argv], capture_output=True, text=True, errors="replace", timeout=60)
        return done.stdout if done.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def budget_for(floor_id, mine, theirs):
    """The node's budget: the building's limits, paces and week with only this floor. `offline` is the node's own.
    Only the keys named here are copied: any other may hold another floor's id."""
    want = {k: mine[k] for k in SHARED_BUDGET if k in mine}
    want["floors"] = {floor_id: mine["floors"][floor_id]}
    if "backups" in mine:
        want["backups"] = [name for name in mine["backups"] if name == floor_id]
    if isinstance(theirs.get("offline"), bool):
        want["offline"] = theirs["offline"]
    return want


def parsed(text):
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else {}
    except (ValueError, RecursionError):
        return {}


def stale(floor, run, local):
    """([(name, text it should have)], [what cannot be compared]); None when the node cannot be asked."""
    base = remote.node_factory(floor)
    hooks = (local / "examples" / "claude-hooks.json").read_text()
    want = {"guard.py": (local / "guard.py").read_text(), "permit.py": (local / "permit.py").read_text(),
            "claude-hooks.json": hooks.replace("__REPO__/factory", base).replace("__REPO__", base.rsplit("/", 1)[0])}
    found, notes = [], []
    for name, text in want.items():
        theirs = remote.node_read(floor, run, f"{base}/{name}")
        if theirs is None:
            return None
        if theirs != text:
            found.append((name, text))
    mine = parsed((local / "my" / "budget.json").read_text())
    theirs = remote.node_read(floor, run, f"{base}/my/budget.json")
    if theirs is None:
        return None
    if floor["id"] not in mine.get("floors", {}):
        notes.append(f"{floor['id']}: no entry in this building's budget, so the node's is left as it is")
    else:
        budget = budget_for(floor["id"], mine, parsed(theirs))
        if parsed(theirs) != budget:
            found.append(("my/budget.json", json.dumps(budget, indent=2) + "\n"))
    return found, notes


def flags(argv):
    """(what wraps claude, {flag: its values}) of a start command, without the role text; None when it is not claude."""
    if "claude" not in argv:
        return None
    # start-floor.sh --work ends the command with a first task, which would otherwise count as a value of the last flag
    if argv[-3:-2] in (["--disallowedTools"], ["--remote-control"]) and not argv[-1].startswith("--"):
        argv = argv[:-1]
    at, out, key = argv.index("claude"), {}, None
    for word in argv[at + 1:]:
        if word.startswith("--"):
            key = word
            out.setdefault(key, [])
        elif key:
            out[key].append(word)
    out.pop("--append-system-prompt", None)
    return argv[:at], out


def differing(theirs, ours):
    (wrap, a), (our_wrap, b) = theirs, ours
    return (["wrappers"] if wrap != our_wrap else []) + sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def weaker(theirs, ours):
    """What the new command would no longer restrict."""
    (wrap, a), (our_wrap, b) = theirs, ours
    scripts = lambda words: {w.rsplit("/", 1)[-1] for w in words if w.endswith(".sh")}
    lost = sorted(scripts(wrap) - scripts(our_wrap))
    lost += sorted(set(a.get("--disallowedTools", [])) - set(b.get("--disallowedTools", [])))
    lost += [k for k in ("--strict-mcp-config", "--settings") if k in a and k not in b]
    if "--dangerously-skip-permissions" in b and "--dangerously-skip-permissions" not in a:
        lost.append("permission checks")
    if a.get("--permission-mode") != b.get("--permission-mode") and b.get("--permission-mode") != ["auto"]:
        lost.append("--permission-mode")
    return lost


def start_floor(floor, run, local, option):
    """Runs this building's start-floor.sh on the node, over the node's own settings, without writing it there."""
    path = f"{remote.node_factory(floor)}/start-floor.sh"
    return run(["exec", "--on", floor["machine"], "sh", "-c", (local / "start-floor.sh").read_text(), path, floor["id"], option])


def live_agents(floor, run):
    """{name: address} of the floor's running terminals; None when the node cannot be asked."""
    out = run(["ls", "--json"])
    if out is None:
        return None
    return {t.get("name"): t.get("address", "") for t in parsed(out).get("terminals", [])
            if remote.on(floor["machine"], t.get("address", "")) and str(t.get("name")).startswith(floor["id"] + "-")}


def agent(run, address):
    """(start command's parts or None, state) of a running agent, read now."""
    got = parsed(run(["get", address, "--json"]) or "")
    state = (got.get("status") or {}).get("state") or (got.get("labels") or {}).get("status") or "unknown"
    return flags(got.get("argv") or []), state


def behind(floor, run, local):
    """[(address, name, state, differing, weaker)] of the running agents, and why they could not be compared."""
    running = {name: (address, *agent(run, address)) for name, address in (live_agents(floor, run) or {}).items()}
    running = {name: found for name, found in running.items() if found[1]}
    if not running:
        return [], ""
    out = start_floor(floor, run, local, "--print")
    if out is None:
        return [], f"{floor['id']}: start-floor.sh could not say on {floor['machine']} what its agents would get"
    found = []
    for line in out.splitlines():
        if not line.startswith("["):
            continue
        name, argv = json.loads(line)
        if name not in running:
            continue
        address, theirs, state = running[name]
        ours = flags(argv)
        if ours and theirs != ours:
            found.append((address, name, state, differing(theirs, ours), weaker(theirs, ours)))
    return found, ""


def start(floor, run, local, name, stopped):
    """Starts one agent and forgets it was stopped, if it is then running."""
    if start_floor(floor, run, local, "--only=" + name[len(floor["id"]) + 1:]) is None or name not in (live_agents(floor, run) or {}):
        return False
    stopped.remove(name)
    return True


class Stopped:
    """The agents a restart has stopped and not yet started, kept on disk so a run that is cut off is finished by the next."""

    def __init__(self, floor, local):
        self.path = local / "state" / floor["id"] / "sync-restart.json"
        try:
            self.names = [n for n in json.loads(self.path.read_text()) if isinstance(n, str)]
        except (OSError, ValueError):
            self.names = []

    def add(self, name):
        self.names.append(name)
        remote.put(self.path, json.dumps(self.names))

    def remove(self, name):
        self.names = [n for n in self.names if n != name]
        remote.put(self.path, json.dumps(self.names))


def recover(floor, run, local, stopped):
    lines = []
    for name in list(stopped.names):
        live = live_agents(floor, run)
        if live is None:
            break
        if name in live:
            stopped.remove(name)
            continue
        why = remote.ready(floor, run, local)
        run(["rm", name])
        if not why and start(floor, run, local, name, stopped):
            lines.append(f"started {name}, which an earlier restart had stopped")
        else:
            lines.append(f"{floor['id']}: could not start {name}, stopped by an earlier restart{': ' + why if why else ''}")
    return lines


def write(floor, docker, name, text):
    data = base64.b64encode(text.encode()).decode()
    out = docker(["exec", "-w", "/", "-u", "root", floor["container"], "python3", "-I", "-c", WRITE,
                  f"{remote.node_factory(floor)}/{name}", floor.get("node_user", "herdr"),
                  *[data[i:i + CHUNK] for i in range(0, len(data), CHUNK)]])
    return bool(out) and out.strip().endswith("ok")


def wrong_container(floor, run, docker):
    """Why root must not write into the floor's `container`, or "" when it shows a nonce just written through the floor's via.
    A hostname is no proof: it is the same in every copy of a compose stack."""
    name = floor["container"]
    if not CONTAINER.fullmatch(str(name)):
        return f"{floor['id']}: {name!r} is not a container name: nothing was written"
    nonce = secrets.token_hex(16)
    path = f"/tmp/herdr-sync-{nonce}"
    run(["exec", "--on", floor["machine"], "sh", "-c", 'printf %s "$1" > "$2"', "sh", nonce, path])
    seen = docker(["exec", "-w", "/", "-u", "root", name, "cat", path])
    run(["exec", "--on", floor["machine"], "rm", "-f", path])
    if seen != nonce:
        return f"{floor['id']}: container {name} is not {floor['machine']} (or is not running): nothing was written"
    return ""


def sync(floor, run, local=FACTORY, docker=docker_runner, check=False):
    """What differs (check), else what was done and what could not be; [] when the node is in step."""
    fid = floor["id"]
    if not floor.get("machine"):
        return [f"{fid} is not a machine floor"]
    if remote.is_windows(floor):
        return [f"{fid}: a Windows node is not synced (docs/windows-node.md)"]
    local = Path(local)
    compared = stale(floor, run, local)
    if compared is None:
        return [f"{fid}: {floor['machine']} could not be asked: nothing was changed"]
    files, lines = compared
    stopped = Stopped(floor, local)
    agents = floor.get("node_agents") is True
    if check or not floor.get("container"):
        lines += [f"{fid}: {name} on {floor['machine']} differs from this building's" for name, _ in files]
        if agents:
            found, why = behind(floor, run, local)
            lines += [why] if why else []
            lines += [f"{fid}: {name} was started with other flags than it would get now ({', '.join(differ)})"
                      for _, name, _, differ, _ in found]
            lines += [f"{fid}: {name} is stopped by an unfinished restart" for name in stopped.names]
        if lines and not floor.get("container"):
            lines.append(f"{fid}: no container recorded, so nothing is written or restarted")
        return lines
    failed = False
    if files:
        why = wrong_container(floor, run, docker)
        if why:
            files, failed = [], True
            lines.append(why)
    for name, text in files:
        if write(floor, docker, name, text):
            lines.append(f"{fid}: wrote {name} on {floor['machine']}")
        else:
            failed = True
            lines.append(f"{fid}: could not write {name} on {floor['machine']}")
    if agents:
        lines += recover(floor, run, local, stopped)
        found, why = behind(floor, run, local)
        lines += [why] if why else []
        why = remote.ready(floor, run, local) if found else ""
        for address, name, _, differ, lost in found:
            differ = ", ".join(differ)
            if why:
                lines.append(f"{name} not restarted ({differ} differs): {why}")
                continue
            if lost:
                lines.append(f"{name} not restarted: it would be less restricted than now ({', '.join(lost)})")
                continue
            state = agent(run, address)[1]
            if state not in QUIET:
                lines.append(f"{name} not restarted: it is {state} ({differ} differs)")
                continue
            stopped.add(name)
            if run(["kill", address]) is None:  # it may still have stopped: it stays on the list for the next run to see
                failed = True
                lines.append(f"{fid}: could not stop {name}")
                continue
            if run(["rm", address]) is None:
                run(["rm", address])
            if start(floor, run, local, name, stopped):
                lines.append(f"restarted {name} ({differ} differed)")
            else:
                failed = True
                lines.append(f"{fid}: could not start {name} again after stopping it; the next run tries again")
    if failed:
        lines.append(f"if Claude refuses or cannot do this, type: ! python3 -I factory/sync-nodes.py {fid}")
    return lines


def each(floors, check, runner=None):
    """{floor id: lines}. One floor's trouble, whatever its node sends back, never stops the next."""
    runner = runner or (lambda floor, timeout: remote.hc_runner(floor.get("via", ()), timeout))
    out = {}
    for floor in floors:
        fid = floor["id"]
        try:
            if floor.get("machine") and not remote.is_windows(floor) and \
                    runner(floor, remote.VIA_TIMEOUT)(["exec", "--on", floor["machine"], "true"]) is None:
                out[fid] = [f"{fid}: {floor['machine']} could not be asked: nothing was changed"]
            else:
                out[fid] = sync(floor, runner(floor, 60), check=check)
        except Exception as error:
            out[fid] = [f"{fid}: could not be synced: {type(error).__name__}: {error}"[:200]]
    return out


def timed(floors):
    """The floors the timer syncs: the human's OK covers node containers only."""
    return [f for f in floors if f.get("machine") and f.get("container") and f.get("node_agents") is True]


def main(argv):
    floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
    check = "--check" in argv
    names = [a for a in argv if not a.startswith("--")]
    if argv == ["--all"]:
        chosen = timed(floors)
    elif len(names) == 1 and set(argv) <= {names[0], "--check"}:
        chosen = [f for f in floors if f["id"] == names[0]]
    else:
        chosen = []
    if not chosen and argv != ["--all"]:
        sys.exit(__doc__)
    for fid, lines in each(chosen, check).items():
        print("\n".join(lines) if lines else f"{fid}: in step")
        if lines and argv == ["--all"]:
            remote.put(FACTORY / "state" / fid / "sync.txt", "\n".join(lines) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
