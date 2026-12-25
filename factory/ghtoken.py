#!/usr/bin/env python3
"""Turns a floor's `gh_token` reference from floors.json into a GitHub token.

  ghtoken.py --has <floor id>  prints yes when the floor has a reference
  ghtoken.py --merge <floor id>  the same for `merge_token`, which opens and merges the floor's pull requests
  ghtoken.py --has-glab <floor id>  prints yes when the floor has a `glab_token` reference (GitLab)
  ghtoken.py --glab <floor id>  prints that GitLab token
  ghtoken.py <floor id>   prints the token on stdout (for start-floor.sh to capture, never to show)
                          prints a plain warning on stderr and nothing on stdout when it cannot resolve.
A floor with no key prints nothing and no warning: gh-env.sh then gives it no login at all, never the human's.
The token is never written to a file or log, and never put in a warning.
"""
import base64
import json
import os
import re
import subprocess
import time
import urllib.request
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parent


def _run(argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=60)


def resolve(ref, run=_run):
    """(token, warning). No reference: ("", ""). Not resolving: ("", why), the why never holding the token."""
    if not ref:
        return "", ""
    if ref.startswith("keychain:") and len(ref) > len("keychain:"):
        argv = ["security", "find-generic-password", "-w", "-s", ref[len("keychain:"):]]
    elif ref.startswith("op://"):
        argv = ["op", "read", ref]
    else:
        return "", 'the token reference must be "keychain:<service>" or "op://vault/item/field"'
    try:
        done = run(argv)
    except (OSError, subprocess.SubprocessError):
        return "", f"could not run {argv[0]} to read the token"
    token = (done.stdout or "").strip()
    if done.returncode != 0 or not token:
        return "", f"{argv[0]} found no token for {ref}"
    return token, ""


def read_key(ref, run=_run):
    """(private key text, warning) from a keychain or 1Password reference. The keychain may hand back a
    multi-line secret as hex; that is decoded."""
    text, warn = resolve(ref, run)
    if text and "-----BEGIN" not in text:
        try:
            text = bytes.fromhex(text).decode()
        except ValueError:
            pass
    return text, warn


def _b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _sign(pem, data):
    """RS256 signature by openssl. The key goes through a pipe, never a file or the command line."""
    import os
    r, w = os.pipe()
    try:
        os.write(w, pem.encode())
        os.close(w)
        done = subprocess.run(["openssl", "dgst", "-sha256", "-sign", f"/dev/fd/{r}"], input=data,
                              capture_output=True, timeout=30, pass_fds=(r,))
    finally:
        os.close(r)
    if done.returncode != 0 or not done.stdout:
        raise OSError("openssl could not sign")
    return done.stdout


RIGHTS = {"issues": "write", "pull_requests": "write"}  # all the community manager's post needs
CACHE_SECONDS = 50 * 60


