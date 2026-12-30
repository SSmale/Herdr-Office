#!/usr/bin/env python3
"""Looks over the floors, so the building manager hears of trouble before the human does. Uses no tokens itself.

Closes a question that asks to merge a request which is merged or closed, and tells whoever asked. Then lists missing
roles, agents not running, the same thing asked twice, questions waiting over two days, failing builds, switched-off
floors holding questions, and node floors whose guard, budget or agents' start flags differ. The building manager is sent `HEALTH <file>` only when something new turns up.
"""
import collections
import difflib
import importlib.util
import json
import re
import subprocess
import sys
import time
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(FACTORY))  # -I leaves it out
import ci  # noqa: E402
import desk  # noqa: E402
import permit  # noqa: E402
import say  # noqa: E402
import todo  # noqa: E402

ALL_ROLES = ["BA", "DEV", "QA", "UX", "DOCS", "SUP", "INFRA", "RES", "SEC"]  # as in start-floor.sh
NEEDED = ["QA", "SEC"]  # every floor with code should have these
STALE = 48 * 3600


def asks_merge(question):
    """(repository word or None, number) when the question is whether to merge one request."""
    head = question.split("|")[0]
    match = re.match(r"(?:ok(?:ay)? to |shall i |can i |may i |should i )?merge (?:(?!pr\b|mr\b)([\w./-]+) )?(?:pr |mr )?[!#](\d+)\b", head, re.I)
    if not match or len(re.findall(r"[!#]\d+", head)) != 1:
        return None
    return match[1], match[2]


def findings(floors, running, questions, since, red, paces, now, refused=()):
    """One line each. since: when each open question was first seen. red: failing builds by floor."""
    found = []
    for floor in floors:
        name, mine = floor["id"], [q for q in questions if q["floor"] == floor["id"]]
        on = paces.get(name, "off") != "off"
        if not on and mine:
            found.append(f"{name}: off, with {len(mine)} questions waiting")
        if floor.get("path"):
            roles = floor.get("roles", ALL_ROLES)
            found += [f"{name}: no {role}" for role in NEEDED if role not in roles]
            if on and f"{name}-manager" in running:
                found += [f"{name}: {name}-{role.lower()} is not running" for role in roles if f"{name}-{role.lower()}" not in running]
        for i, q in enumerate(mine):
            for other in mine[:i]:
                if difflib.SequenceMatcher(None, todo.head(q["question"]), todo.head(other["question"]), autojunk=False).ratio() >= 0.9:
                    found.append(f"{name}: asked twice ({other['from']}, {q['from']}): {q['question'][:80]}")
                    break
        found += [f"{name}: waiting over 2 days: {q['question'][:80]}" for q in mine if now - since.get(q["id"], now) > STALE]
        found += [f"{name}: {problem}" for problem in red.get(name, [])]
    today = collections.Counter((r["agent"], r["why"]) for r in refused if now - r["t"] < 24 * 3600)
    found += [f"{agent}: refused more than once today: {why}" for (agent, why), times in today.items() if times > 1]
    return found


WAITS = re.compile(r"\b(?:waits?|waiting)\s+(?:on|for)\b[^.\n]*\b(?:owner|human)\b|\b(?:owner|human)\b[^.\n]*\b(?:waits?|waiting)\b", re.I)


def waits_unseen(floor, report, open_items):
    """FA-123: the floor manager's latest report says work waits on the owner or human, but nothing is open for them
    (no to-do, no question): the human cannot see it and the floor sits idle. Plain word matching, no model."""
    if open_items or not report or not WAITS.search(report):
        return []
    return [f"{floor}: waits unseen: the manager's report says work waits on the owner, with no to-do or question open for them"]


def latest_manager_report(state, floor):
    """The text of the floor manager's newest history entry, or ''."""
    import history
    days = history.days(floor, limit=1, state=state)
    mine = [e for d in days for e in d["entries"] if e["who"] == "manager"]
    return mine[0]["text"] if mine else ""


def open_for_human(state, floor):
    """How many open to-dos and questions the floor has."""
    count = 0
    for name in ("todos.md", "questions.md"):
        path = state / floor / name
        count += len(re.findall(r"^- \[ \] ", path.read_text(), re.M)) if path.exists() else 0
    return count


def unwrapped(terminals):
    """Agents (terminals running claude) whose launch command does not go through gh-env.sh. Their launch command is all
    that is read: a process environment (ps -E) could print a token, so it is not looked at."""
    return [f"{t['name']}: not started through gh-env.sh, so it may use the human's gh or glab login" for t in terminals
            if "claude" in (t.get("argv") or []) and not any(str(a).endswith("gh-env.sh") for a in t.get("argv") or [])]


def _forge_of(floor):
    done = subprocess.run(["git", "-C", floor["path"], "remote", "get-url", "origin"], capture_output=True, text=True, timeout=15)
    return ci.forge(done.stdout)


