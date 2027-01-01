#!/usr/bin/env python3
"""The design sandbox (UX-135): a second Herdr window, apart from the live panel, showing sample floors.

  python3 factory/sandbox.py open [branch|folder]   open it, from a branch or a worktree folder (default: this folder)
  python3 factory/sandbox.py do <command> [args]    run `herdr-app do ...` in the sandbox only
  python3 factory/sandbox.py shot [file.png]        save a picture of the sandbox window
  python3 factory/sandbox.py status                 what the sandbox window shows
  python3 factory/sandbox.py close                  close it and delete its home; the live panel is untouched
  python3 factory/sandbox.py gate-home <pid>        a fresh home for one gate run (FA-154); cleans homes of dead runs

The sandbox is its own app home (HERDR_APP_HOME) with one mod, the panel of that branch, in demo mode: sample floors
only, no floors file, no state or inbox folder, no token (the app starts with a bare environment)."""
import json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, time

REPO = pathlib.Path(__file__).resolve().parent.parent
HOME = pathlib.Path(os.environ.get("HERDR_SANDBOX_HOME") or f"/tmp/herdr-sandbox-{os.getuid()}")  # short: a socket path has a size limit
KEEP_ENV = ("PATH", "HOME", "USER", "LOGNAME", "LANG", "TMPDIR", "DISPLAY", "SHELL")  # nothing else is passed: no token, no floor setting


def tree_of(ref):
    """The folder holding the panel for a folder or a branch name (a branch must be checked out in a worktree)."""
    here = pathlib.Path(ref).expanduser()
    if here.is_dir():
        found = here.resolve()
    else:
        out = subprocess.run(["git", "-C", str(REPO), "worktree", "list", "--porcelain"], capture_output=True, text=True).stdout
        found, cur = None, None
        for line in out.splitlines():
            if line.startswith("worktree "):
                cur = line[9:]
            elif line == f"branch refs/heads/{ref}":
                found = pathlib.Path(cur)
        if not found:
            raise SystemExit(f"sandbox: no folder or checked-out branch called {ref!r}")
    if not (found / "factory/mods/factory/main.js").is_file():
        raise SystemExit(f"sandbox: {found} has no factory/mods/factory/main.js")
    return found


def build(tree, home=HOME, report=False):
    """Write the sandbox's app home: the branch's panel as the only mod, its layout in demo mode, nothing of the live setup."""
    if home.exists():
        shutil.rmtree(home)
    (home / "mods").mkdir(parents=True)
    (home / "layouts").mkdir()
    (home / "mods/factory").symlink_to(tree / "factory/mods/factory")
    layout = json.loads((tree / "factory/examples/factory.json").read_text().replace("__REPO__", str(tree)))
    layout["children"][0]["content"]["props"].update({"demo": True, "sandbox": True})
    if report:  # the e2e tests: answers go to this file, not the clipboard (FA-203)
        layout["children"][0]["content"]["props"]["report"] = str(home / "report.jsonl")
    (home / "layouts/factory.json").write_text(json.dumps(layout))
    (home / "shared.json").write_text(json.dumps({"layout": "factory", "frame.welcomed": "finished"}))
    live = pathlib.Path.home() / ".config/herdr-app/update-notes.json"  # the app's "Updated to ..." toast shows once per version: a fresh home would show it over every picture
    if live.is_file():
        shutil.copy(live, home / "update-notes.json")
    return home


def env(home=HOME):
    clean = {k: os.environ[k] for k in KEEP_ENV if k in os.environ}
    clean["HERDR_APP_HOME"] = str(home)
    return clean


def app(*args, home=HOME):
    return subprocess.run(["herdr-app", *args], env=env(home), capture_output=True, text=True)


def running(home=HOME):
    try:
        pid = int((home / "pid").read_text())
        os.kill(pid, 0)
        return pid
    except (OSError, ValueError):
        return None


APP = pathlib.Path("/Applications/Herdr.app")


