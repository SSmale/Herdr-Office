#!/bin/sh
# Unpack the Linux x86_64 Herdr app and herdr-core tarballs into ./vendor (not committed).
# Usage: scripts/fetch-binaries.sh [folder with herdr-app-linux-x86_64.tar.gz and herdr-core-linux-x86_64.tar.gz]
set -eu
src=${1:-$HOME/Downloads}
here=$(cd "$(dirname "$0")/.." && pwd)
rm -rf "$here/vendor"; mkdir -p "$here/vendor/app" "$here/vendor/core"
tar xzf "$src/herdr-app-linux-x86_64.tar.gz" -C "$here/vendor/app"
tar xzf "$src/herdr-core-linux-x86_64.tar.gz" -C "$here/vendor/core"
test -x "$here/vendor/app/herdr-app/herdr-app" && test -x "$here/vendor/core/herdr-core" && echo "ok: $here/vendor"
