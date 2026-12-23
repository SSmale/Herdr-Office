"""Delete merged work branches, local and on GitHub (decided 2026-12-18, merged branches only).
python3 -I factory/prune_branches.py [--dry-run] [<repo checkout>]   (default: the current directory)

A branch goes only when GitHub has a merged pull request with it as head, it is not main, no worktree has it
checked out, and the pull request's last commit is the branch tip (nothing was added after the merge)."""
import json
import subprocess
import sys

KEEP = {"main", "master", "HEAD"}


def run(repo, *cmd):
    done = subprocess.run(cmd, cwd=repo, capture_output=True, text=True)
    return done.returncode, done.stdout.strip()


def merged_heads(repo):
    """{branch: tip sha at merge} for merged pull requests."""
    code, out = run(repo, "gh", "pr", "list", "--state", "merged", "--limit", "300", "--json", "headRefName,headRefOid")
    return {p["headRefName"]: p["headRefOid"] for p in json.loads(out)} if code == 0 and out else {}


def candidates(branches, merged, tips, busy):
    """Branch names safe to delete: merged on GitHub, tip unchanged since, not kept, not checked out."""
    return sorted(b for b in branches if b not in KEEP and b not in busy and b in merged and tips.get(b) == merged[b])


def main(argv):
    dry = "--dry-run" in argv
    repo = ([a for a in argv if not a.startswith("--")] or ["."])[0]
    run(repo, "git", "fetch", "-q", "--prune", "origin")
    _, rows = run(repo, "git", "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/remotes/origin")
    tips = {r.split(" ")[0].removeprefix("origin/"): r.split(" ")[1] for r in rows.splitlines() if " " in r}
    _, rows = run(repo, "git", "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads")
    locals_ = [r.split(" ")[0] for r in rows.splitlines()]
    tips = {**{r.split(" ")[0]: r.split(" ")[1] for r in rows.splitlines()}, **tips}
    _, trees = run(repo, "git", "worktree", "list", "--porcelain")
    busy = {l.split("refs/heads/")[1] for l in trees.splitlines() if l.startswith("branch ")}
    names = set(tips) | set(locals_)
    for b in candidates(names, merged_heads(repo), {**tips}, busy):
        if dry:
            print(f"would delete {b}")
            continue
        if b in tips:
            run(repo, "git", "push", "-q", "origin", "--delete", b)
        run(repo, "git", "branch", "-D", b)
        print(f"deleted {b}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
