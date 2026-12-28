#!/bin/sh
# Installs the conflict-marker pre-commit hook (FA-148) into a repository: `sh factory/hooks/install.sh [repo]`
# (default: the current one). Copies into the shared hooks folder, so every worktree of the repository has it. Safe to
# run again; a pre-commit hook of someone else is left alone and reported.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=${1:-.}
common=$(git -C "$repo" rev-parse --path-format=absolute --git-common-dir)
hooks=$(git -C "$repo" config --get core.hooksPath || true)
[ -n "$hooks" ] && case $hooks in /*) ;; *) hooks=$(git -C "$repo" rev-parse --show-toplevel)/$hooks ;; esac
[ -n "$hooks" ] || hooks=$common/hooks
mkdir -p "$hooks"
dest=$hooks/pre-commit
if [ -e "$dest" ] && ! cmp -s "$here/pre-commit-markers.sh" "$dest" && ! grep -q 'FA-148' "$dest"; then
  echo "pre-commit hook in $hooks is not ours: left alone (add $here/pre-commit-markers.sh to it by hand)"
  exit 0
fi
cmp -s "$here/pre-commit-markers.sh" "$dest" 2>/dev/null || { cp "$here/pre-commit-markers.sh" "$dest"; echo "installed $dest"; }
chmod +x "$dest"
