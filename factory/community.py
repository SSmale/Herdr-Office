#!/usr/bin/env python3
"""The community manager's drafts, and the Send button behind them.

  community.py list <floor id>             prints the floor's drafts as JSON
  community.py check <floor id>            says whether the floor's app token works and which repositories it reaches (posts nothing)
  community.py send <floor id> <file> [hash]  posts one draft as a comment, under the floor's GitHub App only
  community.py list-labels <floor id>      prints the labels of the floor's own repository
  community.py label <floor id> <number> add|remove <label>   sets one existing label on an issue or pull request
  community.py create-label <floor id> <label> [color]        makes one new label (color: six hex digits)
  community.py autopost <floor id>         floors with `community_autopost: true` only: posts every waiting draft, as `send` does
  community.py close <floor id> <number> --reason "<text>"   same floors only: comments the reason, then closes one open issue (never a pull request)

The label commands work on the floor's own repository only (`gh_repo` in floors.json), never one named on the command line,
and each call (refusals too) adds a line to `state/<floor>/community/audit.log`. Nothing else is edited: no deleting.
The floor setting `community_autopost` (floors.json, default off) switches on autopost and close; off, drafts stay drafts and close refuses.

A draft is `state/<floor>/community/<name>.md`: the item's link on the first line, the reply below it. A sent draft moves
to `community/sent/`. The post uses the token of the floor's `app_token` reference in floors.json (a keychain or 1Password
reference, like `gh_token`), or minted fresh each time from `app_key`, `app_id` and `app_installation`, never the human's own login; without it nothing is posted. The token is never printed.
"""
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(FACTORY))  # the panel runs this with -I, which leaves it out
LINK = re.compile(r"^https://github\.com/([\w.-]+/[\w.-]+)/(issues|pull)/(\d+)/?$")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kw):  # never forward the token to another address
        return None


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def parse(path):
    lines = Path(path).read_text().split("\n")
    m = LINK.match(lines[0].strip()) if lines else None
    if not m or any(part in (".", "..") for part in m.group(1).split("/")):
        return None
    reply = "\n".join(lines[1:]).strip()
    return {"hash": digest(reply), "file": Path(path).name, "link": lines[0].strip(), "reply": reply, "repo": m.group(1), "number": int(m.group(3)), "kind": "pull request" if m.group(2) == "pull" else "issue"}


def drafts(floor_dir):
    out = []
    for p in sorted((Path(floor_dir) / "community").glob("*.md")):
        d = parse(p)
        if d:
            out.append(d)
    return out


def count(floor_dir):
    """How many drafts wait for Send on a floor (the files themselves; Send moves one to sent/)."""
    return len(drafts(floor_dir))


def waiting(state, floors=None):
    """{floor: n} for every floor under `state` with at least one draft waiting (only `floors` if given)."""
    out = {}
    for d in sorted(Path(state).glob("*/community")):
        n = count(d.parent)
        if n and (floors is None or d.parent.name in floors):
            out[d.parent.name] = n
    return out


def post(repo, number, body, token):
    """Comment on the item as whoever owns the token; "" when it worked, else a short reason (never the token)."""
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/issues/{number}/comments",
        data=json.dumps({"body": body}).encode(),
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "Content-Type": "application/json", "User-Agent": "factory"},
        method="POST")
    try:
        urllib.request.build_opener(_NoRedirect).open(req, timeout=30).read()
        return ""
    except urllib.error.HTTPError as e:
        return f"GitHub refused the post (HTTP {e.code})"
    except (OSError, ValueError):
        return "could not reach GitHub"


def send(floor_dir, name, get_token, poster=post, seen=None):
    """(ok, message). Posts one draft and moves it to sent/; any failure leaves the draft where it is.
    `seen` is the hash of the reply the human read: a draft edited since is refused."""
    if "/" in name or name.startswith(".") or not name.endswith(".md"):
        return False, "not a draft name"
    path = Path(floor_dir) / "community" / name
    d = parse(path) if path.is_file() else None
    if not d:
        return False, f"{name} is not a draft with a GitHub link on its first line"
    if not d["reply"]:
        return False, f"{name} has no reply text"
    if seen is not None and seen != d["hash"]:
        return False, f"{name} changed since you read it; open Drafts again and read it first"
    token, why = get_token()
    if not token:
        return False, f"No GitHub App token for this floor ({why or 'no app_token reference'}); nothing was posted"
    (path.parent / "sent").mkdir(exist_ok=True)
    done = path.parent / "sent" / name
    path.rename(done)  # moved first: if this fails nothing is posted, and a post can never be repeated
    err = poster(d["repo"], d["number"], d["reply"], token)
    if err:
        done.rename(path)
        return False, err.replace(token, "***")
    return True, f"Posted to {d['repo']}#{d['number']}"


