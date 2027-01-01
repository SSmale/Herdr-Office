#!/bin/sh
# FA-196: the real floors' stack (project nodes-floors, floors-env.sh), apart from the demo (demo.sh).
#   scripts/floors.sh up        build and start it; a running node is left alone
#   scripts/floors.sh setup     make its nodes real floors of this building (setup-all.sh)
#   scripts/floors.sh recreate  recreate the containers (new image), then setup; factory folder, checkouts, logins and Gitea are kept
#   scripts/floors.sh move      once: copy the floors that still run in nodes-demo into this stack and point node1..3 at it
set -eu
cd "$(dirname "$0")/.."
. scripts/floors-env.sh
. scripts/stacks.sh
# compose stores its environment in the containers it creates: only setup-all.sh is handed the token
token=${CLAUDE_CODE_OAUTH_TOKEN:-}; unset CLAUDE_CODE_OAUTH_TOKEN
setup() { CLAUDE_CODE_OAUTH_TOKEN=$token sh scripts/setup-all.sh; }
cmd=${1:-}
case $cmd in up|setup|recreate|move) ;; *) echo "usage: scripts/floors.sh up|setup|recreate|move" >&2; exit 2 ;; esac
die() { echo "floors: $*" >&2; exit 1; }
if [ "$cmd" != move ]; then
  if [ "$FLOORS_PROJECT" = nodes-floors ] && unmoved; then die "the real floors still run in nodes-demo: move them first with scripts/floors.sh move"; fi
  case $cmd in
    up) exec sh scripts/stack-up.sh ;;
    setup) setup ;;
    recreate) docker compose up -d --build --force-recreate; setup ;;
  esac
  exit
fi

# The source is only stopped and read: its volumes are mounted read-only and its containers only copied from.
SRC=${MOVE_FROM:-nodes-demo}
if [ "$FLOORS_PROJECT" != nodes-floors ]; then
  case ${MOVE_FROM:-} in ''|nodes-demo|nodes-floors) die "a test copy moves only out of a test stack: set MOVE_FROM to its project (not nodes-demo or nodes-floors)" ;; esac
fi
HC=${HC:-hc}
ids() { docker ps -aq --filter "label=com.docker.compose.project=$1" ${2:+--filter "label=com.docker.compose.service=$2"}; }
! docker volume inspect "$SRC-kept" >/dev/null 2>&1 || die "already moved out of $SRC; finish with scripts/floors.sh setup"
for n in 1 2 3; do [ -n "$(ids "$SRC" node$n)" ] || die "nothing to move: project $SRC has no node$n container"; done
if [ -n "$(docker volume ls -q --filter "label=com.docker.compose.project=$FLOORS_PROJECT")" ]; then
  docker volume inspect "$FLOORS_PROJECT-moving" >/dev/null 2>&1 || die "$FLOORS_PROJECT already holds data: nothing was copied over it"
fi
docker volume create "$FLOORS_PROJECT-moving" >/dev/null

echo "stopping $SRC ..."
running=$(docker ps -q --filter "label=com.docker.compose.project=$SRC" | tr '\n' ' ')
# shellcheck disable=SC2086
[ -z "$running" ] || docker stop $running >/dev/null
docker compose up --no-start --build
for v in userkey1 userkey2 userkey3 pubkeys gitea-data tokens1 tokens2 tokens3 claude1 claude2 claude3 humankey; do
  docker volume inspect "${SRC}_$v" >/dev/null 2>&1 || continue
  echo "copying volume $v"
  docker run --rm -v "${SRC}_$v:/from:ro" -v "${FLOORS_PROJECT}_$v:/to" alpine:3.20 sh -c 'cp -a /from/. /to/'
done
tar=$(mktemp); trap 'rm -f "$tar"' EXIT
for n in 1 2 3; do
  from=$(ids "$SRC" node$n); to=$(ids "$FLOORS_PROJECT" node$n)
  for d in factory-src work; do
    echo "copying node$n $d"
    docker cp "$from:/home/herdr/$d/." - > "$tar" || die "could not read node$n:/home/herdr/$d; $SRC is unchanged, run the move again"
    docker cp -a - "$to:/home/herdr/$d" < "$tar"
  done
done
docker volume create "$SRC-kept" >/dev/null
docker volume rm "$FLOORS_PROJECT-moving" >/dev/null
for n in 1 2 3; do $HC machine rm ${FLOORS_NODE_PREFIX}node$n >/dev/null 2>&1 || true; done
if [ -n "${MOVE_SETUP:-}" ]; then CLAUDE_CODE_OAUTH_TOKEN=$token sh -c "$MOVE_SETUP"; else setup; fi
echo
echo "The floors now run in $FLOORS_PROJECT. The old copies are kept, and demo.sh is refused while they are."
echo "Once the floors work, remove them yourself:  cd $PWD && docker compose -p $SRC down -v && docker volume rm $SRC-kept"
