#!/bin/sh
# Unpack the Linux x86_64 Herdr app and herdr-core tarballs into ./vendor (not committed).
# Usage: scripts/fetch-binaries.sh [folder with herdr-app-linux-x86_64.tar.gz and herdr-core-linux-x86_64.tar.gz]
# A tarball missing from the folder (default ~/Downloads) is downloaded from the public release manifests
# (https://releases.herdr.dev/{app,core}/latest.json) and its sha256 is checked.
set -eu
src=${1:-$HOME/Downloads}
here=$(cd "$(dirname "$0")/.." && pwd)
base=https://releases.herdr.dev
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
get() { # kind -> path of the tarball
  f="herdr-$1-linux-x86_64.tar.gz"
  if [ -f "$src/$f" ]; then echo "$src/$f"; return; fi
  json=$(curl -fsS "$base/$1/latest.json")
  url=$(printf '%s' "$json" | python3 -I -c 'import json,sys;print(json.load(sys.stdin)["targets"]["linux-x86_64"]["url"])')
  sum=$(printf '%s' "$json" | python3 -I -c 'import json,sys;print(json.load(sys.stdin)["targets"]["linux-x86_64"]["sha256"])')
  curl -fsS -o "$tmp/$f" "$url"
  [ "$(shasum -a 256 "$tmp/$f" | cut -d' ' -f1)" = "$sum" ] || { echo "sha256 mismatch for $f" >&2; exit 1; }
  echo "$tmp/$f"
}
app=$(get app); core=$(get core)
rm -rf "$here/vendor"; mkdir -p "$here/vendor/app" "$here/vendor/core"
tar xzf "$app" -C "$here/vendor/app"
tar xzf "$core" -C "$here/vendor/core"
test -x "$here/vendor/app/herdr-app/herdr-app" && test -x "$here/vendor/core/herdr-core" && echo "ok: $here/vendor"
