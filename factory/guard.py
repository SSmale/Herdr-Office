#!/usr/bin/env python3
"""PreToolUse hook for agents: refuses push, merge, deploy and deletion outside the floor rules, and Opus over its cap.

Exit 2 blocks the command and shows the agent why. A guard rail, not a sandbox: it reads the command text, so a
script that hides a push gets past it. Protect `main` on the server as well.
"""
import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves it out
import budget
import holding
import permit
import say  # noqa: E402
import signoff

HC = os.path.expanduser("~/.local/bin/hc")
FACTORY = Path(__file__).resolve().parent
MAIN = {"main", "master"}
DEPLOY = re.compile(r"\bargocd app (sync|set|delete|rollback|patch)|RENDER_DEPLOY_HOOK|api\.render\.com|\b(terraform|tofu) (apply|destroy)\b|\bkubectl (apply|delete|rollout|set)\b"
                    r"|\bhelm (install|upgrade|uninstall)\b|\bdocker (image )?push\b|\bmake [\w-]*deploy|\b(flyctl|fly) deploy\b")


# test databases the caretaker may delete (the human, 2026-12-31): named in full, so no variable, glob or second command fits
TEST_VOLUMES = re.compile(r"docker volume rm( (-f|--force))?( (budget-dev-[\w.-]*qa-data|budget-mgr-[\w.-]*-data|budget-(dev|qa|ux)-\d+[a-z]*-data))+")


def destroys(words, i):
    """Whether the command at words[i] deletes data only the human may delete."""
    name, args = os.path.basename(words[i]), words[i + 1:]
    if name == "docker":
        return args[:1] == ["volume"] and args[1:2] in (["rm"], ["remove"], ["prune"]) or args[:2] == ["system", "prune"]
    if name == "go":
        return args[:1] == ["clean"] and "-modcache" in args
    return name == "clean.sh" and "--yes" in args


def deploys(name, args):
    verbs = {"kubectl": {"apply", "delete", "rollout", "set"}, "terraform": {"apply", "destroy"}, "tofu": {"apply", "destroy"},
             "helm": {"install", "upgrade", "uninstall"}}
    return bool(verbs.get(name, set()) & set(args))


def without_repo(args):
    """gh and glab arguments with the repository option taken out, however it is spelt."""
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
        elif a in ("-R", "--repo"):
            skip = True
        elif not (a.startswith("--repo=") or a.startswith("-R")):
            out.append(a)
    return out


def publishes(name, args):
    """Whether the command sends anything others will see."""
    if name == "git":
        return "push" in args
    if name in ("gh", "glab"):
        area, verb = (without_repo(args) + ["", ""])[:2]
        return area in ("pr", "mr", "issue", "release", "gist", "run", "workflow", "ci") and verb not in ("", "list", "view", "diff", "status", "checks", "checkout")
    return False


def base_ok(base, protected):
    """No `protected` list: only main. With one (a floor's own branches), any base but those and the usual defaults."""
    return base == "main" if not protected else bool(base) and base not in (*protected, "main", "master")


def opens_pr(name, args, repo, protected=()):
    """gh pr create on the one repository, from a named branch into main (with a protected list: into any branch, the protected ones too; only merging is held back)."""
    if name != "gh" or args[:2] != ["pr", "create"]:
        return False
    def value(flag):
        return args[args.index(flag) + 1] if flag in args and args.index(flag) + 1 < len(args) else None
    return value("-R") == repo and (bool(value("--base")) if protected else value("--base") == "main") and value("--head") not in (None, "main", "master") and not any(a.startswith(("--repo", "--web")) for a in args)


MR_FLAGS = {"-s": "source", "--source-branch": "source", "-b": "target", "--target-branch": "target", "-R": "repo",
            "-t": None, "--title": None, "-d": None, "--description": None, "-l": None, "--label": None}
MR_SWITCHES = {"-f", "--fill", "-y", "--yes", "--draft", "--remove-source-branch"}


def opens_mr(name, args, repo):
    """glab mr create on the one project, from a named branch into main: those flags only, none that reaches elsewhere."""
    if name != "glab" or args[:2] != ["mr", "create"] or not repo:
        return False
    got, rest = {}, args[2:]
    while rest:
        a, rest = rest[0], rest[1:]
        if a in MR_SWITCHES:
            continue
        if a not in MR_FLAGS or not rest:
            return False
        if MR_FLAGS[a]:
            got[MR_FLAGS[a]] = rest[0]
        rest = rest[1:]
    return got.get("repo") == repo and got.get("target") == "main" and got.get("source") not in (None, "", "main", "master")