def launch_command(home=HOME, app=APP):
    """How the window starts without taking focus (FA-161): `open -g` (background) `-n` (a new instance beside the live one),
    with the sandbox home passed in. No bundle on this Mac: the binary on its own, with no activation either."""
    if app.is_dir():
        return ["open", "-g", "-n", "-a", str(app), "--env", f"HERDR_APP_HOME={home}", "--stdout", str(home / "app.log"), "--stderr", str(home / "app.log")]
    return ["herdr-app"]


def sandbox_pid(home=HOME):
    """`open` returns no child pid: the sandbox is the process holding its socket."""
    out = subprocess.run(["lsof", "-t", str(home / "herdr-app.sock")], capture_output=True, text=True).stdout.split()
    return int(out[0]) if out else None


def frontmost():
    """The app in front now, read only (`lsappinfo front` asks; it never activates anything). None when it cannot be read."""
    r = subprocess.run(["lsappinfo", "front"], capture_output=True, text=True)
    return (r.stdout.strip() or None) if r.returncode == 0 else None


def focus_check(ref, front=frontmost, opener=None, closer=None):
    """Open the sandbox and prove the app in front did not change (FA-161): 0 unchanged, 1 changed, 2 cannot tell."""
    before = front()
    if before is None:
        print("sandbox focus: cannot read the front app (lsappinfo)", file=sys.stderr)
        return 2
    code = (opener or open_sandbox)(ref)
    time.sleep(1)
    after = front()
    (closer or close)()
    if code:
        return code
    if after != before:
        print(f"sandbox focus: the front app changed ({before} -> {after})", file=sys.stderr)
        return 1
    print(f"sandbox focus: unchanged ({before})")
    return 0


def open_sandbox(ref, run=subprocess.Popen, report=False):
    if running():
        close()
    tree = tree_of(ref)
    build(tree, report=report)
    cmd = launch_command()
    proc = run(cmd, env=env(), stdout=open(HOME / "app.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
    if cmd[0] == "herdr-app":
        (HOME / "pid").write_text(str(proc.pid))
    for _ in range(40):
        time.sleep(0.5)
        if app("status").returncode == 0:
            pid = (HOME / "pid").exists() or sandbox_pid()
            if pid is None:
                continue
            if pid is not True:
                (HOME / "pid").write_text(str(pid))
            print(f"sandbox open from {tree}; drive it with: python3 factory/sandbox.py do factory.building")
            return 0
    print(f"sandbox: the window did not answer; see {HOME}/app.log", file=sys.stderr)
    return 1


def gate_home(owner, parent="/tmp"):
    """A home of its own for one gate run owned by process `owner` (FA-154), so two runs never share one.
    Homes of runs whose owner is gone (a killed run) are removed first, with the window left in them."""
    parent = pathlib.Path(parent)
    for old in parent.glob("hsg*-*"):
        m = re.fullmatch(r"hsg(\d+)-\w+", old.name)
        if not m or not old.is_dir() or alive(int(m.group(1))):
            continue
        if running(old):
            os.kill(running(old), signal.SIGTERM)
        shutil.rmtree(old, ignore_errors=True)
    return pathlib.Path(tempfile.mkdtemp(prefix=f"hsg{int(owner)}-", dir=parent))  # short: a socket path has a size limit


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def close():
    pid = running()
    if pid:
        os.kill(pid, signal.SIGTERM)
    shutil.rmtree(HOME, ignore_errors=True)
    print("sandbox closed")
    return 0


def main(argv):
    cmd, rest = (argv[0] if argv else "open"), argv[1:]
    if cmd == "open":
        return open_sandbox(rest[0] if rest else str(REPO))
    if cmd == "close":
        return close()
    if cmd == "focus-check":
        return focus_check(rest[0] if rest else str(REPO))
    if cmd == "gate-home" and rest and rest[0].isdigit():
        print(gate_home(rest[0]))
        return 0
    if cmd in ("do", "shot", "status", "ls") and not running():
        print("sandbox: not open; run `python3 factory/sandbox.py open` first", file=sys.stderr)
        return 1
    if cmd in ("do", "shot", "status", "ls"):
        r = app(cmd, *rest)
        print(r.stdout + r.stderr, end="")
        return r.returncode
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
