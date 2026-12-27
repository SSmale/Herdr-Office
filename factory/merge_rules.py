"""Merge rules for a floor: when may the manager merge a pull request?

  merge_rules.py check <floor> <category> [--approved ROLE,...] [--ci green|red|pending|none]
  merge_rules.py show <floor>      the rule in force: required roles per category and whether the human gates

Required to merge: the human's approval (on unless the floor sets `"human_gate": false`), the approval of each agent role the
ticket's category needs, and a green CI when the repository has one. The roles per category are the floor's `merge_roles`
(category -> roles), falling back to DEFAULT_ROLES; `*` covers any other category. `--approved` lists who has approved (the
human as `human`). Prints `ok` or what is missing; exit 0 to merge, 1 not yet, 2 a bad call. The human gate is turned off only
by the human editing the floor's entry; the panel then marks the floor "no human gate". Standard library only."""
import json
import re
import sys
from pathlib import Path

DEFAULT_ROLES = {"fix": ["QA"], "ui": ["UX", "QA"], "safety": ["SEC"], "*": ["QA"]}
CI = ("green", "red", "pending", "none")


def no_human_gate(floor):
    return floor.get("human_gate") is False


def roles_for(floor, category):
    table = {**DEFAULT_ROLES, **{k.lower(): v for k, v in (floor.get("merge_roles") or {}).items()}}
    return [r.upper() for r in table.get((category or "").lower(), table["*"])]


def missing(floor, category, approved, ci):
    """What stops the merge: a list of reasons, empty when it may go ahead."""
    have = {a.upper() for a in approved}
    out = []
    if not no_human_gate(floor) and "HUMAN" not in have:
        out.append("the human's approval")
    out += [f"approval from {r}" for r in roles_for(floor, category) if r not in have]
    if ci == "red":
        out.append("CI is red")
    elif ci == "pending":
        out.append("CI has not finished")
    return out


def reason(gaps):
    return "ok: every approval and check is in" if not gaps else "not merged, missing: " + "; ".join(gaps)


APPROVAL = re.compile(r"^\s*approved-by:\s*([A-Za-z][\w-]*)\s*$", re.I | re.M)


def approvals_from(reviews, comments, bots, humans, role_accounts=None):
    """Who has approved a pull request, from Gitea data. `reviews` (state, user.login, stale/dismissed) of a human in `humans`
    with state APPROVED count as HUMAN; a comment by a bot account in `bots` with a line `approved-by: <role>` counts as that
    role. `role_accounts` (login -> role, FA-144) names the floor's per-role accounts: an APPROVED review by one counts as
    that role. Anyone else's words are advice, never an approval. A dismissed or stale review does not count."""
    out = set()
    roles = {k: v.upper() for k, v in (role_accounts or {}).items()}
    for r in reviews or []:
        if (r.get("state") or "").upper() == "APPROVED" and not r.get("dismissed") and not r.get("stale"):
            login = (r.get("user") or {}).get("login")
            if login in humans:
                out.add("HUMAN")
            elif login in roles:
                out.add(roles[login])
    for c in comments or []:
        if (c.get("user") or {}).get("login") in bots:
            out.update(m.group(1).upper() for m in APPROVAL.finditer(c.get("body") or ""))
    return sorted(out)


def ci_state(statuses):
    """green / red / pending / none from the combined commit status of Gitea (`state` of each status, or the combined one)."""
    states = [(s.get("state") or s.get("status") or "").lower() for s in statuses or []]
    if not states:
        return "none"
    if any(x in ("failure", "error") for x in states):
        return "red"
    if all(x == "success" for x in states):
        return "green"
    return "pending"


def protection_known(api_result):
    """The server's answer about a branch's protection, or None when it cannot be told (`tea` cannot read it, a 404 or 403 from
    the API says nothing): the merge rule must never depend on it, only report 'cannot tell'."""
    if isinstance(api_result, dict) and api_result.get("branch_name"):
        return bool(api_result.get("enable_push") is False)
    return None


def run_check(floor, args):
    approved, ci, rest = [], "none", []
    it = iter(args)
    for a in it:
        if a == "--approved":
            approved = [x for x in next(it, "").split(",") if x]
        elif a == "--ci":
            ci = next(it, "")
        else:
            rest.append(a)
    if len(rest) != 1 or ci not in CI:
        return 2, __doc__
    gaps = missing(floor, rest[0], approved, ci)
    return (0 if not gaps else 1), reason(gaps) if gaps else "ok"


def main(argv):
    try:
        data = json.loads((Path(__file__).resolve().parent / "my" / "floors.json").read_text())
    except (OSError, ValueError):
        return 2
    floors = data if isinstance(data, list) else data.get("floors", [])
    if len(argv) < 3 or argv[1] not in ("check", "show"):
        print(__doc__)
        return 2
    floor = next((f for f in floors if f.get("id") == argv[2]), None)
    if floor is None:
        print("no such floor")
        return 2
    if argv[1] == "show":
        print(f"human gate: {'OFF (no human gate)' if no_human_gate(floor) else 'on'}")
        for cat in sorted({*DEFAULT_ROLES, *(k.lower() for k in (floor.get("merge_roles") or {}))}):
            print(f"{cat}: {', '.join(roles_for(floor, cat))}")
        return 0
    code, text = run_check(floor, argv[3:])
    print(text)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
