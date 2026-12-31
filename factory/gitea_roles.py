"""Per-agent Gitea accounts (FA-144): one user per floor and role, named `<floor>-<role>`, each with only the rights its role needs.

  gitea_roles.py names <floor>     the account, collaborator permission and token scopes of each role
  gitea_roles.py refused <account> why that account's merge was refused, from the floor's merge mode (the node's `tea` prints it)

Pure rules, standard library only; the scripts that talk to Gitea (demo gitea-tokens.sh, docs/gitea-floor-brief.md) follow them."""
import json
import os
import re
import sys
from pathlib import Path

ROLES = ("manager", "ba", "dev", "qa", "sec", "infra")
ALIAS = {"security": "sec", "developer": "dev", "analyst": "ba"}
# collaborator permission on the floor's repository: only manager and dev push
PERMISSION = {"manager": "write", "dev": "write", "ba": "read", "qa": "read", "sec": "read", "infra": "read"}
_BASE = ["read:repository", "read:issue", "read:user"]
SCOPES = {
    "manager": _BASE + ["write:repository", "write:issue", "write:organization"],  # organization write: create the floor's repo once
    "dev": _BASE + ["write:repository", "write:issue"],
    "ba": _BASE + ["write:issue"],
    "qa": _BASE + ["write:repository", "write:issue"],  # reviews need the repository scope; the read permission still stops a push
    "sec": _BASE + ["write:repository", "write:issue"],
    "infra": _BASE + ["write:issue"],
}
NAME = re.compile(r"^[a-z0-9][a-z0-9_]*$")
TOKEN_DIRS = ("/etc/herdr-tokens", "/tokens", "/t")


def role_of(role):
    r = ALIAS.get((role or "").lower(), (role or "").lower())
    if r not in ROLES:
        raise ValueError(f"unknown role {role!r}")
    return r


def username(floor, role):
    f = (floor or "").lower()
    if not NAME.match(f):
        raise ValueError(f"bad floor name {floor!r}")
    return f"{f}-{role_of(role)}"


def scopes(role):
    return list(SCOPES[role_of(role)])


def permission(role):
    return PERMISSION[role_of(role)]


def repo_of(floor, org="factory"):
    return f"{org}/{floor.lower()}"


def allowed(floor, role, action, repo):
    """May this role's token do `action` (read|comment|review|push|create-repo) on `repo`? Only the floor's own repository, and
    only what the role's permission allows; the manager alone may create the floor's own repo."""
    role = role_of(role)
    if repo != repo_of(floor):
        return False
    if action == "create-repo":
        return role == "manager"
    if action == "push":
        return PERMISSION[role] == "write"
    return action in ("read", "comment", "review")


def may_merge(floor, floor_name, role):
    """(ok, reason) for a merge by `role`, following the floor's merge mode (FA-077): with the human gate on only the human
    merges; with it off only the merger, the floor's manager."""
    role = role_of(role)
    if floor.get("human_gate") is not False:
        return False, "the human gate is on: only the human merges"
    if role != "manager":
        return False, f"{username(floor_name, role)} may not merge: only the manager merges on this floor"
    return True, "ok"


def refusal(floors, account_name):
    """What to tell the agent of `account_name` (<floor>-<role>) whose merge the server refused."""
    floor, role = account_name.rsplit("-", 1)
    entry = next((f for f in floors if f["id"].lower() == floor), {})
    ok, reason = may_merge(entry, floor, role)
    if ok:
        reason = "the merge mode allows the manager, but the server refused: check main's merge whitelist"
    return f"merge refused for {account_name}: {reason}"


def account(floor, role, existing, bot):
    """(login, notice): the role's own account if it exists, else the floor's bot and a notice saying so."""
    name = username(floor, role)
    if name in existing:
        return name, ""
    return bot, f"{name} has no account yet: acting as the floor's bot"


def write_token(folder, floor, role, token):
    """One root-only file per agent account; never printed."""
    p = Path(folder) / username(floor, role)
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(token)
    os.chmod(p, 0o600)
    return str(p)


def agent_may_read(path, workdir):
    """Agent tools read only inside the floor's work folder; the token folders are never readable."""
    p = os.path.normpath(path)
    if any(p == d or p.startswith(d + "/") for d in TOKEN_DIRS):
        return False
    w = os.path.normpath(workdir)
    return p == w or p.startswith(w + "/")


def assignee_payload(floor, role):
    return {"assignees": [username(floor, role)]}


def main(argv):
    if len(argv) == 3 and argv[1] == "refused":
        print(refusal(json.loads((Path(__file__).parent / "my" / "floors.json").read_text())["floors"], argv[2]))
        return 0
    if len(argv) != 3 or argv[1] != "names":
        print(__doc__)
        return 2
    for r in ROLES:
        print(f"{username(argv[2], r)}  {permission(r)}  {','.join(scopes(r))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