def repos(token):
    """(repository names the app token reaches, ""), or ([], short reason). Never holds the token."""
    req = urllib.request.Request("https://api.github.com/installation/repositories?per_page=100",
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": "factory"})
    try:
        data = json.load(urllib.request.build_opener(_NoRedirect).open(req, timeout=30))
        return [r["full_name"] for r in data.get("repositories", [])], ""
    except urllib.error.HTTPError as e:
        return [], f"GitHub refused the token (HTTP {e.code}); an installation token lasts one hour"
    except (OSError, ValueError, KeyError, TypeError):
        return [], "could not reach GitHub"


def check(get_token, lister=repos):
    """(ok, message): the app token is read and tried against GitHub; nothing is posted."""
    token, why = get_token()
    if not token:
        return False, f"No GitHub App token for this floor ({why or 'no app_token reference'})"
    cut = ' (token is exactly 128 characters, probably cut short: store it with -w "$(pbpaste)")' if len(token) == 128 else ""
    names, err = lister(token)
    if err:
        return False, err.replace(token, "***") + cut
    return True, "App token works for: " + (", ".join(names) or "no repository (install the app on one)") + cut


LABEL = re.compile(r"[A-Za-z0-9][\w:.-]{0,49}")
COLOR = re.compile(r"[0-9a-fA-F]{6}")


def _api(method, path, token, body=None):
    """(parsed JSON or None, "") when it worked, else (None, short reason). Never holds the token in the reason."""
    req = urllib.request.Request(
        "https://api.github.com" + path, data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "Content-Type": "application/json", "User-Agent": "factory"},
        method=method)
    try:
        raw = urllib.request.build_opener(_NoRedirect).open(req, timeout=30).read()
        return (json.loads(raw) if raw else None), ""
    except urllib.error.HTTPError as e:
        return None, f"GitHub refused (HTTP {e.code})"
    except (OSError, ValueError):
        return None, "could not reach GitHub"


def audit(floor_dir, number, action, name, result, now=None):
    """One line per call in community/audit.log: `time number action label ok|refused: why`."""
    log = Path(floor_dir) / "community" / "audit.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(now or time.time()))} {number} {action} {name} {result}\n")


def labels_today(floor_dir, now=None):
    """How many label calls worked today (refusals are logged, not counted)."""
    log = Path(floor_dir) / "community" / "audit.log"
    if not log.is_file():
        return 0
    day = time.strftime("%Y-%m-%d", time.localtime(now or time.time()))
    return sum(1 for l in log.read_text().splitlines() if l.startswith(day) and l.endswith(" ok") and l.split()[2:3] and l.split()[2] in ("add", "remove", "create"))


def labels_waiting(state, floors, now=None):
    """{floor: n} of label calls today, for the floors given that made any."""
    out = {}
    for f in sorted(floors):
        n = labels_today(Path(state) / f, now)
        if n:
            out[f] = n
    return out


def _names(repo, token, api):
    data, err = api("GET", f"/repos/{repo}/labels?per_page=100", token)
    if err:
        return None, err
    return [x["name"] for x in data or [] if isinstance(x, dict) and "name" in x], ""


def list_labels(repo, token, api=_api):
    names, err = _names(repo, token, api)
    return (False, err) if err else (True, "\n".join(names) or "no labels")


def label(floor_dir, repo, number, action, name, token, api=_api, now=None):
    """(ok, message). Adds or removes one label that the repository already has; any refusal is logged and calls nothing."""
    def refuse(why):
        audit(floor_dir, number, action, name, "refused: " + why, now)
        return False, why
    if not str(number).isdigit() or action not in ("add", "remove") or not LABEL.fullmatch(name):
        return refuse("expected: label <floor> <number> add|remove <label> (a label is letters, digits, : . _ -, up to 50)")
    names, err = _names(repo, token, api)
    if err:
        return refuse(err.replace(token, "***"))
    if name not in names:
        return refuse(f"{name} is not a label of {repo}; only create-label makes one")
    if action == "add":
        _, err = api("POST", f"/repos/{repo}/issues/{number}/labels", token, {"labels": [name]})
    else:
        _, err = api("DELETE", f"/repos/{repo}/issues/{number}/labels/{urllib.parse.quote(name, safe='')}", token)
    if err:
        return refuse(err.replace(token, "***"))
    audit(floor_dir, number, action, name, "ok", now)
    return True, f"{'Added' if action == 'add' else 'Removed'} {name} on {repo}#{number}"


def create_label(floor_dir, repo, name, color, token, api=_api, now=None):
    """(ok, message). Makes one label that does not exist yet."""
    def refuse(why):
        audit(floor_dir, "-", "create", name, "refused: " + why, now)
        return False, why
    if not LABEL.fullmatch(name) or color and not COLOR.fullmatch(color):
        return refuse("expected: create-label <floor> <label> [six hex digits] (a label is letters, digits, : . _ -, up to 50)")
    names, err = _names(repo, token, api)
    if err:
        return refuse(err.replace(token, "***"))
    if name.lower() in (n.lower() for n in names):
        return refuse(f"{name} already exists in {repo}")
    _, err = api("POST", f"/repos/{repo}/labels", token, {"name": name, "color": (color or "ededed").lower()})
    if err:
        return refuse(err.replace(token, "***"))
    audit(floor_dir, "-", "create", name, "ok", now)
    return True, f"Created {name} in {repo}"