def no_token(floors, forge_of=_forge_of):
    """A line per GitHub or GitLab floor with no token: its agents work with no access to the forge (never the human's login)."""
    found = []
    for floor in floors:
        if not floor.get("path") or floor.get("local"):
            continue
        key = "gh_token" if forge_of(floor) == "github" else "glab_token"
        if not floor.get(key):
            found.append(f"{floor['id']}: no {key}, so its agents have no access to the forge (see docs/running-agents.md)")
    return found


def _op(argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=30).returncode


def no_1password(floors, op=_op):
    """A line per keychain credential named in floors.json with no 1Password item (existence only, no value read).
    1Password missing or locked is one "cannot check" line."""
    names = sorted({v[len("keychain:"):] for f in floors for k, v in f.items()
                    if k.endswith("_token") and isinstance(v, str) and v.startswith("keychain:") and len(v) > len("keychain:")})
    if not names:
        return []
    try:
        if op(["op", "whoami"]) != 0:
            return ["1Password: cannot check (locked or signed out)"]
        return [f"{n}: in the keychain but not in 1Password (run factory/make-token.sh, see docs/running-agents.md)"
                for n in names if op(["op", "item", "get", n, "--fields", "title"]) != 0]
    except (OSError, subprocess.SubprocessError):
        return ["1Password: cannot check (op is not installed)"]


def request_state(floor, repo_word, number):
    """merged, closed, or None when it is open or cannot be told apart."""
    repos = floor.get("repos", [])
    if repos:
        short = (repo_word or "").split("/")[-1]
        if short not in repos:
            return None  # several repositories and the question does not say which
        path = Path(floor["path"]) / short
    else:
        path = Path(floor["path"])
    try:
        remote = subprocess.run(["git", "remote", "get-url", "origin"], cwd=path, capture_output=True, text=True, timeout=30).stdout
        if ci.forge(remote) == "github":
            state = ci.gh(path, "pr", "view", number, "--json", "state")["state"]
        else:
            state = ci.api(f"projects/:id/merge_requests/{number}", path)["state"]
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired):
        return None
    return state.lower() if state.lower() in ("merged", "closed") else None


def close_settled(floors, questions):
    left = []
    for q in questions:
        floor, asked = floors.get(q["floor"], {}), asks_merge(q["question"])
        state = request_state(floor, *asked) if asked and floor.get("path") and not floor.get("local") else None
        if state:
            desk.record(FACTORY, q, f"No need: {asked[1]} is already {state}.", say.send, time.time())
        else:
            left.append(q)
    return left


def node_drift(floors, runner=None):
    """A line for each thing on a node floor that differs from this building (factory/sync-nodes.py), asked through its via."""
    spec = importlib.util.spec_from_file_location("sync_nodes", FACTORY / "sync-nodes.py")
    sync = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sync)
    runner = runner or (lambda floor: sync.remote.hc_runner(floor.get("via", ()), sync.remote.VIA_TIMEOUT))
    found = []
    for floor in floors:
        if floor.get("machine") and floor.get("node_agents") is True and not sync.remote.is_windows(floor):
            try:
                hint = f"; run factory/sync-nodes.py {floor['id']}" if floor.get("container") else ""
                found += [line + hint for line in sync.sync(floor, runner(floor), check=True)]
            except Exception as error:  # whatever a node sends back, the other floors are still looked at
                found.append(f"{floor['id']}: could not compare its node: {type(error).__name__}: {error}"[:160])
    return found


def load(path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def main():
    state, now = FACTORY / "state", time.time()
    floors = {f["id"]: f for f in load(FACTORY / "my" / "floors.json", {})["floors"]}
    questions = close_settled(floors, desk.questions(FACTORY, floors))
    saved = load(state / "health.json", {})
    since = {q["id"]: saved.get("since", {}).get(q["id"], now) for q in questions}
    red = {k: v.get("problems", []) for k, v in load(state / "ci.json", {}).items()}
    paces = {k: v["pace"] for k, v in load(FACTORY / "my" / "budget.json", {})["floors"].items()}
    out = subprocess.run([say.HC, "ls", "--json"], capture_output=True, text=True, timeout=30)
    running = {t.get("name") for t in json.loads(out.stdout).get("terminals", [])}
    terminals = json.loads(out.stdout).get("terminals", [])
    found = findings(list(floors.values()), running, questions, since, red, paces, now, permit.refusals(FACTORY))
    found += unwrapped(terminals) + no_token(list(floors.values())) + no_1password(list(floors.values()))
    found += node_drift(list(floors.values()))
    for name in floors:
        found += waits_unseen(name, latest_manager_report(state, name), open_for_human(state, name))
    new = [line for line in found if line not in saved.get("found", [])]
    state.mkdir(exist_ok=True)
    report = state / "health.md"
    report.write_text("".join(f"- {'NEW ' if line in new else ''}{line}\n" for line in found))
    # remembered as told only once the building manager has it
    told = not new or say.send("building-manager", f"HEALTH {report}")
    (state / "health.json").write_text(json.dumps({"since": since, "found": found if told else saved.get("found", [])}))


if __name__ == "__main__":
    main()
