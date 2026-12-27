"""One row per floor for the Settings page's read-only table (UX-166): what each floor's entry in the floors file means.

The panel's settings.py shows this; nothing here is copied by hand and nothing secret is passed on (no token, reference or
path): only these named cells come out. A cell that cannot be worked out is `unknown`. Standard library only."""

UNKNOWN = "unknown"
COLUMNS = ["repo", "tool", "push", "merge", "approval", "green", "cm", "pace"]


def repo(f):
    if f.get("gitlab") in (True, "yes"):
        kind = "GitLab"
    elif f.get("gitea") in (True, "yes"):
        kind = "Gitea"
    elif f.get("local") is True:
        kind = "local"
    elif f.get("gh_repo") or f.get("gh_token"):
        kind = "GitHub"
    else:
        return UNKNOWN
    machine = f.get("machine")
    return f"{kind} on machine {machine}" if isinstance(machine, str) and machine else kind


def tool(f):
    agent = f.get("agent", "claude")
    return agent if agent in ("claude", "codex") else UNKNOWN


def push(f):
    p = f.get("push", False)
    if p in (False, None):
        return "nobody"
    if p == "branches":
        return "branches with force" if f.get("force_push") is True else "branches only"
    return "anyone allowed" if p is True else UNKNOWN


def manager_merges(f):
    return f.get("merge") is True or bool(f.get("merge_token"))


def cm(f):
    roles = f.get("roles")
    if roles is None:
        return "no"  # the default roles do not include a community manager
    if not isinstance(roles, list):
        return UNKNOWN
    return "yes" if "CM" in [str(r).upper() for r in roles] else "no"


def cells(f, pace):
    """The table's cells for one floor entry (a dict) and its pace (a string, or None when the budget has none)."""
    merges = manager_merges(f)
    unasked = bool(f.get("merge_token")) or (f.get("local") is True and f.get("merge") is True)  # pre-approved merges
    approval = "no" if f.get("human_gate") is False or unasked else "yes"
    if not merges:
        green = "n/a"
    elif f.get("local") is True:
        green = "no"  # a local floor has no pipeline
    else:
        green = "yes"
    return {"repo": repo(f), "tool": tool(f), "push": push(f), "merge": "manager" if merges else "the human",
            "approval": approval, "green": green, "cm": cm(f), "pace": pace if isinstance(pace, str) and pace else UNKNOWN}


def table(floors_file, budget):
    """Rows for every floor: {"id", "name"?, ...cells}. Only the id and the cells leave this function."""
    out = []
    for f in (floors_file or {}).get("floors", []):
        if not isinstance(f, dict) or not isinstance(f.get("id"), str):
            continue
        pace = ((budget or {}).get("floors", {}).get(f["id"]) or {}).get("pace")
        out.append({"id": f["id"], **cells(f, pace)})
    return out
