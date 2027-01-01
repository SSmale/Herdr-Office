"""FA-195: the files a node needs before its agents can start, for sync-nodes.py and `remote.py ready` alike.

The list is worked out from the scripts: from what a node runs, every import and every mention of a file or folder of this
one is followed. Naming too many files only copies code the public repository already holds; my/ is never followed.
"""
import hashlib
import json
import re
import shlex
from pathlib import Path

FLOOR_LIST, BUDGET = "my/floors.json", "my/budget.json"
SHARED_BUDGET = ("paces", "week", "opus_daily_tokens", "opus_five_hour_max")
GENERATED = ("claude-hooks.json", "front-desk-hooks.json")  # setup.sh writes these from examples/ with this folder's path
FOLDERS = ("roles", "conventions", "examples", "hooks")
ENTRIES = ("start-floor.sh", "report.py", "guard.py", "permit.py", "claude-hooks.json")
IMPORTS = re.compile(r"^[ \t]*(?:from[ \t]+(\w+)[ \t]+import\b|import[ \t]+(\w+(?:[ \t]*,[ \t]*\w+)*))", re.M)
NAMES = re.compile(r"[\w./-]*\w\.(?:py|sh|json|md)\b")
FOLDER = re.compile(r"""(?:\b(%s)/|/[ \t]*["'](%s)["'])""" % (("|".join(FOLDERS),) * 2))
# a script the building runs on a node is named through the node's own factory folder
RUN_THERE = re.compile(r"\{(?:base|(?:remote\.)?node_factory\(floor\))\}/([\w-]+\.(?:py|sh))")


def source(local, rel):
    return local / "examples" / rel if rel in GENERATED else local / rel


def found(local, token):
    """The file of this folder that a path written in a script means, or None."""
    parts = [p for p in token.split("/") if p not in ("", ".", "..")]
    if not parts or "my" in parts[:-1]:
        return None
    rel = "/".join(parts[-2:]) if len(parts) > 1 and parts[-2] in FOLDERS else parts[-1]
    if rel.startswith("test_") or (rel.endswith(".md") and not rel.startswith("roles/")):
        return None
    return rel if source(local, rel).is_file() else None


def references(local, rel):
    text = source(local, rel).read_text(errors="replace")
    tokens = NAMES.findall(text)
    for one, several in IMPORTS.findall(text):
        tokens += [f"{name.strip()}.py" for name in (one or several).split(",")]
    for pair in FOLDER.findall(text):
        folder = local / (pair[0] or pair[1])
        tokens += [f"{folder.name}/{p.name}" for p in folder.glob("*") if p.suffix in (".py", ".sh", ".json", ".md")]
    return [name for name in (found(local, t) for t in tokens) if name]


def code(local):
    """The names, relative to the factory folder, of every file of code and text a node needs."""
    local = Path(local)
    todo = [name for name in ENTRIES if source(local, name).is_file()]
    for script in local.glob("*.py"):
        if not script.name.startswith("test_"):
            todo += [n for n in RUN_THERE.findall(script.read_text(errors="replace")) if source(local, n).is_file()]
    seen = set()
    while todo:
        rel = todo.pop()
        if rel not in seen:
            seen.add(rel)
            todo += references(local, rel)
    return sorted(seen)


def text_for(local, rel, base):
    text = source(Path(local), rel).read_text()
    if rel in GENERATED:
        text = text.replace("__REPO__/factory", base).replace("__REPO__", base.rsplit("/", 1)[0])
    return text


def parsed(text):
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else {}
    except (ValueError, RecursionError):
        return {}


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


def floor_list(floor):
    """A floor list for a node that has none: this floor only, no token reference, never a merge, and no wider a push."""
    entry = {"id": floor["id"], "name": floor.get("name") or floor["id"], "path": floor["checkout"],
             "merge": False, "roles": floor.get("roles") or ["BA"]}
    entry.update({key: True for key in ("gitea", "gitlab", "local", "public") if floor.get(key) is True})
    if floor.get("push") in (True, "branches"):
        entry["push"] = "branches"
    return json.dumps({"floors": [entry]}) + "\n"


def compare(floor, run, base, local, extra=""):
    """One command through the floor's via. None when the node cannot be asked, else a dict: `missing` and `stale` names,
    `want` {name: text} for those that can be written, `notes` for what cannot be compared, `rest` the lines `extra` printed."""
    local = Path(local)
    names = code(local)
    quoted = " ".join(shlex.quote(n) for n in names)
    out = run(["exec", "--on", floor["machine"], "sh", "-c",
               f"if cd {shlex.quote(base)} 2>/dev/null; then "
               f"if command -v sha256sum >/dev/null; then sha256sum {quoted}; else shasum -a 256 {quoted}; fi 2>/dev/null; "
               f"[ -e {FLOOR_LIST} ] || [ -L {FLOOR_LIST} ] && echo have:floors; "
               f"[ -e {BUDGET} ] && echo have:budget && echo \"budget:$(tr -d '\\n' < {BUDGET})\"; fi; {extra or 'true'}"])
    if out is None:
        return None
    theirs, flags, budget, rest = {}, set(), "", []
    for line in out.replace("\r\n", "\n").split("\n"):
        words = line.split()
        if line.startswith("have:"):
            flags.add(line[5:])
        elif line.startswith("budget:"):
            budget = line[7:]
        elif len(words) == 2 and len(words[0]) == 64:
            theirs[words[1].lstrip("*")] = words[0]
        elif line:
            rest.append(line)
    missing, stale, want, notes = [], [], {}, []
    for name in names:
        text = text_for(local, name, base)
        if theirs.get(name) != hashlib.sha256(text.encode()).hexdigest():
            (stale if name in theirs else missing).append(name)
            want[name] = text
    mine = parsed(read(local / BUDGET))
    if floor["id"] not in mine.get("floors", {}):
        notes.append(f"{floor['id']}: no entry in this building's budget, so the node's is left as it is")
        if "budget" not in flags:
            missing.append(BUDGET)
    else:
        needed = budget_for(floor["id"], mine, parsed(budget))
        if parsed(budget) != needed:
            (stale if "budget" in flags else missing).append(BUDGET)
            want[BUDGET] = json.dumps(needed, indent=2) + "\n"
    if "floors" not in flags:
        missing.append(FLOOR_LIST)
        if floor.get("checkout"):
            want[FLOOR_LIST] = floor_list(floor)
        else:
            notes.append(f"{floor['id']}: no checkout recorded, so no floor list can be made")
    return {"missing": missing, "stale": stale, "want": want, "notes": notes, "rest": rest}


def read(path):
    try:
        return path.read_text()
    except OSError:
        return ""


def describe(floor, compared):
    machine = floor["machine"]
    lines = []
    if compared["missing"]:
        lines.append(f"missing on {machine}: {', '.join(compared['missing'])}")
    if compared["stale"]:
        lines.append(f"on {machine}, differs from this building's: {', '.join(compared['stale'])}")
    return lines
