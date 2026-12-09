#!/usr/bin/env python3
"""Which model should review a branch? Run in the repository: `review_model.py <branch> [base, default origin/main]`.

Opus for a big change (400 lines or 15 files of code) or a risky one (20 lines or more touching login, personal data,
migrations, security, CI or deployment). Tests, docs and generated files do not count.
"""
import re
import subprocess
import sys

BIG_LINES, BIG_FILES, RISKY_LINES = 400, 15, 20
IGNORED = re.compile(r"(^|/)(docs|testdata|__snapshots__)/|\.(md|snap|lock|svg|png|jpg)$|(_test\.go|\.(spec|test)\.[jt]sx?|_templ\.go|\.sql\.go)$"
                     r"|(^|/)(go\.sum|package-lock\.json|pnpm-lock\.yaml)$|(^|/)tests?/")
RISKY = re.compile(r"auth|login|session|passw|passkey|token|secret|crypto|payment|privacy|security|migrat|\.gitlab-ci|(^|/)Dockerfile"
                   r"|\.tf$|k8s|kustomiz|argocd|deploy", re.I)


def choose(files):
    """files: (lines added, lines removed, path). Returns ("opus" or "sonnet", why)."""
    code = [(a + r, path) for a, r, path in files if not IGNORED.search(path)]
    lines = sum(n for n, _ in code)
    risky = sum(n for n, path in code if RISKY.search(path))
    if risky >= RISKY_LINES:
        return "opus", f"{risky} lines in sensitive files"
    if lines >= BIG_LINES or len(code) >= BIG_FILES:
        return "opus", f"{lines} lines of code in {len(code)} files"
    return "sonnet", f"{lines} lines of code in {len(code)} files, {risky} sensitive"


def main():
    branch = sys.argv[1]
    base = sys.argv[2] if len(sys.argv) > 2 else "origin/main"
    out = subprocess.run(["git", "diff", "--numstat", "--no-renames", f"{base}...{branch}"], capture_output=True, text=True, check=True)
    rows = (line.split("\t", 2) for line in out.stdout.splitlines())
    print("%s: %s" % choose([(int(a) if a.isdigit() else 0, int(r) if r.isdigit() else 0, p) for a, r, p in rows]))


if __name__ == "__main__":
    main()
