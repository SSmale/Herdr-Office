#!/bin/sh
# The gate for this repository: run before saying a change works.
set -e
cd "$(dirname "$0")/.."
# node path begin: /usr/local/bin/node can be v10 in agent shells; the panel tests need 18+
nvm_bin=$(ls -d "$HOME"/.nvm/versions/node/*/bin 2>/dev/null | sort -V | tail -1)
if [ -n "$nvm_bin" ]; then PATH="$nvm_bin:$PATH"; export PATH; fi
# node path end
for f in factory/*.sh factory/hooks/*.sh; do sh -n "$f"; done
sh factory/hooks/test_markers.sh # FA-148
for f in factory/examples/*.json factory/mods/factory/mod.json; do python3 -m json.tool "$f" >/dev/null; done
# no token-shaped string in anything committed (the tests build theirs in pieces)
python3 -I factory/myfolder.py # writes factory/my/.gitignore if missing; fails on tracked my/ files in a public clone
if [ -n "$(git ls-files factory/state)" ]; then echo "factory/state/ holds private chat and logs: it must not be committed"; exit 1; fi
if git ls-files -z | xargs -0 grep -nE 'gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|BEGIN [A-Z ]*PRIV''ATE KEY' 2>/dev/null; then echo "a GitHub token or private key is committed"; exit 1; fi
# a behaviour ticket past ready has a plan with an Exercise (FA-050)
python3 -I factory/plan.py check docs/tickets
# the panel tests get a sandbox home of their own, so a second run cannot collide with this one (FA-154);
# one set by the caller wins; a home left by a killed run is removed here
if [ -z "$HERDR_SANDBOX_HOME" ]; then
  HERDR_SANDBOX_HOME=$(python3 -I factory/sandbox.py gate-home $$); export HERDR_SANDBOX_HOME
  trap 'rm -rf "$HERDR_SANDBOX_HOME"' EXIT
fi
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -q factory
# the demo's Go tests need no Docker (skipped where Go is missing)
if command -v go >/dev/null 2>&1; then for d in demo/nodes-demo/poller demo/nodes-demo/web; do (cd "$d" && go test ./...); done; fi
if [ -n "$CHECK_NO_PANEL" ]; then echo "panel check skipped (CHECK_NO_PANEL): run factory/check.sh on a machine with Herdr"; exit 0; fi
out=$(herdr-app check factory/mods/factory 2>&1) || { echo "$out"; exit 1; }
echo "$out" | grep -v WARN || true
