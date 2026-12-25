#!/usr/bin/env python3
"""An agent's Claude Code conversation as a chat, for the panel.

  chat.py json <agent> [--before <n>]
      the agent's whole history, every session of its working folder that names it, oldest first, as JSON: the newest
      200 entries, or the 200 that end before entry n. Fields: `entries`; `start` (where the first one sits in the
      history) and `more` (older ones remain: ask again with --before <start>); `running` (newest page only): the
      tool the newest session is running now ({name, text, since}) or null. A new session is marked by a divider
      entry {"kind": "session", "since": its first timestamp}.

Entry: {"kind": "said"|"wrote"|"tool", "text": ..., "paths": [{text, path}: existing files the text names],
"failed": bool, "output": the tool's result (tools), "cut": bool}. Nothing is cut under 20000 characters. The transcript holds private
text: it is printed to the caller and kept under factory/state/<floor>/chat/ (gitignored, this machine only; CHAT_KEEP_DAYS, default 30, sets how long) so it outlives /clear. The format is Claude Code's own: what is not understood is
skipped. Tool subjects pass through redact.clean.
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # run with -I, which leaves it out
import redact  # noqa: E402
import viapath  # noqa: E402

viapath.fix()  # a via (docker, ssh) is found even when the panel started this without the shell PATH

LIMIT = 200
CUT = 20000  # a message or a tool result is cut only past this
SUBJECT = 100  # the running tool's line
CALL = 2000  # a tool call's line in the chat
PATH = re.compile(r"(?<![\w/.:~-])(/?(?:[\w.@-]+/)*[\w.@-]+\.[A-Za-z0-9]{1,8})(?![\w/])")
INJECTED = re.compile(r"^\s*(<(system-reminder|local-command|command-|user-prompt-submit-hook|task-notification)|Caveat:)", re.I)
REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
HC_TAG = re.compile(r'<hc from="(?:\S+ )?([^"]*?)">(.*?)</hc>', re.S)
HC_LEAD = re.compile(r'\A<hc from="(?:\S+ )?([^"]*?)">(.*?)</hc>', re.S)
KEYS = ("command", "file_path", "path", "pattern", "description", "url", "query", "prompt")
HC = os.path.expanduser("~/.local/bin/hc")
STATE = Path(__file__).resolve().parent / "state"  # gitignored: the kept chat never leaves this machine
KEEP_DAYS = 30  # kept entries older than this are removed; the human sets it with CHAT_KEEP_DAYS


def subject(args, limit=SUBJECT):
    """A short subject for a tool call's input, with any token taken out."""
    if not isinstance(args, dict):
        return ""
    for key in KEYS:
        value = args.get(key)
        if isinstance(value, str) and value.strip():
            return redact.clean(" ".join(value.split()))[:limit]
    return ""


def cut(text):
    return (text[:CUT], True) if len(text) > CUT else (text, False)


def paths(text, cwd):
    """The files this text names that exist (absolute, or relative to the agent's folder): [{text, path}], each text once."""
    found = []
    for token in PATH.findall(text):
        if ".." in token.split("/") or len(found) >= 50 or any(f["text"] == token for f in found):
            continue
        full = token if token.startswith("/") else os.path.join(cwd, token) if cwd else ""
        if full and os.path.isfile(full):
            found.append({"text": token, "path": full})
    return found


def result_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b["text"] for b in content if isinstance(b, dict) and isinstance(b.get("text"), str))
    return ""


def active(rows):
    """Uuids on the live branch: from the last row back through parents, so rewound prompts drop out."""
    parent = {r["uuid"]: r.get("parentUuid") for r in rows if isinstance(r.get("uuid"), str)}
    last = next((r["uuid"] for r in reversed(rows) if r.get("type") in ("user", "assistant") and isinstance(r.get("uuid"), str)), None)
    keep = set()
    while last and last not in keep:
        keep.add(last)
        last = parent.get(last)
    return keep


