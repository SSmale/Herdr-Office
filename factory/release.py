#!/usr/bin/env python3
"""Cuts a version: release.py [--if-new] [X.Y.Z]. Commits VERSION and CHANGELOG.md and tags vX.Y.Z here. Pushes nothing.

With no number it is worked out from the conventional commits since the last tag: a breaking change (`feat!:` or a
BREAKING CHANGE line) is major, `feat` minor, anything else patch. The first release needs a number.
--dry-run prints the version and the release body (notes, then screenshots) and changes nothing.
--images X.Y.Z [BASE] prints the screenshot links for that version (the release workflow appends them to the notes).
A release carries up to 3 screenshots named, one `screenshots/<file>` per line, in docs/screenshots/release/<version>.txt.
--if-new (used by the release workflow on every merge) does nothing, and succeeds, when nothing has changed since the last tag.
"""
import datetime
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def valid(version):
    return bool(SEMVER.fullmatch(version))


def kind(subject):
    head = subject.split("\n", 1)[0]
    found = re.match(r"(\w+)(?:\(([^)]*)\))?(!)?: (.*)", head)
    breaking = bool(found and found.group(3)) or "BREAKING CHANGE" in subject
    return (found.group(1) if found else "other"), (found.group(2) if found else None), (found.group(4) if found else head), breaking


def bump(version, subjects):
    major, minor, patch = map(int, SEMVER.fullmatch(version).groups())
    kinds = [kind(s) for s in subjects]
    if any(k[3] for k in kinds):
        return f"{major + 1}.0.0"
    if any(k[0] == "feat" for k in kinds):
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def notes(subjects):
    groups = {"Breaking": [], "Features": [], "Fixes": [], "Other": []}
    for subject in subjects:
        what, scope, text, breaking = kind(subject)
        if what == "chore" and scope == "release":
            continue
        line = f"- {scope}: {text}" if scope else f"- {text}"
        groups["Breaking" if breaking else "Features" if what == "feat" else "Fixes" if what == "fix" else "Other"].append(line)
    return "\n\n".join(f"### {name}\n" + "\n".join(lines) for name, lines in groups.items() if lines)


def git(repo, *args):
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout.strip()


def images(repo, version, base=""):
    """Markdown image links for the screenshots a release lists; "" when it lists none; exits naming a missing file."""
    listing = Path(repo) / "docs" / "screenshots" / "release" / f"{version}.txt"
    if not listing.exists():
        return ""
    names = [l.strip() for l in listing.read_text().splitlines() if l.strip()]
    if len(names) > 3:
        sys.exit(f"{listing.name}: at most 3 screenshots, not {len(names)}")
    out = []
    for name in names:
        path = Path("docs") / name
        if ".." in path.parts or not (Path(repo) / path).is_file():
            sys.exit(f"{listing.name}: screenshot not found: {name}")
        out.append(f"![{Path(name).name}]({base}{path})")
    return "\n\n".join(out)


def release(repo=REPO, version=None, if_new=False, dry_run=False):
    if git(repo, "status", "--porcelain", "--untracked-files=no"):
        sys.exit("commit or put aside your changes first")
    last = subprocess.run(["git", "-C", str(repo), "describe", "--tags", "--abbrev=0", "--match", "v*"], capture_output=True, text=True).stdout.strip()
    subjects = git(repo, "log", f"{last}..HEAD" if last else "HEAD", "--format=%B%x00").split("\0")
    subjects = [s.strip() for s in subjects if s.strip()]
    if last and not [s for s in subjects if not s.startswith("chore(release)")]:
        if if_new:
            return None
        sys.exit(f"nothing new since {last}")
    if version and not valid(version):
        sys.exit(f"{version!r} is not X.Y.Z")
    if not version:
        if not last:
            sys.exit("the first release needs a number: release.py 0.1.0")
        version = bump(last[1:], subjects)
    if git(repo, "tag", "-l", f"v{version}"):
        sys.exit(f"v{version} exists")
    body = notes(subjects) if last else "First tagged version."
    if dry_run:
        shots = images(repo, version)
        return f"v{version}\n\n{body}" + (f"\n\n{shots}" if shots else "")
    log = Path(repo) / "CHANGELOG.md"
    old = log.read_text().split("\n", 2)[2] if log.exists() else ""  # under the "# Changelog" title
    log.write_text(f"# Changelog\n\n## {version} ({datetime.date.today()})\n\n{body}\n\n{old.lstrip()}".rstrip("\n") + "\n")
    (Path(repo) / "VERSION").write_text(version + "\n")
    git(repo, "add", "VERSION", "CHANGELOG.md")
    git(repo, "commit", "-qm", f"chore(release): v{version}")
    git(repo, "tag", "-a", f"v{version}", "-m", f"v{version}")
    return version


if __name__ == "__main__":
    if sys.argv[1:2] == ["--images"] and 3 <= len(sys.argv) <= 4:
        print(images(REPO, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ""))
        sys.exit(0)
    args = [a for a in sys.argv[1:] if a not in ("--if-new", "--dry-run")]
    if len(args) > 1:
        sys.exit(__doc__)
    print(release(REPO, args[0] if args else None, "--if-new" in sys.argv, "--dry-run" in sys.argv) or "nothing new since the last tag")
