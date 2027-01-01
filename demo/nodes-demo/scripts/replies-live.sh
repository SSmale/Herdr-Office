#!/bin/sh
. "$(dirname "$0")/not-floors.sh"
# ND-022: switch the per-floor replies/write tokens on a RUNNING stack to what DEMO_REPLIES_<FLOOR> says (defaults: all on) without recreating
# the nodes (a recreate would kill their terminals): the token job writes the node volumes, then each node re-reads them (agent-git refresh-tokens).
# `docker compose up -d` later would recreate nodes whose REPLIES setting changed: run this instead on a live stack. Tokens are never printed.
cd "$(dirname "$0")/.."
. scripts/demo-only.sh
docker compose run --rm --no-deps gitea-tokens 2>&1 | sed 's/^/tokens: /'
for n in node1 node2 node3; do
  printf '%s: ' $n; docker compose exec -T $n /usr/local/sbin/agent-git refresh-tokens
done
for n in node1 node2 node3; do
  printf '%s reply-info: ' $n; docker compose exec -T $n su herdr -c 'reply-info 2>/dev/null' | tr '\n' ' '; echo
done
