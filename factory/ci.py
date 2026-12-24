#!/usr/bin/env python3
"""Asks the forge which floors have a failing build and writes factory/state/ci.json for the panel.

Red: the last finished pipeline on the default branch failed, or an open merge request's did. Support is told
once about each failure on the default branch (merge requests are covered by watch.py). GitLab is asked with glab,
GitHub with gh; both only read.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

FACTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(FACTORY))  # run with -I, which leaves it out
import say  # noqa: E402
OUT = FACTORY / "state" / "ci.json"
HC = os.path.expanduser("~/.local/bin/hc")


def failed(pipelines):
    """The failed pipeline, if the newest finished one failed. pipelines: newest first."""
    for pipeline in pipelines:
        if pipeline["status"] in ("success", "failed"):
            return pipeline if pipeline["status"] == "failed" else None
    return None


def api(path, repo):
    out = subprocess.run(["glab", "api", path], cwd=repo, capture_output=True, text=True, timeout=60)
    if out.returncode:
        raise OSError(out.stderr.strip().splitlines()[-1] if out.stderr.strip() else "glab failed")
    return json.loads(out.stdout)


def tell(name, text):
    """Sends to an agent that is up. One just started would lose the message, so it is tried again next time."""
    got = subprocess.run([HC, "get", name, "--json"], capture_output=True, text=True)
    if got.returncode or time.time() - json.loads(got.stdout).get("created_ms", 0) / 1000 < 60:
        return False
    return say.send(name, text)


def failed_runs(runs):
    """GitHub: the workflows whose newest finished run failed. runs: newest first."""
    last = {}
    for run in runs:
        if run["conclusion"] in ("success", "failure", "timed_out", "startup_failure"):
            last.setdefault(run["workflowName"], run)
    return [run for run in last.values() if run["conclusion"] != "success"]


def failing(checks):
    """GitHub: whether any check on a pull request failed."""
    return any((c.get("conclusion") or c.get("state")) in ("FAILURE", "ERROR", "TIMED_OUT", "STARTUP_FAILURE") for c in checks or [])


def forge(remote):
    return "github" if "github.com" in remote else "gitlab"


def gh(repo, *args):
    out = subprocess.run(["gh", *args], cwd=repo, capture_output=True, text=True, timeout=60)
    if out.returncode:
        raise OSError(out.stderr.strip().splitlines()[-1] if out.stderr.strip() else "gh failed")
    return json.loads(out.stdout)


def check_github(repo):
    branch = gh(repo, "repo", "view", "--json", "defaultBranchRef")["defaultBranchRef"]["name"]
    broken = failed_runs(gh(repo, "run", "list", "-b", branch, "-L", "30", "--json", "databaseId,conclusion,workflowName"))
    problems = [f"{repo.name}: {branch} is failing ({run['workflowName']})" for run in broken]
    for request in gh(repo, "pr", "list", "-L", "20", "--json", "number,statusCheckRollup"):
        if failing(request["statusCheckRollup"]):
            problems.append(f"{repo.name}: PR #{request['number']} is failing")
    return problems, [run["databaseId"] for run in broken]


def check(repo):
    """(problems as text, ids of failed pipelines on the default branch)."""
    remote = subprocess.run(["git", "remote", "get-url", "origin"], cwd=repo, capture_output=True, text=True, timeout=30).stdout
    if forge(remote) == "github":
        return check_github(repo)
    branch = api("projects/:id", repo)["default_branch"]
    problems, on_main = [], []
    broken = failed(api(f"projects/:id/pipelines?ref={branch}&per_page=10", repo))
    if broken:
        problems.append(f"{repo.name}: {branch} is failing (pipeline {broken['id']})")
        on_main.append(broken["id"])
    for request in api("projects/:id/merge_requests?state=opened&per_page=20", repo):
        head = api(f"projects/:id/merge_requests/{request['iid']}", repo).get("head_pipeline") or {}
        if head.get("status") == "failed":
            problems.append(f"{repo.name}: !{request['iid']} is failing")
    return problems, on_main


def from_node(floor):
    """A node floor's build state, as `remote.py state` last asked the node for it; nothing known yet is unknown, not red."""
    try:
        got = json.loads((FACTORY / "state" / "ci-remote" / f"{floor['id']}.json").read_text())
    except (OSError, ValueError):
        got = {"red": False, "problems": [], "unknown": ["not asked yet"], "note": ""}
    return {**got, "told": []}


def main():
    try:
        before = json.loads(OUT.read_text())
    except (OSError, ValueError):
        before = {}
    result = {}
    for floor in json.loads((FACTORY / "my" / "floors.json").read_text())["floors"]:
        if floor.get("machine"):
            result[floor["id"]] = from_node(floor)
            continue
        if not floor.get("path") or floor.get("local"):  # no remote to ask
            continue
        old = before.get(floor["id"], {})
        repos = [Path(floor["path"]) / r for r in floor.get("repos", [])] or [Path(floor["path"])]
        problems, on_main, errors = [], [], []
        for repo in repos:
            try:
                found, ids = check(repo)
                problems += found
                on_main += ids
            except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
                errors.append(f"{repo.name}: {error}"[:120])
        told = old.get("told", [])
        for pipeline in on_main:
            if pipeline not in told:
                text = f"CI {'; '.join(problems)}"
                if any(tell(f"{floor['id']}-{who}", text) for who in ("sup", "manager")):
                    told = (told + [pipeline])[-20:]
        result[floor["id"]] = {"red": bool(problems), "problems": problems, "unknown": errors, "told": told}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    part = OUT.with_suffix(".part")
    part.write_text(json.dumps(result) + "\n")
    part.replace(OUT)


if __name__ == "__main__":
    main()
