#!/bin/sh
# Record the screen for a few seconds into factory/my/clips/ (private, ignored). Prints the path.
# Usage: factory/clip.sh <name> <seconds>      CLIP_RECORDER overrides screencapture (tests).
set -eu
name=${1:-}; secs=${2:-}
case "$name" in ''|*[!A-Za-z0-9._-]*|.*) echo "usage: factory/clip.sh <name> <seconds>" >&2; exit 2;; esac
case "$secs" in ''|*[!0-9]*|0) echo "usage: factory/clip.sh <name> <seconds>" >&2; exit 2;; esac
root=$(cd "$(dirname "$0")/.." && pwd)
dir=$root/factory/my/clips
mkdir -p "$dir"
out=$dir/$name.mov
"${CLIP_RECORDER:-screencapture}" -v -V "$secs" "$out" >&2
echo "$out"
