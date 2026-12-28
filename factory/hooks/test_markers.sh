#!/bin/sh
# Test for the conflict-marker hook (FA-148): run by factory/check.sh.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
git init -q "$t/r"; cd "$t/r"
git config user.email t@example.invalid; git config user.name t
sh "$here/install.sh" . >/dev/null
sh "$here/install.sh" . | grep -q . && { echo "second install changed something"; exit 1; }
M1='<<<<<<<'; M2='======='; M3='>>>>>>>'
printf 'ok\n' >a.txt; git add a.txt; git commit -qm clean
printf 'x\n%s HEAD\ny\n%s\n%s b\n' "$M1" "$M2" "$M3" >b.txt; git add b.txt
if out=$(git commit -qm bad 2>&1); then echo "marker commit passed"; exit 1; fi
echo "$out" | grep -q 'b.txt:2:' || { echo "no file:line in: $out"; exit 1; }
git reset -q; rm b.txt
printf '  %s indented\nx %s\n' "$M1" "$M2" >c.txt; git add c.txt; git commit -qm quoted
mkdir docs; printf '%s\n' "$M2" >docs/d.md; git add docs/d.md; git commit -qm doc
git worktree add -q "$t/w" -b w; cd "$t/w"
printf '%s\n' "$M2" >e.txt; git add e.txt
if git commit -qm bad 2>/dev/null; then echo "worktree commit passed"; exit 1; fi
echo "markers hook ok"