def entries(lines):
    """All chat entries from transcript lines, oldest first."""
    rows = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    live = active(rows)
    cwd = next((r["cwd"] for r in reversed(rows) if isinstance(r.get("cwd"), str)), "")
    out, calls = [], {}
    for row in rows:
        kind = row.get("type")
        message = row.get("message")
        if kind not in ("user", "assistant") or row.get("isSidechain") or row.get("isMeta") or not isinstance(message, dict):
            continue
        if isinstance(row.get("uuid"), str) and live and row["uuid"] not in live:
            continue
        content = message.get("content")
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            btype = block.get("type")
            if btype == "text" and isinstance(block.get("text"), str):
                text = REMINDER.sub("", block["text"]).strip()
                sender = ""
                lead = HC_LEAD.match(text) if kind == "user" else None
                if lead:  # an `hc` message is a user turn that starts with the header: it is from that agent, not the human
                    sender = lead.group(1).split()[-1] if lead.group(1).split() else "agent"
                    text = lead.group(2).strip() + text[lead.end():]
                text = HC_TAG.sub(lambda m: f"From {m.group(1).split()[-1] if m.group(1).split() else 'agent'}: {m.group(2).strip()}", text).strip()
                if not text or INJECTED.match(text):
                    continue
                text, was_cut = cut(text)
                entry = {"kind": "said" if kind == "user" else "wrote", "text": text, "cut": was_cut, "paths": paths(text, cwd)}
                if sender:
                    entry["from"] = sender
                if isinstance(row.get("timestamp"), str):
                    entry["at"] = row["timestamp"]
                out.append(entry)
            elif btype == "tool_use" and kind == "assistant":
                text = f"{block.get('name', 'tool')} {subject(block.get('input'), CALL)}".strip()
                entry = {"kind": "tool", "text": text, "failed": False, "paths": paths(text, cwd)}
                out.append(entry)
                if isinstance(block.get("id"), str):
                    calls[block["id"]] = entry
            elif btype == "tool_result" and block.get("tool_use_id") in calls:
                call = calls[block["tool_use_id"]]
                if block.get("is_error") is True:
                    call["failed"] = True
                shown = redact.clean(result_text(block.get("content"))).strip()
                if shown:
                    call["output"], call["output_cut"] = cut(shown)
    return out


def running(lines):
    """The tool the agent is running now: {name, text, since}, the last tool call with no result yet, else None."""
    last, done = None, set()
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        message = row.get("message") if isinstance(row, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, list) or row.get("isSidechain"):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and row.get("type") == "assistant" and isinstance(block.get("id"), str):
                name = block.get("name") if isinstance(block.get("name"), str) else "tool"
                last = {"id": block["id"], "name": name, "text": subject(block.get("input")), "since": row.get("timestamp")}
            elif block.get("type") == "tool_result" and isinstance(block.get("tool_use_id"), str):
                done.add(block["tool_use_id"])
    if not last or last.pop("id") in done or not isinstance(last["since"], str):
        return None
    return last


def project_dir(cwd, home=None):
    """Where Claude Code keeps transcripts for a working folder."""
    return Path(home or Path.home()) / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", cwd)


def names(path, agent):
    """True if the transcript names this agent (its name is recorded near the start)."""
    try:
        with open(path, errors="replace") as f:
            for i, line in enumerate(f):
                if i > 400:
                    break
                if '"agentName"' in line or '"customTitle"' in line:
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if agent in (row.get("agentName"), row.get("customTitle")):
                        return True
    except OSError:
        pass
    return False


def started(path):
    """When a transcript begins: the first timestamp in it, else ''."""
    try:
        with open(path, errors="replace") as f:
            for i, line in enumerate(f):
                if i > 400:
                    break
                if '"timestamp"' in line:
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(row, dict) and isinstance(row.get("timestamp"), str):
                        return row["timestamp"]
    except OSError:
        pass
    return ""


def transcripts(agent, cwd, home=None):
    """Every transcript of the agent's working folder that names it, oldest first."""
    try:
        files = [p for p in project_dir(cwd, home).glob("*.jsonl") if names(p, agent)]
        return sorted(files, key=lambda p: (started(p), p.stat().st_mtime))
    except OSError:
        return []


def transcript(agent, cwd, home=None):
    """The newest transcript of the agent's working folder that names it, or None."""
    folder = project_dir(cwd, home)
    try:
        files = sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    except OSError:
        return None
    return next((p for p in files if names(p, agent)), None)


def keep_days():
    try:
        return max(1, int(os.environ.get("CHAT_KEEP_DAYS", KEEP_DAYS)))
    except ValueError:
        return KEEP_DAYS


def kept_folder(floor, agent, state=STATE):
    """Where this agent's chat is kept: state/<floor>/chat/<agent>/, one file per session."""
    clean = lambda name: re.sub(r"[^A-Za-z0-9._-]", "_", name).lstrip(".") or "_"
    return Path(state) / clean(floor) / "chat" / clean(agent)


def remember(folder, stem, since, found):
    """Write a session's entries (already redacted) to the kept folder, only when they changed."""
    target = folder / f"{stem}.json"
    data = json.dumps({"since": since, "entries": found})
    try:
        if target.exists() and target.read_text() == data:
            return
        folder.mkdir(parents=True, exist_ok=True)
        target.write_text(data)
    except OSError:
        pass


