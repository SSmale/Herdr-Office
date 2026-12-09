#!/bin/sh
# The gate for this repository: run before saying a change works.
set -e
cd "$(dirname "$0")/.."
for f in factory/*.sh; do sh -n "$f"; done
for f in factory/examples/*.json factory/mods/factory/mod.json; do python3 -m json.tool "$f" >/dev/null; done
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -q factory
if [ -n "$CHECK_NO_PANEL" ]; then echo "panel check skipped (CHECK_NO_PANEL): run factory/check.sh on a machine with Herdr"; exit 0; fi
out=$(herdr-app check factory/mods/factory 2>&1) || { echo "$out"; exit 1; }
echo "$out" | grep -v WARN || true