SECRET_VAR = re.compile(r"\$\{?(GH_TOKEN|GITHUB_TOKEN)\b")
READERS = {"cat", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg", "sed", "awk", "jq", "bat", "od", "xxd", "strings", "cp", "mv", "tee", "nl"}


LOGIN_DIR = re.compile(r"\.config/(gh|glab-cli)\b|Application(\\? |%20)Support/glab-cli\b|(^|/)(gh|glab-cli)/(hosts|config)\.ya?ml|\bXDG_CONFIG_HOME\b.*\b(gh|glab-cli)\b"
                       r"|\.config/\S*[*?\[{]|(^|/)g[^/\s]*[*?\[][^/\s]*/(hosts|config)")
LOGIN_NAME = re.compile(r"\b(gh:github\.com|glab(-cli)?\b)")
LOGIN_READERS = {"vim", "vi", "nvim", "nano", "emacs", "pbcopy", "source", ".", "open", "code", "view", "ls", "tar", "zip", "ditto", "rsync", "find", "stat", "file", "base64", "diff", "head", "scp"}


APP_TOKEN_WHY = "a floor's app token is not read by agents"
APP_TOKEN_SAMPLE = "app-token-x.json"  # what state/app-token-<floor>.json looks like, for glob matching
APP_TOKEN_READERS = (READERS | LOGIN_READERS) - {"ls", "stat", "file", "find"}  # these list names, they do not show contents


def names_app_token(arg):
    """True when this word names state/app-token-<floor>.json, or is a glob that would match it."""
    a = re.sub(r"[\\'\"]", "", str(arg)).lstrip("<>")
    if "app-token" in a:
        return True
    base = os.path.basename(a.rstrip("/"))
    if re.search(r"[*?\[{]", base):
        folders = os.path.dirname(a.rstrip("/")).split("/")  # a glob in a plain folder that is not state or .. cannot reach state/
        if a.startswith("/"):
            folders = [f for f in folders if f]  # the leading slash is not a folder: /home/x/tickets/* cannot reach state/
        if not (any(re.search(r"[*?\[{]", f) for f in folders) or (folders[-1] if folders else "") in ("", ".", "..", "state", "~")):
            return False  # the token sits directly in state/, so state/herdr/shots/* cannot reach it
        return any(fnmatch.fnmatchcase(APP_TOKEN_SAMPLE, b) for b in [base] + [b for b in re.split(r"[{},]", base) if b])
    return False


def read_refusal(path):
    """Why the Read tool may not open this file (the human's gh or glab login, a floor's app token), or None."""
    p = os.path.expanduser(str(path))
    if re.search(r"(^|/)app-token-[^/]*\.json$", os.path.normpath(p)) or names_app_token(p) and "/" in p:
        return APP_TOKEN_WHY
    return "the human's gh and glab login is not read by agents" if LOGIN_DIR.search(p) or re.search(r"\.config/(gh|glab-cli)/?$|Application Support/glab-cli/?$", p) else None


def reads_secret(words, i):
    """Why the command at words[i] would show a GitHub token or where floors keep theirs, or None."""
    name, args = os.path.basename(words[i]), words[i + 1:]
    plain = [a for a in args if not a.startswith("-")]
    if i and name in ("env", "printenv") and os.path.basename(words[0]) in ("grep", "egrep", "fgrep") and not any(
            set(w) & set("<>(") for w in words[1:i]):  # <(env) does run it
        return None  # the word being searched for, not a command
    if name == "printenv" or name == "env" and not [a for a in args if not a.startswith("-") and "=" not in a]:
        return "the environment holds a GitHub token and is not printed"
    if name == "export" and "-p" in args or name in ("declare", "typeset") and "-x" in args and not plain:
        return "the environment holds a GitHub token and is not printed"
    if name in ("echo", "printf") and any(SECRET_VAR.search(a) for a in args):
        return "a GitHub token is not printed"
    if name == "gh" and without_repo(args)[:2] == ["auth", "token"] or name == "gh" and without_repo(args)[:2] == ["auth", "status"] and any(
            a in ("-t", "--show-token") for a in args):
        return "a GitHub token is not printed"
    if name == "glab" and (without_repo(args)[:2] == ["auth", "status"] and any(a in ("-t", "--show-token") for a in args)
                           or [a for a in args if not a.startswith("-")][:3] == ["config", "get", "token"]):
        return "a GitLab token is not printed"
    if name == "unset" and any(a in ("GH_CONFIG_DIR", "GLAB_CONFIG_DIR") for a in args) or name in ("export", "env", "declare", "typeset") and any(
            a.startswith(("GH_CONFIG_DIR=", "GLAB_CONFIG_DIR=")) for a in args):
        return "agents keep their own gh and glab config folder, never the human's login"
    if name == "env" and (any(a in ("-i", "-", "--ignore-environment") for a in args) or any(
            re.match(r"-u\s*(GH|GLAB)_CONFIG_DIR|--unset=(GH|GLAB)_CONFIG_DIR", a) for a in args) or any(
            a in ("-u", "--unset") and j + 1 < len(args) and args[j + 1] in ("GH_CONFIG_DIR", "GLAB_CONFIG_DIR") for j, a in enumerate(args))):
        return "agents keep their own gh and glab config folder, never the human's login"
    if name in ("cd", "pushd") and any(LOGIN_DIR.search(a) for a in args):
        return "the human's gh and glab login is not opened by agents"
    if name == "git-credential" or name.startswith("git-credential-") or name == "git" and (
            "credential" in args and any(a in ("fill", "approve", "reject") for a in args) or any(a.startswith("credential-") for a in args)):
        return "git credential helpers return the human's stored token and are not run by agents"
    if re.match(r"(GH|GLAB)_CONFIG_DIR=", words[i]):
        return "agents keep their own gh and glab config folder, never the human's login"
    if any(LOGIN_NAME.search(a) for a in args) and name == "security":
        return "the Keychain is not read by agents"
    if (name in READERS or name in LOGIN_READERS or name in ("python", "python3", "perl", "ruby", "node") and any(a in ("-c", "-e") for a in args)) and any(
            LOGIN_DIR.search(a) for a in args):
        return "the human's gh and glab login is not read by agents"
    if name == "security" and any(a in ("find-generic-password", "find-internet-password", "dump-keychain") for a in args):
        return "the Keychain is not read by agents"
    if name == "op":
        return "1Password is not run by agents"
    if (name in APP_TOKEN_READERS or name in ("python", "python3", "perl", "ruby", "node") and any(a in ("-c", "-e") for a in args)) and any(
            names_app_token(a) for a in args):
        return APP_TOKEN_WHY
    if (name in READERS or name in ("python", "python3", "perl", "ruby", "node") and any(a in ("-c", "-e") for a in args)) and any("floors.json" in a for a in args):
        return "floors.json holds every floor's token reference and is not read by agents"
    if (name in READERS or name in ("python", "python3", "perl", "ruby", "node") and any(a in ("-c", "-e") for a in args)) and any("app-token-" in a for a in args):
        return "a floor's cached GitHub App token is not read by agents"
    return None


HEREDOC = re.compile(r"<<(?!<)-?[ \t]*(['\"\\]?)([A-Za-z_]\w*)['\"]?")


def substitutions(text):
    """What $(...) and backticks would run. Single quotes stop them, unless inside double quotes."""
    i, double = 0, False
    while i < len(text):
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == '"':
            double = not double
        elif c == "'" and not double:
            end = text.find("'", i + 1)
            i = len(text) if end < 0 else end
        elif c == "`":
            end = text.find("`", i + 1)
            end = len(text) if end < 0 else end
            yield text[i + 1:end]
            i = end
        elif text.startswith("$(", i):
            depth, j = 1, i + 2
            while j < len(text) and depth:
                depth += {"(": 1, ")": -1}.get(text[j], 0)
                j += 1
            yield text[i + 2:j - 1 if not depth else j]
            i = j - 1
        i += 1


def uncomment(line, quote):
    """The line without its comment, and the quote still open at its end. # starts one only at the start of a word."""
    i = 0
    while i < len(line):
        c = line[i]
        if c == "\\" and quote != "'":
            i += 2
            continue
        if quote:
            quote = None if c == quote else quote
        elif c in "'\"":
            quote = c
        elif c == "#" and (i == 0 or line[i - 1] in " \t;&|("):
            return line[:i], None
        i += 1
    return line, quote


def pieces(text):
    """The command text without comments and heredoc bodies, and the further texts a shell would run."""
    lines = text.replace("\\\n", " ").split("\n")
    kept, inner, quote, i = [], [], None, 0
    while i < len(lines):
        line, quote = uncomment(lines[i], quote)
        kept.append(line)
        i += 1
        for mark, end in HEREDOC.findall(line):
            body = []
            while i < len(lines) and lines[i].strip() != end:
                body.append(lines[i])
                i += 1
            i += 1
            body = "\n".join(body)
            if re.search(r"(^|[\s;&|/])(ba|z)?sh\b", line):
                inner.append(body)
            elif not mark:
                inner += substitutions(body.replace("'", " ").replace('"', " "))
    kept = "\n".join(kept)
    return kept, inner + list(substitutions(kept))


def commands(text):
    """The simple commands in a shell line, each as a list of words."""
    lexer = shlex.shlex(text.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    words = []
    for word in lexer:
        if word and set(word) <= set(";&|()"):
            yield words
            words = []
        else:
            words.append(word)
    yield words


def signed_off(number, cwd, repo):
    return signoff.signed(repo, number, signoff.latest(repo, number, cwd))


def on_a_request(job, opened):
    """Whether a job ran for a merge request: never main or a tag, where running it again would deploy."""
    ref = job.get("ref")
    if not ref or job.get("tag") or ref in MAIN:
        return False
    return ref.startswith("refs/merge-requests/") or opened(ref)


def runner_fault_on_main(job, head):
    """A job on main that the runner dropped, so the code was never judged; head: the commit main is on now."""
    return (job.get("ref") in MAIN and not job.get("tag") and job.get("status") == "failed"
            and job.get("failure_reason") == "runner_system_failure" and bool(head) and (job.get("commit") or {}).get("id") == head)


def job_retryable(job_id, cwd, repo):
    def get(path):
        out = subprocess.run(["glab", "api", f"projects/{repo.replace('/', '%2F')}/{path}"], cwd=cwd, capture_output=True, text=True, timeout=30)
        return json.loads(out.stdout) if out.returncode == 0 else None

    job = get(f"jobs/{job_id}") or {}
    head = lambda: ((get(f"repository/branches/{job['ref']}") or {}).get("commit") or {}).get("id")
    if not (on_a_request(job, lambda ref: bool(get(f"merge_requests?state=opened&source_branch={quote(ref, safe='')}")))
            or job.get("ref") in MAIN and runner_fault_on_main(job, head())):
        return False
    return first_try(job, get(f"pipelines/{job['pipeline']['id']}/jobs?include_retried=true&per_page=100") or [])


def first_try(job, jobs):
    """Whether the pipeline has run a job of this name only once."""
    return [other["name"] for other in jobs].count(job.get("name")) == 1


def passed(mr, none_ok=False):
    """Whether the request's latest commit may be merged. none_ok: a request without any pipeline counts."""
    head = mr.get("head_pipeline")
    if not head:
        return none_ok
    return head.get("status") == "success" and head.get("sha") == mr.get("sha")


def pipeline_green(number, cwd, repo=None, none_ok=False):
    project = repo.replace("/", "%2F") if repo else ":id"
    out = subprocess.run(["glab", "api", f"projects/{project}/merge_requests/{number}"], cwd=cwd, capture_output=True, text=True, timeout=30)
    if out.returncode:
        return False
    return passed(json.loads(out.stdout), none_ok)


def without_ci(green):
    """For a floor with "no_ci": true (a private repository with no pipeline): a request with none counts, one that exists must still pass."""
    return lambda number, cwd, repo=None, none_ok=False: green(number, cwd, repo, True)



def local_checkouts(floor):
    """The floor's own repositories, when its manager has the standing permission to merge locally."""
    if floor.get("merge") is not True or floor.get("local") is not True or not floor.get("path"):
        return ()
    root = os.path.realpath(os.path.expanduser(floor["path"]))
    return tuple(os.path.join(root, r) for r in floor.get("repos") or ()) or (root,)


def local_merge_form(args, manager, checkouts):
    """On a local-merge floor the manager's one merge: git -C <the floor's checkout> merge --no-edit <branch>. Any other `git -C ... merge` is refused."""
    if not checkouts or "merge" not in args or "-C" not in args:
        return None
    if not manager:
        return "only the floor manager merges, and only with git -C <the floor's checkout> merge --no-edit <branch>"
    if (len(args) == 5 and args[0] == "-C" and args[2:4] == ["merge", "--no-edit"] and os.path.realpath(os.path.expanduser(args[1])) in checkouts
            and re.fullmatch(r"[A-Za-z0-9_][\w./-]*", args[4]) and ".." not in args[4]):
        return None
    return "merge with exactly: git -C <the floor's own checkout> merge --no-edit <branch name>"


def git(args, manager, may_force=False, checkouts=()):
    why = local_merge_form(args, manager, checkouts)
    if why:
        return why
    while args and args[0].startswith("-"):
        if args[0] == "--config-env" or args[0].startswith("--config-env=") or args[0] == "-c" and args[1:2] and args[1].startswith("alias."):
            return "no aliases or config from the environment"
        args = args[2:] if args[0] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix") else args[1:]
    if args[:1] == ["config"] and any(a.startswith("alias.") for a in args[1:]):
        return "no git aliases"
    if args[:1] == ["send-pack"] or args[:1] == ["subtree"] and "push" in args:
        return "push only with git push"
    if not args or args[0] != "push":
        return None
    if not manager:
        return "only the floor manager may push"
    flags = [a for a in args[1:] if a.startswith("-")]
    if any(f not in ("-u", "--set-upstream", "-q", "--quiet", "--atomic")
           and not (may_force and re.fullmatch(r"--force-with-lease(=.+)?", f)) for f in flags):
        return "push without force, delete, all, tags or mirror options: to update a pushed branch, merge main into it, do not rebase"
    refs = [a for a in args[1:] if not a.startswith("-")][1:]
    if not refs:
        return "name the branch: git push -u origin <branch>"
    for ref in refs:
        target = ref.split(":")[-1].removeprefix("refs/").removeprefix("heads/")
        if ref.startswith(("+", ":")) or target in MAIN or target in ("", "HEAD", "@") or re.search(r"[*?$`{\[]", ref):
            return "push a named work branch, never main, a deletion or a forced update"
    return None


def fit_to_merge(pr, repo, protected=()):
    """The repository owner's own open request to main (or an unprotected branch), all checks green, changing no workflow."""
    checks = pr.get("statusCheckRollup") or []
    files = [f.get("path", "") for f in pr.get("files") or []]
    return (pr.get("state") == "OPEN" and pr.get("isCrossRepository") is False and base_ok(pr.get("baseRefName"), protected)
            and (pr.get("author") or {}).get("login") == repo.split("/")[0]
            and 0 < len(files) and not any(f.startswith(".github/") for f in files)  # own_pr fetches the whole list when gh shows 100
            and bool(checks) and all((c.get("conclusion") or c.get("state")) in ("SUCCESS", "NEUTRAL", "SKIPPED") for c in checks))


def own_pr(number, cwd, repo, protected=()):
    try:
        out = subprocess.run(["gh", "pr", "view", number, "-R", repo, "--json", "state,isCrossRepository,baseRefName,author,files,statusCheckRollup"],
                             cwd=cwd, capture_output=True, text=True, timeout=30)
        pr = json.loads(out.stdout)
        if len(pr.get("files") or []) >= 100:  # gh shows 100 at most: read every path (GET) so .github/ can be ruled out; decided 2026-12-24
            more = subprocess.run(["gh", "api", f"repos/{repo}/pulls/{number}/files", "--paginate", "--jq", ".[].filename"],
                                  cwd=cwd, capture_output=True, text=True, timeout=60)
            names = more.stdout.split()
            if more.returncode or len(names) < 100:
                return False
            pr["files"] = [{"path": n} for n in names]
        return fit_to_merge(pr, repo, protected)
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def forge(tool, args, manager, cwd, green, support, may_merge, merge_repos=(), merge_tested=(), signed=signed_off, retryable=job_retryable, retry_jobs=(), gh_merge="", mergeable=own_pr, open_pr="", protected=(), open_mr=""):
    """glab and gh."""
    repo = None
    for i, a in enumerate(args):
        if a in ("-R", "--repo") and i + 1 < len(args):
            repo, args = args[i + 1], args[:i] + args[i + 2:]
            break
    # a repository written any other way gets no exception for it
    odd = any(a.startswith("--repo=") or a.startswith("-R") and a != "-R" for a in args)
    args = [a for a in args if not (a.startswith("--repo=") or a.startswith("-R") and a != "-R")]
    area, verb = (args + ["", ""])[:2]
    # a repository the human named, given once: glab would take a second one over the first
    once = not odd and area == "mr" and verb == "merge" and not any(a.startswith(("-R", "--repo")) for a in args)
    tested = once and repo in merge_tested
    named = once and repo in merge_repos
    if area == "api":
        writes = any(re.match(r"^(-f|-F|--field|--raw-field|--input|--form)", a) for a in args)
        methods = re.findall(r"(?:^| )(?:-[A-Za-z]*X|--method)[ =]?(\w+)", " ".join(args))
        writes = writes or any(re.match(r"^-[a-zA-Z]*[fF]", a) for a in args) if not methods else any(m.upper() != "GET" for m in methods)
        return "no writing through the API" if writes else None
    if area in ("variable", "schedule", "release", "repo", "secret", "workflow") and verb not in ("", "list", "view", "get"):
        return "nobody changes project settings, releases, schedules or secrets"
    if area in ("ci", "pipe", "pipeline") and verb in ("run", "run-trig", "trigger", "delete", "cancel") or area == "run" and verb in ("rerun", "delete", "cancel"):
        return "nobody starts, cancels or deletes pipelines by hand"
    again = (area == "ci" and verb == "retry" and manager and repo in (*merge_tested, *retry_jobs) and len(args) == 3 and args[2].isdigit()
             and retryable(args[2], cwd, repo))
    # with a write token the manager reads and merges; it opens, edits, reviews, closes and comments on nothing
    if open_pr and manager and opens_pr(tool, args[:2] + ["-R", repo or ""] + args[2:], open_pr, protected):
        return None
    if open_mr and manager and not odd and opens_mr(tool, args[:2] + ["-R", repo or ""] + args[2:], open_mr):
        return None
    if gh_merge and tool == "gh" and area == "pr" and verb not in ("", "list", "view", "diff", "status", "checks", "checkout"):
        if manager and verb == "update-branch":  # decided 2026-12-18: merges main into the owner's own PR branch, nothing else
            if odd or repo != gh_merge or len(args) != 3 or not args[2].isdigit():
                return f"update one pull request at a time, as exactly this command alone (no pipe, no ; or &&, no flags): gh pr update-branch <number> -R {gh_merge}"
            return None if (mergeable(args[2], cwd, repo, protected) if protected else mergeable(args[2], cwd, repo)) else f"#{args[2]} is not yours to update: it must be the owner's open, green request, changing nothing in .github/"
        if not (manager and verb == "merge"):
            return "on this floor the manager only merges and updates pull requests; opening and commenting are not yours"
        if odd or repo != gh_merge or len(args) != 4 or not args[2].isdigit() or args[3] != "--merge":
            return f"merge one pull request at a time, as exactly this command alone (no pipe, no ; or &&, no other flags): gh pr merge <number> -R {gh_merge} --merge"
        if not (mergeable(args[2], cwd, repo, protected) if protected else mergeable(args[2], cwd, repo)):
            return f"#{args[2]} is not yours to merge: it must be the owner's, into a branch the floor may merge to (never master or main unless the floor is main-only), green, and change nothing in .github/"
        return None
    if not (may_merge or named or tested or again) and (area == "ci" and verb == "retry" or area in ("mr", "pr") and verb in ("merge", "accept", "approve")):
        return "on this floor merging deploys to production, so only the human merges, approves or retries"
    if area == "ci" and verb == "retry" and not (manager or support):
        return "only the floor manager or support may retry a job"
    if area in ("mr", "pr") and verb not in ("", "list", "view", "diff", "status", "checks", "checkout"):
        if not manager:
            return "only the floor manager may open, change or merge a merge request"
        if verb in ("merge", "accept"):
            numbers = [a.lstrip("!") for a in args[2:] if a.lstrip("!").isdigit()]
            if tool != "glab" or len(numbers) != 1:
                return "merge one request at a time, in exactly this form: glab mr merge <number>, alone on its line: nothing after it (no 2>&1, | tail, --yes/-y, other flags; glab does not prompt), from the floor checkout without cd; -R <group/project> only after a cd or under tested merge"
            if not (green(numbers[0], cwd, repo, True) if named else green(numbers[0], cwd, repo)):
                return f"!{numbers[0]} has no green pipeline on its latest commit"
            if tested and not signed(numbers[0], cwd, repo):
                return f"the tester has not signed off the latest commit of !{numbers[0]}"
    return None


ASK = re.compile(rf"python3 -I {re.escape(str(permit.SCRIPT))} ask '[^'\n]*' '[^'\n]*'")
# what would let an agent allow itself
GRANTS = re.compile(r"permits\.(json|lock|log)|\bpermit\.py[\"']?\s+(ask|answered|check)\b|\bimport\b[^\n]*\bpermit\b|(^|[;&|(\n]\s*|\b(python3?|sh|bash|zsh|env|exec|xargs)\s+(-\S+\s+)*)[^\s;&|]*desk\.py[\"']?\s+(give|answer|dismiss)\b"
                    r"|HC_TERMINAL_ID=|(\bunset|\s-u)\s+HC_TERMINAL_ID|\bimport\b[^\n]*\bsignoff\b")
def may_write(path):
    """Whether an agent may change this file: of the running factory only notes under state/<floor>/, inbox/ tickets under my/tickets/<floor>/ and a cabinet's own notes under my/cabinets/<slug>/ (never its cabinet.json or .mcp.json, which decide what it may read)."""
    try:
        inside = Path(os.path.realpath(path)).relative_to(FACTORY).parts
    except ValueError:
        return True
    return not Path(path).name.startswith("permits.") and (inside[:1] == ("inbox",) or inside[:1] == ("state",) and len(inside) > 2
                                                         or inside[:2] == ("my", "tickets") and len(inside) > 3
                                                         or inside[:2] == ("my", "cabinets") and len(inside) > 3 and inside[-1] not in ("cabinet.json", ".mcp.json"))


def writes_rules(words, cwd):
    """Whether this command would change a file of the running factory that agents must not."""
    held = lambda w: not may_write(os.path.join(cwd, os.path.expanduser(w)))
    name = os.path.basename(words[0]) if words else ""
    if any(w.lstrip("&").startswith(">") and not (w == ">&" and re.fullmatch(r"\d+-?|-", words[i + 1] if i + 1 < len(words) else "")) and i + 1 < len(words) and held(words[i + 1]) for i, w in enumerate(words)):
        return True
    if name in ("cp", "mv", "rm", "ln", "tee", "truncate", "dd", "install") or name == "sed" and any(a.startswith("-i") for a in words):
        return any(held(w.removeprefix("of=")) for w in words[1:] if not w.startswith("-"))
    if name in ("python", "python3", "perl", "ruby", "node") and any(a in ("-c", "-e") for a in words):
        return str(FACTORY) in " ".join(words[1:])
    return False


LABEL_CMDS = ("label", "create-label", "list-labels", "autopost", "close")  # autopost and close refuse themselves on a floor without community_autopost (FA-086)


def community_script(agent, args):
    """Why an agent may not run community.py with these arguments, or None. Only the floor's own community manager
    sets labels, on its own floor; the human's Send is the only thing that posts a comment (FA-059)."""
    sub = args[0] if args else ""
    if sub == "send":
        return "only the human's Send posts a comment: write a draft instead"
    if sub in LABEL_CMDS and not (agent.endswith("-cm") and len(args) > 1 and agent == args[1] + "-cm"):
        return "only the floor's own community manager sets labels, and only on its own floor"
    return None


def cm_edits_issue(agent, name, args):
    """The community manager edits no issue or pull request directly; labels go through community.py."""
    area, verb = (without_repo(args) + ["", ""])[:2]
    return (agent.endswith("-cm") and name in ("gh", "glab") and area in ("issue", "pr", "mr", "label")
            and verb not in ("", "list", "view", "diff", "status", "checks", "checkout"))


def refusal(command, manager, cwd=".", green=pipeline_green, support=False, may_merge=True, caretaker=False, may_push=True, merge_repos=(), merge_tested=(), tester=False,
            signed=signed_off, retryable=job_retryable, may_force=False, retry_jobs=(), gh_merge="", mergeable=own_pr, open_pr="", protected=(), open_mr="", agent="", local_merge=()):
    """Why the command is not allowed, or None."""
    # the caretaker may run the cache cleanup, as a command on its own
    if caretaker and re.fullmatch(r"([\w.~/-]*/)?clean\.sh --yes", command.strip()):
        return None
    if caretaker and TEST_VOLUMES.fullmatch(command.strip()):
        return None
    # asking quotes the command, so it is read before the rules; single quotes mean the shell runs none of it
    if ASK.fullmatch(command.strip()):
        return None if manager else "only the floor manager may ask for a permission"
    plain = re.sub(r"[\"'\\]", "", command)  # quoting changes nothing the shell runs
    if GRANTS.search(plain):
        return "only the human answers questions and allows commands"
    if DEPLOY.search(command):
        return "nobody deploys: production needs the human's approval"
    text, inner = pieces(command)
    for sub in inner:
        why = refusal(sub, manager, cwd, green, support, may_merge, may_push=may_push, merge_repos=merge_repos,
                      merge_tested=merge_tested, tester=tester, signed=signed, retryable=retryable, may_force=may_force, retry_jobs=retry_jobs, gh_merge=gh_merge, mergeable=mergeable, open_pr=open_pr, protected=protected, open_mr=open_mr, agent=agent, local_merge=local_merge)
        if why:
            return why
    try:
        parts = list(commands(text))
    except ValueError:
        risky = r"\b(push|merge|gh|glab|git|kubectl|terraform|helm|docker|clean\.sh)\b"
        return "could not read this command; simplify its quoting" if re.search(risky, command) else None
    moved = any(os.path.basename(w) in ("cd", "pushd") for words in parts for w in words[:1])
    for words in parts:
        if writes_rules(words, cwd):
            return "agents do not change the factory's rules or records"
        for i, word in enumerate(words):
            name = os.path.basename(word)
            why = None
            if name == "signoff.py" and not tester:
                why = "only the tester signs a merge request off"
            elif name == "community.py" and community_script(agent, words[i + 1:]):
                why = community_script(agent, words[i + 1:])
            elif cm_edits_issue(agent, name, words[i + 1:]):
                why = "the community manager edits nothing directly: labels go through community.py label, comments are drafts"
            elif deploys(name, words[i + 1:]):
                why = "nobody deploys: production needs the human's approval"
            elif reads_secret(words, i):
                why = reads_secret(words, i)
            elif destroys(words, i):
                why = "only the human deletes this: --ask, with what it frees and what is lost"
            elif may_push is not True and publishes(name, words[i + 1:]) and not (may_push == "branches" and name == "git") \
                    and not (gh_merge and name == "gh" and without_repo(words[i + 1:])[:2] in (["pr", "merge"], ["pr", "update-branch"])) \
                    and not (open_pr and manager and opens_pr(name, words[i + 1:], open_pr, protected)) \
                    and not (open_mr and manager and opens_mr(name, words[i + 1:], open_mr)):  # forge() holds it to one form
                why = "this project is public: nothing is pushed or posted without the human. Commit locally and --ask"
            elif name == "git":
                why = git(words[i + 1:], manager, may_force, local_merge)
            elif name == "glab" and moved and without_repo(words[i + 1:])[:2] in (["mr", "merge"], ["mr", "accept"]) and without_repo(words[i + 1:]) == words[i + 1:]:
                why = "after cd, name the repository: glab mr merge <number> -R <group/project>"
            elif name in ("glab", "gh"):
                why = forge(name, words[i + 1:], manager, cwd, green, support, may_merge, merge_repos, merge_tested, signed, retryable, retry_jobs, gh_merge, mergeable, open_pr, protected, open_mr)
            elif name in ("sh", "bash", "zsh", "eval"):
                for inner in words[i + 1:]:
                    if " " in inner:
                        why = why or refusal(inner, manager, cwd, green, support, may_merge, may_push=may_push, merge_repos=merge_repos,
                                         merge_tested=merge_tested, tester=tester, signed=signed, retryable=retryable, may_force=may_force, retry_jobs=retry_jobs, gh_merge=gh_merge, mergeable=mergeable, protected=protected, agent=agent, local_merge=local_merge)
            if why:
                return why
    return None


def new_check(command):
    """The checker being given a new job, which needs nothing from its last one."""
    sent = re.search(r"\bhc send ([\w-]+-(?:qa|ux|docs|sec|res|pkg)) [\"'](?:TEST|AUDIT|DOCS|SECURITY|RESEARCH|PACKAGE) ", command)
    return sent.group(1) if sent else None


def check_message(command):
    """(checker, message) when the command only hands a checker a new job."""
    try:
        words = shlex.split(command)
    except ValueError:
        return None
    if len(words) != 4 or words[:2] != ["hc", "send"] or not new_check(command) or re.search(r"[$`]", command):
        return None
    return words[2], words[3]


TASK_SEND = re.compile(r"\bhc send ([\w-]+)-(dev|infra) [\"']TASK (CI )?")  # the budget decides whether a TASK may start
NEVER_HELD =re.compile(r"TASK CI\b|FIX\b|HUMAN DIRECTION\b")


def held_send(command, name, factory, now):
    """An agent's `hc send` while usage is at or over the hold setting is kept in the mailbox (holding.py) and delivered
    by the timer in send order. Returns the refusal text, or None when the message goes through now."""
    try:
        words = shlex.split(command)
    except ValueError:
        return None
    if not name or len(words) != 4 or words[:2] != ["hc", "send"] or re.search(r"[$`]", command):
        return None
    to, text = words[2], words[3]
    if "-" not in to:
        return None
    full = holding.week_full(factory, now)  # BL-166: at week-full nothing is exempt
    if not full and (to in ("building-manager", "building-care") or NEVER_HELD.match(text)):
        return None
    floor = to.rpartition("-")[0]
    if not holding.must_hold(factory, floor, {floor}, now):
        return None
    holding.hold_agent(factory, name, to, text, now)
    if full:
        return (f"Not an error: the week is full, so your message to {to} is held and will be delivered after the weekly "
                "reset. Do not send it again.")
    return (f"Not an error: usage is at or over {holding.limit(factory)}%, so your message to {to} is held and will be "
            "delivered when usage is under that. Do not send it again.")


def run():
    event = json.load(sys.stdin)
    call = event.get("tool_input", {})
    command = call.get("command", "")
    name = ""
    try:
        got = subprocess.run([HC, "get", os.environ["HC_TERMINAL_ID"], "--json"], capture_output=True, text=True, timeout=10)
        name = json.loads(got.stdout)["name"]
    except Exception:  # unknown agent: treated as not the manager
        pass
    if event.get("tool_name") in ("Agent", "Task"):
        if re.search("opus|fable", str(call.get("model", ""))) and "-" in name:
            until = budget.parked_until(budget.read(permit.FACTORY / "my" / "budget.json"),
                                        budget.read(permit.FACTORY / "state" / "limits.json"), time.time())
            if until:
                what = " ".join(f"{call.get('description', '')}: {call.get('prompt', '')}".split())[:600]
                budget.park(permit.FACTORY, name, what, until)
                print(f"Factory rule: too near the 5-hour limit for Opus. The job is parked and comes back to you at "
                      f"{time.strftime('%H:%M', time.localtime(until))} as PARKED:. Do not run it on a smaller model or "
                      "ask the human; carry on with other work.", file=sys.stderr)
                sys.exit(2)
            cap = subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("budget.py")), name.rsplit("-", 1)[0], "--opus"],
                                 capture_output=True, text=True)
            if cap.returncode:
                print(f"Factory rule: {cap.stdout.strip()}. Review on Sonnet yourself and --note that Opus was capped; "
                      "if it truly needs Opus, --ask the human.", file=sys.stderr)
                sys.exit(2)
        return
    if event.get("tool_name") == "Read":
        why = read_refusal(call.get("file_path") or "")
        if why:
            print(f"Factory rule: {why}.", file=sys.stderr)
            sys.exit(2)
        return
    if event.get("tool_name") in ("Write", "Edit", "NotebookEdit"):
        path = str(call.get("file_path") or call.get("notebook_path") or "")
        if Path(path).name.startswith("permits.") or not may_write(os.path.join(event.get("cwd", "."), path)):
            print("Factory rule: agents do not change the factory's rules, records or permissions.", file=sys.stderr)
            sys.exit(2)
        return
    floors = json.loads((Path(__file__).parent / "my" / "floors.json").read_text())["floors"]
    floor = next((f for f in sorted(floors, key=lambda f: -len(f["id"])) if name.startswith(f["id"] + "-")), {})
    why = refusal(command, name.endswith("-manager"), event.get("cwd", "."), support=name.endswith("-sup"),
                  **({"green": without_ci(pipeline_green)} if floor.get("no_ci") is True else {}),
                  may_merge=floor.get("merge") is True, caretaker=name == "building-care", may_push=floor.get("push", False),
                  merge_repos=tuple(floor.get("merge_repos", ())),
                  merge_tested=tuple(floor.get("merge_tested", ())), retry_jobs=tuple(floor.get("retry_jobs", ())), tester=name.endswith("-qa"),
                  may_force=floor.get("force_push") is True,
                  gh_merge=floor.get("gh_repo", "") if floor.get("merge_token") else "", open_pr=floor.get("open_pr", ""), protected=tuple(floor.get("protected", ())), open_mr=floor.get("open_mr", ""), agent=name,
                  local_merge=local_checkouts(floor))
    kept = None if why else held_send(command, name, permit.FACTORY, time.time())
    if kept:
        print(kept, file=sys.stderr)
        sys.exit(2)
    task = TASK_SEND.search(command)
    if not why and task:
        asked = subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("budget.py")), task.group(1), *(["--ci"] if task.group(3) else [])], capture_output=True, text=True)
        if asked.returncode:
            why = f"budget: {asked.stdout.strip()}. Report idle and stop"
        else:  # a new task starts with a fresh context; FIX keeps what the agent knows
            subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("fresh.py")), f"{task.group(1)}-{task.group(2)}"], timeout=90)
    job = None if why else check_message(command)
    if job and say.status(job[0]) == "working":
        say.keep(*job)
        print(f"Not an error: {job[0]} is busy, so your message is kept and will reach it on a fresh context when it is "
              "free. Do not send it again.", file=sys.stderr)
        sys.exit(2)
    if not why and new_check(command):
        subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("fresh.py")), new_check(command)], timeout=90)
    manages = name.endswith("-manager") and floor
    if why and manages and permit.use(permit.FACTORY, floor["id"], command, time.time()):
        why = None  # the human allowed this exact command, once
    if why:
        if name and not why.startswith("budget:"):
            permit.note_refusal(permit.FACTORY, name, why, time.time(), command)
        if manages:
            why += f". If you truly need it: python3 -I {permit.SCRIPT} ask '<exact command>' '<why>'"
        print(f"Factory rule: {why}.", file=sys.stderr)
        sys.exit(2)


def main():
    """Only exit 2 blocks, so a guard that fails must exit 2."""
    try:
        run()
    except Exception as error:
        print(f"Factory rule: the guard failed ({type(error).__name__}: {error}), so this is not allowed.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
