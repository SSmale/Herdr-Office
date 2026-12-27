#!/bin/sh
# First-time setup, safe to run again: makes your own settings from the examples, writes the files that need this
# folder's path, and says which tools are missing. Your floors and budget in factory/my/ are never overwritten.
set -eu
factory=$(cd "$(dirname "$0")" && pwd)
repo=$(dirname "$factory")
mkdir -p "$factory/my" "$factory/layouts" "$factory/state" "$factory/inbox"
python3 -I "$factory/myfolder.py" || true # my/ ignores itself (a private instance's marker stops it)
for f in floors.json budget.json; do
  [ -e "$factory/my/$f" ] || cp "$factory/examples/$f" "$factory/my/$f"
done
escaped=$(printf '%s' "$repo" | sed 's/[&|\\]/\\&/g') # a path may hold characters sed reads
for f in claude-hooks.json front-desk-hooks.json layouts/factory.json; do
  sed "s|__REPO__|$escaped|g" "$factory/examples/${f##*/}" >"$factory/$f"
done
sh "$factory/hooks/install.sh" "$repo" || true # FA-148: refuses conflict markers at commit, in every worktree
for tool in herdr-app claude python3 git; do
  command -v "$tool" >/dev/null || echo "missing: $tool"
done
[ -x "$HOME/.local/bin/hc" ] || echo "missing: hc (Herdr's command line) at ~/.local/bin/hc"
command -v glab >/dev/null || command -v gh >/dev/null || echo "missing: glab or gh, for floors with a remote"
python3 -I "$factory/toolcheck.py" || true # roles' tools and skills; missing is a warning
echo "Ready. Put your projects in factory/my/floors.json (or add them in the panel)."
[ -e "$factory/my/profile.md" ] || echo "Then press Your profile in the panel, so suggestions fit you."
