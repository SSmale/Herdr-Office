#!/usr/bin/env python3
"""FA-173: what a good issue or pull request is, per forge and per floor, and a checker that needs no model.

  conventions.py check <floor> --body-file <path> [--issue|--pr] [--title "<title>"]   checks a draft body, offline
  conventions.py check <floor> --pr <n>|--issue <n>      reads the item from the floor's repository (GitHub, read only)
  conventions.py sweep <floor>                           lists merged pull requests whose issue is still open, and closed issues with a stale label
  conventions.py templates <floor>                       writes the issue and pull request templates into the floor's working tree (never pushes)

Rules: `factory/conventions/<github|gitea|gitlab>.json` is the default; the floor's own `.herdr/conventions.json` overrides
it field by field. One line per finding, `ok` when there is none; exit 1 on a finding. The checker only reads: closing,
relabelling and commenting stay with community.py. Standard library only; no token is ever printed."""
import json
import re
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(FACTORY))
CLOSING = re.compile(r"(?im)^\W*(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+(?:[\w.-]+/[\w.-]+)?#(\d+)")


def defaults(forge):
    return json.loads((FACTORY / "conventions" / f"{forge}.json").read_text())


def merge(base, over):
    out = json.loads(json.dumps(base))
    for key, val in (over or {}).items():
        if isinstance(val, dict) and isinstance(out.get(key), dict):
            out[key] = merge(out[key], val)
        else:
            out[key] = val
    return out


def rules_for(forge, root=None):
    rules = defaults(forge)
    if root:
        try:
            over = json.loads((Path(root) / ".herdr" / "conventions.json").read_text())
        except (OSError, ValueError):
            return rules
        if isinstance(over, dict):
            rules = merge(rules, over)
    return rules


def _has_section(body, name):
    return re.search(r"(?im)^#{1,6}\s*" + re.escape(name) + r"\s*$", body) is not None


def check_item(rules, kind, title, body, labels):
    """Findings (a list of lines) for one issue or pull request; [] when it follows the rules."""
    r, out = rules.get(kind, {}), []
    for s in r.get("required_sections", []):
        if not _has_section(body, s):
            out.append(f"missing section: {s}")
    if kind == "pr":
        if r.get("closing_keyword_required") and not CLOSING.search(body):
            out.append("no closing line (Closes #n, Fixes #n or Resolves #n)")
        pat = r.get("title_pattern")
        if pat and not re.match(pat, title or ""):
            out.append(f"title does not match {pat}")
    need = rules.get("labels", {}).get("required_one_of") or []
    if need and not set(need) & set(labels):
        out.append("needs one label of: " + ", ".join(need))
    return out


def sweep(rules, merged_prs, issue_state, closed_issues):
    """Lines for merged pull requests whose linked issue is still open, and closed issues keeping a stale label.
    issue_state(n) -> (state, labels)."""
    out = []
    for pr in merged_prs:
        for n in sorted({int(x) for x in CLOSING.findall(pr.get("body") or "")}):
            state, _ = issue_state(n)
            if state == "open":
                out.append(f"pull request #{pr['number']} is merged but issue #{n} is still open")
    stale = set(rules.get("labels", {}).get("remove_when_closed") or [])
    for i in closed_issues:
        for lab in sorted(stale & set(i.get("labels", []))):
            out.append(f"issue #{i['number']} is closed but still labelled {lab}")
    return out


def write_templates(rules, root):
    root, written = Path(root).resolve(), []
    for group in (rules.get("templates") or {}).values():
        for rel, text in group.items():
            target = (root / rel).resolve()
            if root not in target.parents:
                raise ValueError(f"template path leaves the working tree: {rel}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
            written.append(rel)
    return written


def cli_body(forge, root, kind, title, path):
    try:
        body = Path(path).read_text()
    except OSError:
        return 2, "cannot read the body file"
    found = check_item(rules_for(forge, root), kind, title, body, [])
    return (1, "\n".join(found)) if found else (0, "ok")


def _floor(floor_id):
    try:
        floors = json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]
    except (OSError, ValueError, KeyError):
        return None
    return next((f for f in floors if f.get("id") == floor_id), None)


def _forge(f):
    return "gitlab" if f.get("gitlab") in (True, "yes") else "gitea" if f.get("gitea") in (True, "yes") else "github"


def _online(floor_id, f):
    import community
    repo = f.get("gh_repo", "")
    token, why = community.app_token(floor_id)
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not token:
        return None, None, "online check needs a GitHub floor with gh_repo and an app token"

    def get(path):
        data, err = community._api("GET", f"/repos/{repo}{path}", token)
        if err:
            raise RuntimeError(err)
        return data
    return repo, get, ""


def _labels(item):
    return [x["name"] for x in item.get("labels", [])]


def main(argv):
    if len(argv) < 2 or argv[0] not in ("check", "sweep", "templates") or not re.fullmatch(r"[\w][\w.-]*", argv[1]):
        print(__doc__)
        return 2
    cmd, floor_id, rest = argv[0], argv[1], argv[2:]
    f = _floor(floor_id)
    if not f:
        print("unknown floor")
        return 2
    import board
    root, forge = board.root_of(f), _forge(f)
    rules = rules_for(forge, root)
    if cmd == "templates":
        if not root:
            print("this floor has no working tree here")
            return 1
        print("\n".join(write_templates(rules, root)))
        return 0
    try:
        if cmd == "check" and "--body-file" in rest:
            kind = "issue" if "--issue" in rest else "pr"
            title = rest[rest.index("--title") + 1] if "--title" in rest else ""
            code, msg = cli_body(forge, root, kind, title, rest[rest.index("--body-file") + 1])
        elif cmd == "check" and len(rest) == 2 and rest[0] in ("--pr", "--issue") and rest[1].isdigit():
            _, get, why = _online(floor_id, f)
            if not get:
                print(why)
                return 1
            kind = "pr" if rest[0] == "--pr" else "issue"
            item = get(f"/{'pulls' if kind == 'pr' else 'issues'}/{rest[1]}")
            found = check_item(rules, kind, item.get("title", ""), item.get("body") or "", _labels(item))
            code, msg = (1, "\n".join(found)) if found else (0, "ok")
        elif cmd == "sweep" and not rest:
            _, get, why = _online(floor_id, f)
            if not get:
                print(why)
                return 1
            prs = [p for p in get("/pulls?state=closed&per_page=30") if p.get("merged_at")]
            closed = [{"number": i["number"], "labels": _labels(i)} for i in get("/issues?state=closed&per_page=30") if "pull_request" not in i]

            def state(n):
                i = get(f"/issues/{n}")
                return i.get("state", ""), _labels(i)
            found = sweep(rules, prs, state, closed)
            code, msg = 0, "\n".join(found) or "ok"
        else:
            print(__doc__)
            return 2
    except RuntimeError as e:
        print(str(e))
        return 1
    print(msg)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
