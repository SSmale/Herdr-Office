#!/usr/bin/env python3
"""The store room's filing cabinets (UX-158): subjects that are not repositories, each a folder with its own memory.

  cabinets.py list              every cabinet and the Archive, as JSON (read-only, no tokens)
  cabinets.py new <name>        makes factory/my/cabinets/<slug>/ with a memory.md (the only thing that writes)
  cabinets.py start <name>      starts one agent in that folder; a shut cabinet runs nothing
  cabinets.py state             per cabinet: is its agent running (JSON; reads `hc ls --json`, starts nothing)
  cabinets.py stop <name>       ends that one cabinet's agent (the folder, notes and memory stay)

A cabinet folder holds notes (any .md or .txt file), memory.md and transcript.md (the chat, kept by its agent).
factory/my/ is personal and never committed. The UX-149 archive (archive.py) shows as one cabinet labelled Archive.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(FACTORY))  # the panel runs `python3 -I`, which leaves the script's folder off the path
import archive  # noqa: E402
TEXT = (".md", ".txt")
MEMORY = "memory.md"
TRANSCRIPT = "transcript.md"
ROLE = ("You look after one filing cabinet: a subject that is not a code project. This folder is the cabinet. "
        "Keep what is worth remembering in memory.md, keep notes as files here, and append the conversation's "
        "substance to transcript.md as you go. Read memory.md first.")


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not s:
        raise ValueError("Give the cabinet a name")
    return s


def _read(p):
    try:
        return p.read_text(errors="replace")
    except OSError:
        return ""


def make(root, name):
    """Returns the new cabinet's id, or raises ValueError."""
    cid = slug(name)
    folder = root / "cabinets" / cid
    if folder.exists() or cid == "archive":
        raise ValueError(f"There is already a cabinet called {cid}")
    folder.mkdir(parents=True)
    (folder / MEMORY).write_text(f"# {name.strip()}\n\nWhat is worth remembering about this subject.\n")
    return cid


def listing(root, state=None):
    items = []
    for d in sorted((root / "cabinets").glob("*")) if (root / "cabinets").is_dir() else []:
        if not d.is_dir():
            continue
        notes = [{"name": f.name, "text": _read(f)} for f in sorted(d.iterdir())
                 if f.is_file() and f.suffix in TEXT and f.name not in (MEMORY, TRANSCRIPT)]
        items.append({"id": d.name, "label": d.name, "notes": notes, "memory": _read(d / MEMORY),
                      "transcript": _read(d / TRANSCRIPT), "archive": False})
    old = archive.show(state) if state else archive.show()
    items.append({"id": "archive", "label": "Archive", "archive": True, "memory": "Old reports and messages of closed floors.",
                  "transcript": "", "notes": [{"name": f"{o['floor']} {o['when']}", "text": o["text"]} for o in old]})
    return items


def start_argv(root, cid, hc="hc"):
    """The command that starts the cabinet's one agent (not run here, so a test can read it)."""
    folder = root / "cabinets" / slug(cid)
    if not folder.is_dir():
        raise ValueError(f"No cabinet called {cid}")
    return [hc, "run", "--bg", "--no-parent", "--name", f"cabinet-{folder.name}", "--cwd", str(folder),
            "claude", "--name", f"cabinet-{folder.name}", "--model", "sonnet", "--permission-mode", "auto",
            "--settings", str(FACTORY / "claude-hooks.json"), "--append-system-prompt", ROLE]


def _hc_ls(argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=15, check=True).stdout


def state(root, runner=None, hc="hc"):
    """{cabinet id: {running, address, why}} from `hc ls --json`; unreadable is "not running" with the reason, never a throw."""
    ids = [d.name for d in sorted((root / "cabinets").glob("*")) if d.is_dir()] if (root / "cabinets").is_dir() else []
    why, terms = "", []
    try:
        terms = json.loads((runner or _hc_ls)([hc, "ls", "--json"])).get("terminals", [])
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError) as e:
        why = f"Could not tell whether the agents run: {str(e).splitlines()[0] if str(e) else type(e).__name__}"[:160]
    out = {}
    for cid in ids:
        t = next((t for t in terms if t.get("name") == f"cabinet-{cid}" and t.get("state") == "live"), None)
        out[cid] = {"running": bool(t), "address": t["address"] if t else "", "why": why}
    return out


def stop_argv(root, cid, hc="hc"):
    """The command that ends that one cabinet's agent (not run here); it names no other terminal."""
    if slug(cid) == "archive" or not (root / "cabinets" / slug(cid)).is_dir():
        raise ValueError(f"No cabinet called {cid}")
    return [hc, "kill", f"cabinet-{slug(cid)}"]


if __name__ == "__main__":
    root = FACTORY / "my"
    a = sys.argv[1:]
    try:
        if a == ["list"]:
            print(json.dumps(listing(root)))
        elif len(a) == 2 and a[0] == "new":
            print(make(root, a[1]))
        elif len(a) == 2 and a[0] == "start":
            subprocess.run(start_argv(root, a[1], str(Path.home() / ".local/bin/hc")), check=True)
            print("started")
        elif a == ["state"]:
            print(json.dumps(state(root, hc=str(Path.home() / ".local/bin/hc"))))
        elif len(a) == 2 and a[0] == "stop":
            subprocess.run(stop_argv(root, a[1], str(Path.home() / ".local/bin/hc")), check=True)
            print("stopped")
        else:
            sys.exit(__doc__)
    except (ValueError, subprocess.CalledProcessError) as e:
        sys.exit(str(e))
