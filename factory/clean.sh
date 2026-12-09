#!/bin/sh
# For the human or the building caretaker: `factory/clean.sh` lists what it would remove, `factory/clean.sh --yes` removes it.
# Only things that rebuild themselves: unused CI runner caches, dangling images, build cache over a day old and
# Go's build cache.
# Never databases, named or unnamed volumes, or tagged images.
set -eu
docker info >/dev/null 2>&1 || { echo "Docker is not running"; exit 1; }
caches=$(docker volume ls -q -f dangling=true | grep -E '^runner-.*-cache-' || true)
count=$(printf '%s' "$caches" | grep -c . || true)
if [ "${1:-}" != --yes ]; then
  echo "Would remove $count unused runner cache volumes, dangling images, old build cache and the Go build cache."
  docker system df
  echo "Run again with --yes to remove them."
  exit 0
fi
[ -z "$caches" ] || echo "$caches" | xargs docker volume rm >/dev/null
echo "removed $count runner cache volumes"
docker image prune -f | tail -1
docker builder prune -f --filter until=24h | tail -1
# Go's build cache rebuilds itself, but not while something is compiling with it
if command -v go >/dev/null 2>&1 && ! pgrep -qx 'go|compile|link'; then
  size=$(du -sh "$(go env GOCACHE)" 2>/dev/null | cut -f1)
  go clean -cache && echo "cleared the Go build cache (${size:-unknown size})"
else
  echo "left the Go build cache: Go is busy or missing"
fi