def _fetch(url, jwt):
    req = urllib.request.Request(url, data=json.dumps({"permissions": RIGHTS}).encode(), method="POST", headers={
        "Authorization": f"Bearer {jwt}", "Accept": "application/vnd.github+json", "User-Agent": "factory",
        "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.load(resp)
            return (data.get("token", "") if isinstance(data, dict) else ""), ""
    except urllib.error.HTTPError as e:
        return "", f"GitHub refused the app key (HTTP {e.code}); check app_id, app_installation and the key"
    except (OSError, ValueError):
        return "", "could not reach GitHub to get an app token"


def mint(app_id, installation, pem, signer=_sign, fetch=_fetch, now=None):
    """(fresh installation token, warning). Signs a 10 minute app JWT with the key and trades it for a one hour
    token. Neither the key nor the JWT is ever put in a warning."""
    if not re.fullmatch(r"\d+", str(app_id)) or not re.fullmatch(r"\d+", str(installation)):
        return "", "app_id and app_installation must be numbers"
    now = int(time.time() if now is None else now)
    head = _b64(json.dumps({"alg": "RS256", "typ": "JWT"}, separators=(",", ":")).encode())
    body = _b64(json.dumps({"iat": now - 60, "exp": now + 540, "iss": str(app_id)}, separators=(",", ":")).encode())
    try:
        sig = signer(pem, f"{head}.{body}".encode())
    except (OSError, subprocess.SubprocessError):
        return "", "could not sign with the app key (is openssl there and the key a PEM?)"
    token, warn = fetch(f"https://api.github.com/app/installations/{installation}/access_tokens",
                        f"{head}.{body}.{_b64(sig)}")
    return (token, "") if token else ("", warn or "GitHub gave no token")


def _cache_file(floor, cache_dir):
    return Path(cache_dir or FACTORY / "state") / f"app-token-{floor}.json"


def _cached(floor, inst, cache_dir, now):
    """(token, expires at) from a cache file made by this installation and under 50 minutes old, else ("", 0)."""
    try:
        d = json.load(open(_cache_file(floor, cache_dir)))
        token, born = d["token"], int(d["minted"])
        if d["installation"] == str(inst) and isinstance(token, str) and token and 0 <= now - born < CACHE_SECONDS:
            return token, born + CACHE_SECONDS
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return "", 0


def _store(floor, inst, token, cache_dir, now):
    """Mode 600 from the first byte, under state/, never in the repository. A failure just means no cache."""
    path = _cache_file(floor, cache_dir)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump({"token": token, "minted": int(now), "installation": str(inst)}, f)
        os.replace(tmp, path)
    except OSError:
        pass


def app_token(floor, path=None, run=_run, signer=_sign, fetch=_fetch, cache_dir=None, now=None):
    """The floor's GitHub App token. With `app_key` (a keychain/op reference to the app's .pem) plus `app_id` and
    `app_installation` in floors.json one is minted and kept for 50 minutes (mode 600, under state/); else the
    pasted `app_token` reference."""
    key_ref = reference(floor, path, key="app_key")
    if not key_ref:
        return resolve(reference(floor, path, key="app_token"), run)
    app_id, inst = reference(floor, path, key="app_id"), reference(floor, path, key="app_installation")
    if not app_id or not inst:
        return "", "app_key needs app_id and app_installation too"
    now = int(time.time() if now is None else now)
    if re.fullmatch(r"[\w.-]+", floor):
        token, _ = _cached(floor, inst, cache_dir, now)
        if token:
            return token, ""
    pem, warn = read_key(key_ref, run)
    if not pem:
        return "", warn
    token, warn = mint(app_id, inst, pem, signer, fetch, now)
    if token and re.fullmatch(r"[\w.-]+", floor):
        _store(floor, inst, token, cache_dir, now)
    return token, warn


def status(floor, path=None, cache_dir=None, now=None):
    """One line for `community.py check`: what is set, what is missing, when the cached token ends. Never the key."""
    if not reference(floor, path, key="app_key"):
        return "app_key not set; using app_token" if reference(floor, path, key="app_token") else "no app_key or app_token set"
    ids = {k: reference(floor, path, key=k) for k in ("app_id", "app_installation")}
    gone = [k for k, v in ids.items() if not v]
    if gone:
        return "missing: " + ", ".join(gone)
    now = int(time.time() if now is None else now)
    token, end = _cached(floor, ids["app_installation"], cache_dir, now) if re.fullmatch(r"[\w.-]+", floor) else ("", 0)
    cache = f"cached token expires in {max(0, (end - now) // 60)} minutes" if token else "no cached token (one is made on use)"
    return f"app_id {ids['app_id']}, installation {ids['app_installation']}, key set; {cache}"


def reference(floor, path=None, key="gh_token"):
    try:
        floors = json.load(open(path or FACTORY / "my" / "floors.json"))["floors"]
    except (OSError, ValueError, KeyError):
        return ""
    return next((f for f in floors if f.get("id") == floor), {}).get(key) or ""


def main(floor, path=None, run=_run, key="gh_token"):
    token, warning = resolve(reference(floor, path, key), run)
    if warning:
        what = "GitLab" if key == "glab_token" else "GitHub"
        print(f"{floor}: no {what} token ({warning}); the floor starts with no {what} login", file=sys.stderr)
    if token:
        sys.stdout.write(token)
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--has":  # prints yes when the floor has a reference
        print("yes" if reference(sys.argv[2]) else "")
        sys.exit(0)
    if len(sys.argv) == 3 and sys.argv[1] == "--has-glab":
        print("yes" if reference(sys.argv[2], key="glab_token") else "")
        sys.exit(0)
    if len(sys.argv) == 3 and sys.argv[1] == "--glab":
        sys.exit(main(sys.argv[2], key="glab_token"))
    if len(sys.argv) == 3 and sys.argv[1] == "--merge":  # the write token, for the manager and public.py
        sys.exit(main(sys.argv[2], key="merge_token"))
    sys.exit(main(sys.argv[1]) if len(sys.argv) == 2 else 2)
