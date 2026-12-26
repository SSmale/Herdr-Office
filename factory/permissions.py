#!/usr/bin/env python3
"""What each role and floor may do, read from the files on disk (FA-137). Read-only: it changes nothing.

  permissions.py report [--json] [--factory DIR]    the report as Markdown (or JSON, for the panel); DIR: the running factory folder

Sources: guard.py (refusal texts), permit.py, start-floor.sh (tools given to a role), claude-hooks.json and any
state/settings-<floor>-<role>.json (hooks), my/floors.json, my/budget.json. Never shown: tokens or their names, private/
or my/ contents, home folders.
"""
import ast
import json
import re
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
ROLES = ["manager", "mgr", "cm", "cxr", "cxs", "cxt", "ba", "dev", "qa", "ux", "docs", "sup", "infra", "res", "sec", "pkg"]
DEFAULT_ROLES = ["BA", "DEV", "QA", "UX", "DOCS", "SUP", "INFRA", "RES", "SEC"]
# a refusal that applies to one role only: role -> words of the guard text; others are refused it too, but it is theirs to use
ONLY = {"qa": "tester signs", "manager": "only the floor manager may ask"}
GUARD_HOOKS = ["Bash|Monitor", "Write|Edit|NotebookEdit", "Agent|Task"]
FIRST = "Made from the files on disk now, not from what a running agent loaded: restart an agent after a change."


