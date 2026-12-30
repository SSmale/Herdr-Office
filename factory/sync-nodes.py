#!/usr/bin/env python3
"""FA-184: brings a node floor in step with this building.

  sync-nodes.py <floor>           copies guard.py, permit.py, the hooks and the floor's budget to the node, then restarts
                                  its idle agents whose start flags differ from what they would get now
  sync-nodes.py <floor> --check   only says what differs
  sync-nodes.py --all             the timer's run: every floor whose node is a container

Everything is read through the floor's via. A floor with `container` is written as root with `docker exec` into that
container (approved by the human for containers only); any other node is written as its own user with `hc exec`.
"""
import base64
import json
import os
import re
import subprocess
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(FACTORY))  # -I leaves it out
import remote  # noqa: E402

QUIET = ("idle", "done")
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
        done = subprocess.run([os.environ.get("DOCKER") or "docker", *argv], capture_output=True, text=True, timeout=60)
        return done.stdout if done.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def budget_for(floor_id, mine, theirs):
    """The node's budget: the building's limits, paces and week with only this floor. `offline` is the node's own."""
    want = {k: v for k, v in mine.items() if k != "offline"}
    want["floors"] = {floor_id: mine["floors"][floor_id]}
    if "offline" in theirs:
        want["offline"] = theirs["offline"]
    return want


def parsed(text):
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else {}
    except ValueError:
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
    """Claude's start flags and their values, without the name and the role text."""
    if "claude" not in argv:
        return None
    out, key = {}, None
    for word in argv[argv.index("claude") + 1:]:
        if word.startswith("--"):
            key = word
            out[key] = []
        elif key:
            out[key].append(word)
    return {k: v for k, v in out.items() if k not in ("--name", "--append-system-prompt")}


def behind(floor, run, local):
    """[(address, name, state, role, flags that differ)] of the floor's running agents."""
    live = {t.get("name"): t["address"] for t in remote.listing_of(run).get("terminals", [])
            if remote.on(floor["machine"], t.get("address", ""))}
    found = []
    for role in floor.get("roles", ["BA"]):
        argv = remote.agent_argv(floor, role, local)
        name = argv[argv.index("--name") + 1]
        if name not in live:
            continue
        got = parsed(run(["get", live[name], "--json"]) or "")
        theirs, ours = flags(got.get("argv") or []), flags(argv[argv.index("sh"):])
        if theirs is None or theirs == ours:
            continue
        state = (got.get("status") or {}).get("state") or (got.get("labels") or {}).get("status") or "unknown"
        differ = sorted(k for k in set(theirs) | set(ours) if theirs.get(k) != ours.get(k))
        found.append((live[name], name, state, role, ", ".join(differ)))
    return found


def write(floor, run, docker, name, text):
    data = base64.b64encode(text.encode()).decode()
    argv = ["python3", "-I", "-c", WRITE, f"{remote.node_factory(floor)}/{name}", floor.get("node_user", "herdr"),
            *[data[i:i + CHUNK] for i in range(0, len(data), CHUNK)]]
    if floor.get("container"):
        out = docker(["exec", "-w", "/", "-u", "root", floor["container"], *argv])
    else:
        out = run(["exec", "--on", floor["machine"], *argv])
    return bool(out) and out.strip().endswith("ok")


def wrong_container(floor, run, docker):
    """Why root must not write into the floor's `container`, or "" when it is the node the floor's via reaches."""
    name = floor["container"]
    if not CONTAINER.fullmatch(str(name)):
        return f"{floor['id']}: {name!r} is not a container name: nothing was written"
    theirs = (run(["exec", "--on", floor["machine"], "hostname"]) or "").strip()
    inside = (docker(["exec", "-w", "/", "-u", "root", name, "hostname"]) or "").strip()
    if not theirs or theirs != inside:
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
    if check:
        lines += [f"{fid}: {name} on {floor['machine']} differs from this building's" for name, _ in files]
        if floor.get("node_agents") is True:
            lines += [f"{fid}: {name} was started with other flags than it would get now ({differ})"
                      for _, name, _, _, differ in behind(floor, run, local)]
        return lines
    failed = False
    if files and floor.get("container"):
        why = wrong_container(floor, run, docker)
        if why:
            files, failed = [], True
            lines.append(why)
    for name, text in files:
        if write(floor, run, docker, name, text):
            lines.append(f"{fid}: wrote {name} on {floor['machine']}")
        else:
            failed = True
            lines.append(f"{fid}: could not write {name} on {floor['machine']}")
    if floor.get("node_agents") is True:
        behind_now = behind(floor, run, local)
        why = remote.ready(floor, run, local) if behind_now else ""
        for address, name, state, role, differ in behind_now:
            if why:
                lines.append(f"{name} not restarted ({differ} differs): {why}")
            elif state not in QUIET:
                lines.append(f"{name} not restarted: it is {state} ({differ} differs)")
            elif run(["kill", address]) is None:
                failed = True
                lines.append(f"{fid}: could not stop {name}")
            elif run(["rm", address]) is None and run(["rm", address]) is None or run(remote.agent_argv(floor, role, local)) is None:
                failed = True
                lines.append(f"{fid}: stopped {name} but could not start it")
            else:
                lines.append(f"restarted {name} ({differ} differed)")
    if failed:
        lines.append(f"if Claude refuses or cannot do this, type: ! python3 -I factory/sync-nodes.py {fid}")
    return lines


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
    for floor in chosen:
        lines = sync(floor, remote.hc_runner(floor.get("via", ())), check=check)
        print("\n".join(lines) if lines else f"{floor['id']}: in step")
        if lines and argv == ["--all"]:
            remote.put(FACTORY / "state" / floor["id"] / "sync.txt", "\n".join(lines) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
