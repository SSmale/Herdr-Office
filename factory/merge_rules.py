"""Merge rules for a floor: when may the manager merge a pull request?

  merge_rules.py check <floor> <category> [--approved ROLE,...] [--ci green|red|pending|none]
  merge_rules.py show <floor>      the rule in force: required roles per category and whether the human gates

Required to merge: the human's approval (on unless the floor sets `"human_gate": false`), the approval of each agent role the
ticket's category needs, and a green CI when the repository has one. The roles per category are the floor's `merge_roles`
(category -> roles), falling back to DEFAULT_ROLES; `*` covers any other category. `--approved` lists who has approved (the
human as `human`). Prints `ok` or what is missing; exit 0 to merge, 1 not yet, 2 a bad call. The human gate is turned off only
by the human editing the floor's entry; the panel then marks the floor "no human gate". Standard library only."""
import json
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
