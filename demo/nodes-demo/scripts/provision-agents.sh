#!/bin/sh
# Gives the three demo nodes real factory agents: a copy of this building, its guard settings, the gateway settings and a
# Gitea login. Run from the nodes-demo folder with the stack up. Safe to run again (and needed after guard.py changes).
#
#   BUILDING=<factory checkout> GITEA_TOKEN_FILE=<file> TEA_BIN=<tea for linux amd64> scripts/provision-agents.sh
#
# DEMO ONLY: the token is kept in plain text in ~/.git-credentials on each node, and the copied gateway.env and budget.json
# land there too. Use a throwaway Gitea token of a non-admin person, never a real one.
# Optional: MERGE=true (node managers merge; DEMO ONLY, default false, a person merges), GO_TARBALL=<go linux amd64 tar.gz>.
# BUILDING needs factory/my/budget.json and, for a model gateway, factory/my/gateway.env (never committed).
set -eu
: "${BUILDING:?path of the factory checkout}" "${GITEA_TOKEN_FILE:?file holding a Gitea token}" "${TEA_BIN:?tea binary for linux amd64}"
MERGE=${MERGE:-false}
for f in "$BUILDING/factory/my/budget.json" "$BUILDING/factory/my/gateway.env" "$GITEA_TOKEN_FILE" "$TEA_BIN"; do
  [ -r "$f" ] || { echo "missing: $f" >&2; exit 1; }
done
for pair in alpha:1 beta:2 gamma:3; do
  floor=${pair%:*}; n=${pair#*:}
  c=$(docker compose ps -q "node$n"); [ -n "$c" ] || { echo "node$n is not running" >&2; exit 1; }
  d() { docker exec -i -u herdr "$c" "$@"; }
  root() { docker exec -i -u root "$c" "$@"; }

  # Gitea: refuse a root or admin token (it could merge into protected main); tea and git log in with the token on stdin
  d sh -c 'T=$(cat); curl -fsS -H "Authorization: token $T" http://gitea:3000/api/v1/user' < "$GITEA_TOKEN_FILE" > /tmp/prov-user.$$ 2>/dev/null ||
    { echo "node$n: the Gitea token does not work" >&2; exit 1; }
  if python3 -I -c 'import json,sys; u=json.load(sys.stdin); sys.exit(0 if u.get("is_admin") or u.get("login")=="root" else 1)' < /tmp/prov-user.$$; then
    rm -f /tmp/prov-user.$$; echo "refused: the token belongs to an admin or root; use a token of a person (person*) account" >&2; exit 1; fi
  rm -f /tmp/prov-user.$$

  root sh -c 'command -v make >/dev/null && command -v python3 >/dev/null || { apt-get update -qq && apt-get install -y -qq make python3 >/dev/null; }'
  [ -z "${GO_TARBALL:-}" ] || { root sh -c 'rm -rf /usr/local/go && tar -xz -C /usr/local && ln -sf /usr/local/go/bin/go /usr/local/go/bin/gofmt /usr/local/bin/' < "$GO_TARBALL"; }

  # the building, at the commit checked out here: the node's guard.py and permit.py must match
  d sh -c 'rm -rf /home/herdr/factory-src && mkdir -p /home/herdr/factory-src /home/herdr/.local/bin'
  git -C "$BUILDING" archive HEAD | d tar -x -C /home/herdr/factory-src
  d sh -c 'cd /home/herdr/factory-src && sh factory/setup.sh >/dev/null && ln -sf /usr/local/bin/hc /home/herdr/.local/bin/hc'
  printf '{"floors":[{"id":"%s","name":"%s","push":"branches","merge":%s,"roles":["BA","DEV","QA"]}]}' "$floor" "$floor" "$MERGE" |
    d sh -c 'cat > /home/herdr/factory-src/factory/my/floors.json'
  d sh -c 'umask 077 && cat > /home/herdr/factory-src/factory/my/gateway.env' < "$BUILDING/factory/my/gateway.env"
  python3 -I -c '
import json, sys
c = json.load(open(sys.argv[1]))
c["floors"] = {sys.argv[2]: c["floors"].get(sys.argv[2], {"pace": "manual", "weight": 1})}
c["backups"] = []
print(json.dumps(c, indent=2))' "$BUILDING/factory/my/budget.json" "$floor" | d sh -c 'cat > /home/herdr/factory-src/factory/my/budget.json'

  # Gitea: tea and git log in with the token on stdin
  d sh -c 'cat > /home/herdr/.local/bin/tea && chmod 755 /home/herdr/.local/bin/tea' < "$TEA_BIN"
  d sh -c 'T=$(cat); export PATH=$HOME/.local/bin:$PATH; tea logins delete factory >/dev/null 2>&1; tea login add --name factory --url http://gitea:3000 --token "$T" >/dev/null && umask 077 && printf "http://factory:%s@gitea:3000\n" "$T" > ~/.git-credentials && git config --global credential.helper store' < "$GITEA_TOKEN_FILE"
  d sh -c "git config --global user.name 'factory $floor'; git config --global user.email 'factory@nodes.invalid'"
  root sh -c 'mkdir -p /home/herdr/work && chown herdr:herdr /home/herdr/work'
  d sh -c "[ -d /home/herdr/work/$floor/.git ] || git clone -q http://gitea:3000/factory/$floor.git /home/herdr/work/$floor"

  # two extra permissions for node managers: message the building manager, use the agent-* helpers
  printf '%s' '{"permissions":{"allow":["Bash(hc send building-manager *)","Bash(agent-*)"]}}' | d sh -c 'mkdir -p ~/.claude && cat > ~/.claude/settings.json'

  # the demo's own <floor>-manager would be left in place of the factory's: remove it so the factory can start one
  d sh -c "hc kill $floor-manager >/dev/null 2>&1; hc rm $floor-manager >/dev/null 2>&1 || true"
  echo "node$n ($floor) ready"
done