def floor_repo(floor, path=None):
    """The floor's own repository (`gh_repo` in floors.json), or ""."""
    try:
        floors = json.loads((path or FACTORY / "my" / "floors.json").read_text())["floors"]
    except (OSError, ValueError, KeyError):
        return ""
    return next((f.get("gh_repo", "") for f in floors if f.get("id") == floor), "")


def autopost_on(floor, path=None):
    """True only when the floor's `community_autopost` is the JSON value true (the one place it is read)."""
    try:
        floors = json.loads((path or FACTORY / "my" / "floors.json").read_text())["floors"]
    except (OSError, ValueError, KeyError):
        return False
    return any(f.get("id") == floor and f.get("community_autopost") is True for f in floors)


def autopost(floor_dir, on, get_token, poster=post):
    """[(draft, ok, message)] for every waiting draft posted through `send`; nothing at all when the setting is off."""
    if not on:
        return []
    return [(d["file"], *send(floor_dir, d["file"], get_token, poster)) for d in drafts(floor_dir)]


def close(floor_dir, repo, number, reason, token, on, api=_api, poster=post):
    """(ok, message). Comments the reason, then closes one open issue of the floor's repository; every refusal is logged."""
    def refuse(why):
        audit(floor_dir, number, "close", "-", "refused: " + why)
        return False, why
    if not on:
        return refuse("community_autopost is off for this floor")
    if not str(number).isdigit() or not reason.strip():
        return refuse("expected: close <floor> <number> --reason \"<text>\"")
    item, err = api("GET", f"/repos/{repo}/issues/{number}", token)
    if err:
        return refuse(err.replace(token, "***"))
    item = item or {}
    if "pull_request" in item:
        return refuse(f"#{number} is a pull request; only issues are closed")
    if item.get("state") != "open":
        return refuse(f"#{number} is not open")
    err = poster(repo, int(number), reason.strip(), token)
    if not err:
        _, err = api("PATCH", f"/repos/{repo}/issues/{number}", token, {"state": "closed", "state_reason": "completed"})
    if err:
        return refuse(err.replace(token, "***"))
    audit(floor_dir, number, "close", "-", "ok")
    return True, f"Closed {repo}#{number}"


def run_labels(argv):
    """The three label commands; (exit code, line)."""
    floor, rest, cmd = argv[1], argv[2:], argv[0]
    repo = floor_repo(floor)
    fd = FACTORY / "state" / floor
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        return 1, "this floor has no gh_repo"
    token, why = app_token(floor)
    if not token:
        return 1, f"No GitHub App token for this floor ({why or 'no app_token reference'})"
    if cmd == "list-labels" and not rest:
        ok, msg = list_labels(repo, token)
    elif cmd == "label" and len(rest) == 3:
        ok, msg = label(fd, repo, rest[0], rest[1], rest[2], token)
    elif cmd == "create-label" and len(rest) in (1, 2):
        ok, msg = create_label(fd, repo, rest[0], rest[1] if len(rest) == 2 else "", token)
    else:
        return 2, __doc__
    return (0 if ok else 1), msg


def app_token(floor):
    import ghtoken
    return ghtoken.app_token(floor)


def main(argv):
    if len(argv) >= 2 and not re.fullmatch(r"[\w.-]+", argv[1]) or (len(argv) >= 2 and argv[1].startswith(".")):
        print("not a floor id")
        return 2
    if len(argv) == 2 and argv[0] == "list":
        print(json.dumps(drafts(FACTORY / "state" / argv[1])))
        return 0
    if len(argv) == 2 and argv[0] == "check":
        import ghtoken
        ok, msg = check(lambda: app_token(argv[1]))
        print(msg)
        print(ghtoken.status(argv[1]))
        return 0 if ok else 1
    if len(argv) in (3, 4) and argv[0] == "send":
        ok, msg = send(FACTORY / "state" / argv[1], argv[2], lambda: app_token(argv[1]), seen=argv[3] if len(argv) == 4 else None)
        print(msg)
        return 0 if ok else 1
    if argv and argv[0] == "autopost" and len(argv) == 2:
        out = autopost(FACTORY / "state" / argv[1], autopost_on(argv[1]), lambda: app_token(argv[1]))
        print("\n".join(f"{n}: {m}" for n, _, m in out) or "nothing posted (setting off, or no drafts)")
        return 0 if all(ok for _, ok, _ in out) else 1
    if argv and argv[0] == "close" and len(argv) == 5 and argv[3] == "--reason":
        repo, fd = floor_repo(argv[1]), FACTORY / "state" / argv[1]
        token, why = app_token(argv[1]) if repo else ("", "")
        if not token:
            print("this floor has no gh_repo or GitHub App token")
            return 1
        ok, msg = close(fd, repo, argv[2], argv[4], token, autopost_on(argv[1]))
        print(msg)
        return 0 if ok else 1
    if argv and argv[0] in ("label", "create-label", "list-labels") and len(argv) >= 2:
        code, msg = run_labels(argv)
        print(msg)
        return code
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
