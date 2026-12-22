#!/usr/bin/env python3
"""The community manager's drafts, and the Send button behind them.

  community.py list <floor id>             prints the floor's drafts as JSON
  community.py check <floor id>            says whether the floor's app token works and which repositories it reaches (posts nothing)
  community.py send <floor id> <file> [hash]  posts one draft as a comment, under the floor's GitHub App only

A draft is `state/<floor>/community/<name>.md`: the item's link on the first line, the reply below it. A sent draft moves
to `community/sent/`. The post uses the token of the floor's `app_token` reference in floors.json (a keychain or 1Password
reference, like `gh_token`), or minted fresh each time from `app_key`, `app_id` and `app_installation`, never the human's own login; without it nothing is posted. The token is never printed.
"""
import hashlib
import json
import re
import sys
import urllib.error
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
        ok, msg = check(lambda: app_token(argv[1]))
        print(msg)
        return 0 if ok else 1
    if len(argv) in (3, 4) and argv[0] == "send":
        ok, msg = send(FACTORY / "state" / argv[1], argv[2], lambda: app_token(argv[1]), seen=argv[3] if len(argv) == 4 else None)
        print(msg)
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
