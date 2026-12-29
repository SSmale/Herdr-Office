#!/usr/bin/env python3
"""Old state files move to an archive, never deleted (a script run by the timer, no tokens).

  ageoff.py plan <floor>              what would move and why; moves nothing
  ageoff.py run [<floor>]             move it; one line per file in state/<floor>/ageoff.log (no floor: every floor)
  ageoff.py restore <floor> <path>    move one file back (path as under the floor's state folder)

Files under state/<floor>/ and the floor's inbox older than the floor's `archive_days` (default 30), or named
*.done.*, go to state/archive/<floor>/<same path> (inbox files under .../inbox/). Handover, notes, json state and the log
stay. Agents never read the archive at start. Repository files are not moved: `plan` lists done tickets as candidates.
"""
import json
import shutil
import sys
import time
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
STATE = FACTORY / "state"
INBOX = FACTORY / "inbox"
DEFAULT_DAYS = 30
MOVABLE = (".md", ".txt", ".log", ".png", ".jpg", ".jpeg")
STAY = ("handover", "notes", "ageoff.log")


def stays(name):
    return name.startswith(STAY) or "notes" in name.split(".")[0]


def candidates(floor, days, state, inbox, now):
    """[(relative path, reason, source, destination)] for one floor."""
    out = []
    for base, prefix in ((state / floor, ""), (inbox / floor, "inbox/")):
        if not base.is_dir():
            continue
        for f in sorted(base.rglob("*")):
            if not f.is_file() or f.suffix not in MOVABLE or stays(f.name):
                continue
            rel = prefix + f.relative_to(base).as_posix()
            if ".done." in f.name:
                why = "marked done"
            elif now - f.stat().st_mtime > days * 86400:
                why = f"older than {days} days"
            else:
                continue
            out.append((rel, why, f, state / "archive" / floor / rel))
    return out


def plan(floor, days=DEFAULT_DAYS, state=STATE, inbox=INBOX, now=None):
    now = time.time() if now is None else now
    return [(r, w) for r, w, _, _ in candidates(floor, days, state, inbox, now)]


def run(floor, days=DEFAULT_DAYS, state=STATE, inbox=INBOX, now=None):
    now = time.time() if now is None else now
    moved, lines = [], []
    for rel, why, src, dst in candidates(floor, days, state, inbox, now):
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                raise OSError("already in the archive")
            shutil.move(str(src), str(dst))
            moved.append((rel, why))
            lines.append(f"moved {rel} ({why})")
        except OSError as error:
            lines.append(f"failed {rel}: {error}")
    if lines:
        (state / floor).mkdir(parents=True, exist_ok=True)
        with open(state / floor / "ageoff.log", "a") as log:
            log.write(time.strftime("%Y-%m-%d ", time.localtime(now)) + ("\n" + time.strftime("%Y-%m-%d ", time.localtime(now))).join(lines) + "\n")
    return moved


def restore(floor, path, state=STATE, inbox=INBOX, now=None):
    src = state / "archive" / floor / path
    if ".." in Path(path).parts or not src.is_file():
        raise OSError(f"not in the archive: {path}")
    if path.startswith("inbox/"):
        dst = inbox / floor / path[len("inbox/"):]
    else:
        dst = state / floor / path
    if dst.exists():
        raise OSError(f"already there: {dst.name}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dst))


def old_tickets(folder, days, now=None):
    """Done tickets older than the age: for the floor's BA to move to docs/archive/ in a normal commit."""
    now = time.time() if now is None else now
    return [f for f in sorted(Path(folder).glob("*.md"))
            if "status: done" in f.read_text(errors="replace")[:600] and now - f.stat().st_mtime > days * 86400]


def every_floor():
    cfg = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
    return [(f["id"], int(f.get("archive_days", DEFAULT_DAYS))) for f in cfg]


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if a[:1] == ["plan"] and len(a) == 2:
            days = dict(every_floor()).get(a[1], DEFAULT_DAYS)
            for rel, why in plan(a[1], days):
                print(f"{rel}: {why}")
            repo = Path(__file__).resolve().parents[1] / "docs" / "tickets"
            for t in old_tickets(repo, days) if repo.is_dir() else []:
                print(f"candidate for docs/archive/: {t.name}")
        elif a[:1] == ["run"]:
            for floor, days in ([(x, dict(every_floor()).get(x, DEFAULT_DAYS)) for x in a[1:2]] or every_floor()):
                run(floor, days)
        elif a[:1] == ["restore"] and len(a) == 3:
            restore(a[1], a[2])
        else:
            sys.exit(__doc__)
    except (OSError, ValueError, KeyError) as error:
        sys.exit(str(error))
