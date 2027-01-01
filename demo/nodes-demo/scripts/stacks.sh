# FA-196: what still holds the real floors in the demo's project nodes-demo (today's stack, before and just after floors.sh move).
REMOVE_OLD="cd $PWD && docker compose -p nodes-demo down -v && docker volume rm nodes-demo-kept"

old_copies() { docker volume inspect nodes-demo-kept >/dev/null 2>&1; }

unmoved() {
  ! docker volume inspect nodes-floors_factory1 >/dev/null 2>&1 || return 1
  for _c in $(docker ps -aq --filter label=com.docker.compose.project=nodes-demo --filter label=com.docker.compose.service=node1); do
    docker cp "$_c:/home/herdr/factory-src/factory/guard.py" - >/dev/null 2>&1 && return 0
  done
  return 1
}