def forget(folder, days, now=None):
    """Remove kept sessions not written to for `days` days."""
    cutoff = (now or time.time()) - days * 86400
    for path in folder.glob("*.json"):
        try:
            if path.stat().st_mtime < cutoff:
                path.unlink()
        except OSError:
            pass


def recall(folder, live):
    """[(since, entries)] for kept sessions whose transcript is no longer there."""
    out = []
    for path in folder.glob("*.json"):
        if path.stem in live:
            continue
        try:
            data = json.loads(path.read_text())
            if isinstance(data, dict) and isinstance(data.get("entries"), list):
                out.append((str(data.get("since") or ""), data["entries"]))
        except (OSError, ValueError):
            continue
    return sorted(out, key=lambda x: x[0])


def chat(agent, cwd, home=None, before=None, floor="", state=STATE):
    """One page (LIMIT entries) of the agent's whole history: the newest, or the one ending before entry `before`.
    `start` is the page's first entry's place in the history, `more` whether older entries remain. With a `floor`,
    each session is also kept under state/ (this machine only), and sessions whose transcript is gone (after /clear)
    still show, until they are older than keep_days()."""
    files = transcripts(agent, cwd, home)
    folder = kept_folder(floor, agent, state) if floor else None
    if folder:
        forget(folder, keep_days())
    if not files and not (folder and any(folder.glob("*.json"))):
        return {"found": False, "entries": []}
    sessions, newest = [], []
    for path in files:
        with open(path, errors="replace") as f:
            newest = f.readlines()
        found, since = entries(newest), started(path)
        if folder and found:
            remember(folder, path.stem, since, found)
        sessions.append((since, found))
    if folder:
        sessions = sorted(sessions + recall(folder, {p.stem for p in files}), key=lambda x: x[0])
    everything = []
    for since, found in sessions:
        if everything:
            everything.append({"kind": "session", "text": "", "since": since})
        everything.extend(found)
    end = len(everything) if before is None else max(0, min(before, len(everything)))
    start = max(0, end - LIMIT)
    out = {"found": True, "entries": everything[start:end], "start": start, "more": start > 0}
    if before is None:
        out["running"] = running(newest) if files else None
    return out


def folder_of(agent):
    """(working folder, floor) of the agent."""
    out = subprocess.run([HC, "get", agent], capture_output=True, text=True, timeout=10)
    got = json.loads(out.stdout)
    return got.get("cwd") or "", (got.get("labels") or {}).get("floor") or ""


def remote_chat(address, floors, run, before=None):
    """The chat of an agent on another machine (`machine/tN`): chat.py is run on that node, where its transcripts are, through the
    floor's hc. `run(argv)` is hc and returns its stdout or None. Returns the JSON text, or None if the node cannot be reached."""
    floor = next((f for f in floors if f.get("machine") and address.startswith(f["machine"] + "/")), None)
    if not floor:
        return None
    got = run(["get", address, "--json"])
    try:
        name = json.loads(got)["name"]
    except (TypeError, ValueError, KeyError):
        return None
    base = floor.get("node_factory") or (floor.get("checkout") or "").rstrip("/") + "/factory"
    return run(["exec", "--on", floor["machine"], "--cwd", floor.get("checkout") or "/", "python3", "-I", f"{base}/chat.py", "json", name,
                *(["--before", str(before)] if before is not None else [])])


def main(argv):
    before = None
    if len(argv) == 5 and argv[3] == "--before" and argv[4].isdigit():
        before, argv = int(argv[4]), argv[:3]
    if len(argv) != 3 or argv[1] != "json":
        print(__doc__)
        return 2
    if "/" in argv[2]:
        floors = json.loads((Path(__file__).resolve().parent / "my" / "floors.json").read_text())["floors"]
        via = next((f.get("via") or [] for f in floors if f.get("machine") and argv[2].startswith(f["machine"] + "/")), [])

        def run(args):
            try:
                done = subprocess.run([*via, "hc" if via else HC, *args], capture_output=True, text=True, timeout=30)
                return done.stdout if done.returncode == 0 else None
            except (OSError, subprocess.SubprocessError):
                return None
        print(remote_chat(argv[2], floors, run, before) or json.dumps({"found": False, "entries": []}))
        return 0
    try:
        cwd, floor = folder_of(argv[2])
        result = chat(argv[2], cwd, before=before, floor=floor)
    except (OSError, ValueError, subprocess.SubprocessError):
        result = {"found": False, "entries": []}
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