def read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def guard_texts(text):
    """The string literals guard.py gives as a reason (assigned to why, or returned)."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    out = []
    for node in ast.walk(tree):
        value = None
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "why" for t in node.targets):
            value = node.value
        elif isinstance(node, ast.Return):
            value = node.value
        for v in ([value.body, value.orelse] if isinstance(value, ast.IfExp) else [value]):
            if isinstance(v, ast.Constant) and isinstance(v.value, str) and len(v.value) > 20 and " " in v.value and v.value not in out:
                out.append(v.value)
    return out


def start_tools(text):
    """(manager-only allowed tools, manager-only denied tools, whether MCP is off) from start-floor.sh."""
    allowed = re.findall(r'\[ "\$role" != MGR \][^\n]*--allowedTools "([^"]+)"', text)
    denied = re.findall(r'\[ "\$role" != MGR \][^\n]*--disallowedTools "([^"]+)"', text)
    denied = [re.sub(r"\$\(dirname \"?\$factory\"?\)", "<building>", d) for d in denied]
    return allowed, denied, "--strict-mcp-config" in text


def hook_findings(hooks, label):
    """Findings for a hooks file that lacks the guard on a tool."""
    out = []
    if not isinstance(hooks, dict):
        return [f"{label}: unreadable; compare it with factory/examples/claude-hooks.json"]
    pre = {m.get("matcher"): [h.get("command", "") for h in m.get("hooks", [])] for m in hooks.get("hooks", {}).get("PreToolUse", [])}
    for matcher in GUARD_HOOKS:
        if not any("guard.py" in c for c in pre.get(matcher, [])):
            out.append(f"{label}: no guard hook on {matcher}; compare with factory/examples/claude-hooks.json")
    return out


def commands_of(hooks, repo):
    found = set()
    for matchers in (hooks or {}).get("hooks", {}).values():
        for m in matchers:
            for h in m.get("hooks", []):
                found.add((m.get("matcher"), h.get("command", "").replace(repo, "__REPO__") if repo else h.get("command", "")))
    return found


def script_of(item):
    found = re.findall(r"factory/([\w.-]+)", item[1])
    return f"{found[-1] if found else 'a command'} on {item[0] or 'every tool'}"


def hook_names(hooks):
    names = ["guard"] if not hook_findings(hooks, "") else []
    text = json.dumps(hooks or {})
    for word, name in (("on-stop", "report on stop"), ("note.sh", "note"), ("hc", "status label")):
        if word in text:
            names.append(name)
    return names


def forge(f):
    for key, name in (("gitea", "Gitea"), ("gitlab", "GitLab")):
        if f.get(key) in (True, "yes"):
            return name
    return "GitHub" if f.get("gh_repo") or f.get("gh_token") else "none"


def merge_of(f):
    parts = []
    if f.get("merge") is True:
        parts.append("manager")
    if f.get("merge_token"):
        parts.append("manager (own pull requests, green checks)")
    if f.get("local") is True and f.get("merge") is True:
        parts.append("local checkout only")
    if f.get("merge_repos"):
        parts.append(f"manager for {len(f['merge_repos'])} named repositories")
    if f.get("merge_tested"):
        parts.append(f"manager after tester sign-off for {len(f['merge_tested'])} repositories")
    return ", ".join(dict.fromkeys(parts)) or "the human"


def build(factory=FACTORY):
    factory = Path(factory)
    findings = []
    guard = factory / "guard.py"
    texts = guard_texts(guard.read_text()) if guard.exists() else []
    if not guard.exists():
        findings.append("factory/guard.py is missing: nothing refuses commands")
    for role, words in ONLY.items():
        if guard.exists() and not any(words in t for t in texts):
            findings.append(f"factory/guard.py has no refusal mentioning '{words}' (the {role} rule); compare guard.py with docs/safety.md")
    start = factory / "start-floor.sh"
    mgr_allowed, mgr_denied, no_mcp = start_tools(start.read_text()) if start.exists() else ([], [], False)
    if not start.exists():
        findings.append("factory/start-floor.sh is missing: the tools given to each role are unknown")
    permit_text = (factory / "permit.py").read_text() if (factory / "permit.py").exists() else ""
    lasts = re.search(r"^LASTS = (\d+) \* 3600", permit_text, re.M)
    permit_mgr = "any command the guard refuses, once as written, after the human's Allow once" + (f" (lasts {lasts[1]}h)" if lasts else "")
    if not permit_text:
        findings.append("factory/permit.py is missing")
    hooks = read_json(factory / "claude-hooks.json")
    if hooks is None:
        findings.append("factory/claude-hooks.json is missing or unreadable (run factory/setup.sh); compare with factory/examples/claude-hooks.json")
    else:
        findings += hook_findings(hooks, "factory/claude-hooks.json")
        ex = read_json(factory / "examples" / "claude-hooks.json")
        if ex is not None:
            have = commands_of(hooks, str(factory.parent))
            for c in sorted(commands_of(ex, "") - have, key=str):
                findings.append(f"factory/claude-hooks.json lacks the hook {script_of(c)} that factory/examples/claude-hooks.json has; run factory/setup.sh")
    floors_file = read_json(factory / "my" / "floors.json") or read_json(factory / "examples" / "floors.json")
    if floors_file is None:
        findings.append("factory/my/floors.json is missing: no floors to report")
    floors = (floors_file or {}).get("floors", [])
    budget = read_json(factory / "my" / "budget.json") or read_json(factory / "examples" / "budget.json") or {}
    if (factory / "my" / "budget.json").exists() is False:
        findings.append("factory/my/budget.json is missing: the example budget is shown")
    out_floors, rules = [], []
    for f in floors:
        fid = f["id"]
        extra = [r.lower() for r in f.get("roles", DEFAULT_ROLES)]
        names = ["manager"] + [r for r in extra if r not in ("manager", "mgr")]
        for r in names:
            if re.sub(r"\d+$", "", r) not in ROLES:
                findings.append(f"floor {fid}: role '{r}' is not one of the known roles; compare floors.json with factory/roles/")
        pace = (budget.get("floors", {}).get(fid) or {}).get("pace")
        ceiling = ((budget.get("paces") or {}).get(pace) or {}).get("five_hour_max")
        bud = f"pace {pace}, five_hour_max {ceiling}, weight {(budget.get('floors', {}).get(fid) or {}).get('weight')}, week max {(budget.get('week') or {}).get('max', 99)}" if pace else "no entry in budget.json (no new work starts)"
        if not pace:
            findings.append(f"floor {fid}: no entry in factory/my/budget.json; compare with factory/examples/budget.json")
        rows = []
        for r in names:
            base = re.sub(r"\d+$", "", r)
            mgr = r == "manager"
            file = factory / "state" / f"settings-{fid}-{r}.json"
            hk = hooks
            if file.exists():
                hk = read_json(file)
                findings += hook_findings(hk, f"factory/state/{file.name}")
            refused = [t for t in texts if not any(w in t and k != base for k, w in ONLY.items())]
            allowed = ["Bash", "Edit", "Write", "Read", "Agent", "web"] + (mgr_allowed if mgr else [])
            denied = mgr_denied if mgr else []
            rows.append({"role": r, "allowed": allowed, "denied": denied,
                         "mcp": "none (--strict-mcp-config)" if no_mcp else "not restricted: start-floor.sh has no --strict-mcp-config",
                         "writes": f"its own worktree, state/{fid}/ and inbox/{fid}/; not the factory's rules or records",
                         "work": f".claude/worktrees/factory-{r}" if not mgr else "the floor's repository worktree",
                         "refused": refused, "permit": permit_mgr if mgr else "none",
                         "hooks": hook_names(hk), "budget": bud})
        out_floors.append({"id": fid, "roles": rows})
        push = f.get("push", False)
        rules.append({"id": fid, "push": "nobody" if push in (False, None) else ("branches" if push == "branches" else "allowed by the floor setting"),
                      "force": "manager, own branches" if f.get("force_push") is True else "nobody",
                      "merge": merge_of(f), "forge": forge(f),
                      "cli": "gh/glab with the floor's own login, nothing from the human's" if forge(f) != "none" else "none",
                      "extras": [k for k in ("force_push", "merge_token", "merge_repos", "merge_tested", "retry_jobs", "open_pr", "open_mr") if f.get(k)]})
    allx = {x for r in rules for x in r["extras"]}
    for x in sorted(allx):
        have = [r["id"] for r in rules if x in r["extras"]]
        if len(have) < len(rules):
            findings.append(f"{x} is set on floor(s) {', '.join(have)} only; compare floors.json between floors")
    return {"note": FIRST, "floors": out_floors, "rules": rules, "findings": findings}


def cell(x):
    return (", ".join(x) if isinstance(x, list) else str(x)).replace("|", "/") or "-"


def render(data):
    out = [data["note"], "", "# Permissions", ""]
    out += ["## Floor-wide rules", "", "| Floor | Push | Force | Merge | Forge | CLI |", "|---|---|---|---|---|---|"]
    out += [f"| {r['id']} | {cell(r['push'])} | {cell(r['force'])} | {cell(r['merge'])} | {r['forge']} | {cell(r['cli'])} |" for r in data["rules"]]
    for fl in data["floors"]:
        out += ["", f"## Floor {fl['id']}", "",
                "| Role | Tools allowed | Denied | MCP | Writes | Work folder | Guard refuses | Waits for Allow once | Hooks | Budget |",
                "|---|---|---|---|---|---|---|---|---|---|"]
        out += [f"| {r['role']} | {cell(r['allowed'])} | {cell(r['denied'])} | {cell(r['mcp'])} | {cell(r['writes'])} | {cell(r['work'])} | "
                f"{cell('; '.join(r['refused']))} | {cell(r['permit'])} | {cell(r['hooks'])} | {cell(r['budget'])} |" for r in fl["roles"]]
    out += ["", "## Findings", ""] + ([f"- {f}" for f in data["findings"]] or ["- none"])
    return "\n".join(out) + "\n"


def main(args):
    if args[:1] != ["report"]:
        print(__doc__)
        return 1
    where = args[args.index("--factory") + 1] if "--factory" in args else FACTORY  # another checkout's factory folder, read only
    data = build(where)
    print(json.dumps(data, indent=1) if "--json" in args else render(data), end="" if "--json" not in args else "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
