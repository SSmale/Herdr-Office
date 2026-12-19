#!/usr/bin/env python3
"""The community manager's drafts, and the Send button behind them.

  community.py list <floor id>             prints the floor's drafts as JSON
  community.py send <floor id> <file> [hash]  posts one draft as a comment, under the floor's GitHub App only

A draft is `state/<floor>/community/<name>.md`: the item's link on the first line, the reply below it. A sent draft moves
to `community/sent/`. The post uses the token of the floor's `app_token` reference in floors.json (a keychain or 1Password
reference, like `gh_token`), never the human's own login; without it nothing is posted. The token is never printed.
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
LINK = re.compile(r"^https://github\.com/([\w.-]+/[\w.-]+)/(?:issues|pull)/(\d+)/?$")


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
    return {"hash": digest(reply), "file": Path(path).name, "link": lines[0].strip(), "reply": reply, "repo": m.group(1), "number": int(m.group(2))}


def drafts(floor_dir):
    out = []
    for p in sorted((Path(floor_dir) / "community").glob("*.md")):
        d = parse(p)
        if d:
            out.append(d)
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


def app_token(floor):
    import ghtoken
    token, warn = ghtoken.resolve(ghtoken.reference(floor, key="app_token"))
    return token, warn


def main(argv):
    if len(argv) >= 2 and not re.fullmatch(r"[\w.-]+", argv[1]) or (len(argv) >= 2 and argv[1].startswith(".")):
        print("not a floor id")
        return 2
    if len(argv) == 2 and argv[0] == "list":
        print(json.dumps(drafts(FACTORY / "state" / argv[1])))
        return 0
    if len(argv) in (3, 4) and argv[0] == "send":
        ok, msg = send(FACTORY / "state" / argv[1], argv[2], lambda: app_token(argv[1]), seen=argv[3] if len(argv) == 4 else None)
        print(msg)
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
