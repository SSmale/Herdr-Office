"""Delete work branches already merged into origin/main. Dry run unless --apply.
python3 -I factory/prune_branches.py [--apply] [--remote] [<repo checkout>]   (default: the current directory)

Local: a branch goes when every commit on it is in origin/main, by ancestry, by patch equivalence or because merging it
changes nothing in main's tree (squash and rebase merges count). --remote also deletes branches on origin whose pull request is merged (needs gh) and whose tip
is unchanged since; a branch with an open pull request stays. Never main, the current branch or a worktree's branch."""
import json
import subprocess
import sys

KEEP = {"main", "master", "HEAD"}
BASE = "origin/main"


def run(repo, *cmd):
    done = subprocess.run(cmd, cwd=repo, capture_output=True, text=True)
    return done.returncode, done.stdout.strip()


def refs(repo, prefix):
    _, rows = run(repo, "git", "for-each-ref", "--format=%(refname:short) %(objectname)", prefix)
    return dict(r.split(" ", 1) for r in rows.splitlines() if " " in r)


def fully_merged(repo, branch):
    code, out = run(repo, "git", "cherry", BASE, branch)
    if code == 0 and not any(line.startswith("+") for line in out.splitlines()):
        return True
    # a squash of several commits has no matching patch ids: merging the branch must change nothing in main's tree
    code, tree = run(repo, "git", "merge-tree", "--write-tree", BASE, branch)
    return code == 0 and tree == run(repo, "git", "rev-parse", BASE + "^{tree}")[1]


def local_candidates(repo, current, busy):
    return sorted(b for b in refs(repo, "refs/heads")
                  if b not in KEEP and b != current and b not in busy and fully_merged(repo, b))


def pr_heads(repo, state):
    code, out = run(repo, "gh", "pr", "list", "--state", state, "--limit", "500", "--json", "headRefName,headRefOid")
    return {p["headRefName"]: p["headRefOid"] for p in json.loads(out)} if code == 0 and out else None


def remote_candidates(tips, merged, opened, current, busy):
    """tips: {branch: sha on origin}. Merged pull request, tip unchanged since, none open, not protected."""
    return sorted(b for b, sha in tips.items()
                  if b not in KEEP and b != current and b not in busy and b not in opened and merged.get(b) == sha)


def main(argv):
    apply, remote = "--apply" in argv, "--remote" in argv
    repo = ([a for a in argv if not a.startswith("--")] or ["."])[0]
    run(repo, "git", "fetch", "-q", "--prune", "origin")
    if run(repo, "git", "rev-parse", "--verify", "-q", BASE)[0] != 0:
        print(f"cannot read {BASE}: nothing done", file=sys.stderr)
        return 1
    _, current = run(repo, "git", "branch", "--show-current")
    _, trees = run(repo, "git", "worktree", "list", "--porcelain")
    busy = {l.split("refs/heads/", 1)[1] for l in trees.splitlines() if l.startswith("branch ")}
    for b in local_candidates(repo, current, busy):
        if apply:
            run(repo, "git", "branch", "-D", b)
        print(f"{'deleted' if apply else 'would delete'} local {b}: all commits are in {BASE}")
    if remote:
        merged, opened = pr_heads(repo, "merged"), pr_heads(repo, "open")
        if merged is None or opened is None:
            print("cannot list pull requests with gh: remote branches left alone", file=sys.stderr)
            return 1
        tips = {k.removeprefix("origin/"): v for k, v in refs(repo, "refs/remotes/origin").items()}
        for b in remote_candidates(tips, merged, opened, current, busy):
            if apply:
                run(repo, "git", "push", "-q", "origin", "--delete", b)
            print(f"{'deleted' if apply else 'would delete'} remote {b}: pull request merged")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
