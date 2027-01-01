#!/bin/sh
# Gives the three demo nodes real factory agents: a copy of this building, its guard settings, the gateway settings (if you have
# a gateway) and a Gitea login the demo makes itself. Run from the nodes-demo folder with the stack up. Safe to run again (and needed after guard.py changes).
#
#   BUILDING=<factory checkout> TEA_BIN=<tea for linux amd64> scripts/provision-agents.sh
#
# Agents then act as their own account <floor>-<role> (FA-144, node-role.sh); the person's token is the fallback.
# DEMO ONLY. The demo owns its Gitea: this script makes a token for the floor's person (person1 on alpha and beta, person2 on
# gamma; a non-admin, demo password) and keeps it in .tokens/<floor> here (git-ignored, mode 600). It is also written in plain
# text to ~/.git-credentials on the node, with the copied budget.json (and gateway.env if you have one).
# Claude on the node: with no gateway the agents use a claude.ai subscription. The script copies NO credentials. Log in once in
# each node, as the herdr user: `docker compose exec -u herdr node1 claude` then /login (and likewise node2, node3); the login is kept in the node's claude volume and survives `docker compose up --force-recreate` (FA-109). The safer
# of the two ways, because mounting your host credentials would put your subscription in every container.
# Optional: NODES="1 3" provisions only those nodes (default all three). It writes the building over the node's copy (state, inbox, floor list and budget are kept) and removes its manager.
# Optional: TOKEN_DIR=<folder> keeps the tokens there instead of .tokens.
# Optional: GITEA_TOKEN_FILE=<file> uses your own person* token for all three floors instead of making one.
# Optional: MERGE=true (node managers merge; DEMO ONLY, default false, a person merges), GO_TARBALL=<go linux amd64 tar.gz>.
# BUILDING needs factory/my/budget.json; factory/my/gateway.env is copied only if it exists (never committed).
set -eu
cd "$(dirname "$0")/.."
# run by hand it picks and refuses a stack as demo.sh does; setup-all.sh and stack-up.sh say STACK_CALL=1 and have chosen already
[ "${STACK_CALL:-}" = 1 ] || . scripts/demo-only.sh
: "${BUILDING:?path of the factory checkout}" "${TEA_BIN:?tea binary for linux amd64}"
GITEA=http://localhost:${DEMO_GITEA:-3000}/api/v1
TOKEN_DIR=${TOKEN_DIR:-.tokens} # setup-all.sh keeps them under factory/my
mkdir -p "$TOKEN_DIR" && chmod 700 "$TOKEN_DIR"
MERGE=${MERGE:-false}
for f in "$BUILDING/factory/my/budget.json" "$TEA_BIN" ${GITEA_TOKEN_FILE:+"$GITEA_TOKEN_FILE"}; do
  [ -r "$f" ] || { echo "missing: $f" >&2; exit 1; }
done
for pair in alpha:1:person1 beta:2:person1 gamma:3:person2; do
  floor=${pair%%:*}; r=${pair#*:}; n=${r%%:*}; person=${r#*:}
  case " ${NODES:-1 2 3} " in *" $n "*) ;; *) continue ;; esac
  c=$(docker compose ps -q "node$n"); [ -n "$c" ] || { echo "node$n is not running" >&2; exit 1; }
  d() { docker exec -i -u herdr "$c" "$@"; }
  root() { docker exec -i -u root "$c" "$@"; }

  # Gitea: the person's own token, made here through the demo's API (never an admin's); tea and git log in with it on stdin
  TF=${GITEA_TOKEN_FILE:-$TOKEN_DIR/$floor}
  if [ -z "${GITEA_TOKEN_FILE:-}" ]; then
    curl -s -o /dev/null -u "$person:toor" -X DELETE "$GITEA/users/$person/tokens/provision-$floor"
    tok=$(curl -s -u "$person:toor" -H Content-Type:application/json \
      -d '{"name":"provision-'"$floor"'","scopes":["read:repository","write:repository","read:issue","write:issue","read:user"]}' \
      "$GITEA/users/$person/tokens" | sed -n 's/.*"sha1":"\([^"]*\)".*/\1/p')
    [ -n "$tok" ] || { echo "could not make a Gitea token for $person: is the stack up (DEMO_GITEA port)?" >&2; exit 1; }
    (umask 077; printf %s "$tok" > "$TF")
  fi
  # refuse a root or admin token (it could merge into the protected main) before anything is copied
  who=$(curl -fsS -H "Authorization: token $(cat "$TF")" "$GITEA/user" 2>/dev/null) || { echo "the Gitea token for $floor does not work" >&2; exit 1; }
  if printf %s "$who" | python3 -I -c 'import json,sys; u=json.load(sys.stdin); sys.exit(0 if u.get("is_admin") or u.get("login")=="root" else 1)'; then
    echo "refused: the token belongs to an admin or root; use a person* account" >&2; exit 1; fi

  root sh -c 'command -v make >/dev/null && command -v python3 >/dev/null || { apt-get update -qq && apt-get install -y -qq make python3 >/dev/null; }'
  [ -z "${GO_TARBALL:-}" ] || { root sh -c 'rm -rf /usr/local/go && tar -xz -C /usr/local && ln -sf /usr/local/go/bin/go /usr/local/go/bin/gofmt /usr/local/bin/' < "$GO_TARBALL"; }

  # the building, at the commit checked out here: the node's guard.py and permit.py must match
  root sh -c 'mkdir -p /home/herdr/factory-src && chown herdr:herdr /home/herdr/factory-src' < /dev/null
  d sh -c 'mkdir -p /home/herdr/.local/bin'
  git -C "$BUILDING" archive HEAD | d tar -x -C /home/herdr/factory-src
  d sh -c 'cd /home/herdr/factory-src && sh factory/setup.sh >/dev/null && ln -sf /usr/local/bin/hc /home/herdr/.local/bin/hc'
  printf '{"floors":[{"id":"%s","name":"%s","path":"/home/herdr/work/%s","gitea":true,"push":"branches","merge":%s,"roles":["BA","DEV","QA"]}]}' "$floor" "$floor" "$floor" "$MERGE" |
    d sh -c 'f=/home/herdr/factory-src/factory/my/floors.json; if [ -s $f ]; then cat >/dev/null; else cat > $f; fi'
  if [ -r "$BUILDING/factory/my/gateway.env" ]; then
    d sh -c 'umask 077 && cat > /home/herdr/factory-src/factory/my/gateway.env' < "$BUILDING/factory/my/gateway.env"
  else echo "node$n: no gateway.env here, none copied (the node's claude uses its own login)"; fi
  d sh -c 'test -s "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/.credentials.json"' ||
    echo "node$n: claude is not logged in yet: docker compose exec -u herdr node$n claude   (then /login)"
  python3 -I -c '
import json, sys
c = json.load(open(sys.argv[1]))
c["floors"] = {sys.argv[2]: c["floors"].get(sys.argv[2], {"pace": "manual", "weight": 1})}
c["backups"] = []
print(json.dumps(c, indent=2))' "$BUILDING/factory/my/budget.json" "$floor" | d sh -c 'f=/home/herdr/factory-src/factory/my/budget.json; if [ -s $f ]; then cat >/dev/null; else cat > $f; fi'

  # Gitea: tea and git log in with the token on stdin
  d sh -c 'cat > /home/herdr/.local/bin/tea.bin && chmod 755 /home/herdr/.local/bin/tea.bin' < "$TEA_BIN"
  d sh -c 'cat > /home/herdr/.local/bin/tea && chmod 755 /home/herdr/.local/bin/tea' < "$(dirname "$0")/tea-wrapper.sh"
  d sh -c 'T=$(cat); export PATH=$HOME/.local/bin:$PATH; tea logins delete factory >/dev/null 2>&1; tea login add --name factory --url http://gitea:3000 --token "$T" >/dev/null && umask 077 && printf "http://factory:%s@gitea:3000\n" "$T" > ~/.git-credentials && git config --global credential.helper store' < "$TF"
  d sh -c "git config --global user.name 'factory $floor'; git config --global user.email 'factory@nodes.invalid'"
  # FA-144: each agent's git and tea act as <floor>-<role>; the tokens come from the node's root-only copies, on stdin
  d sh -c 'rm -rf "$HOME/.gitea-roles"' < /dev/null
  roles="manager ba dev qa sec infra"
  root test -s /etc/herdr-tokens/write < /dev/null || { roles=; echo "node$n: replies are off, no role accounts" >&2; }
  for role in $roles; do
    if root test -s "/etc/herdr-tokens/$floor-$role" < /dev/null; then
      root cat "/etc/herdr-tokens/$floor-$role" < /dev/null |
        d sh -c "$(cat "$(dirname "$0")/node-role.sh")" node-role "$floor" "$role"
    else echo "node$n: no account token for $floor-$role, it acts as $person" >&2; fi
  done
  root sh -c 'mkdir -p /home/herdr/work && chown herdr:herdr /home/herdr/work'
  d sh -c "[ -d /home/herdr/work/$floor/.git ] || git clone -q http://gitea:3000/factory/$floor.git /home/herdr/work/$floor"

  # FA-085: pre-answer Claude's trust and autocompact prompts for the checkout and the building copy, so the first start has no prompt
  # FA-109: that file lives in the node's claude volume (CLAUDE_CONFIG_DIR), next to the login
  d sh -c 'python3 -I - "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/.claude.json" /home/herdr/work/'"$floor"' /home/herdr/factory-src' < "$(dirname "$0")/claude-trust.py"
  # FA-114: Claude reads ~/.claude.json when CLAUDE_CONFIG_DIR is not in an agent's environment, so answer there too (same keys, merged, safe to repeat)
  d sh -c 'python3 -I - /home/herdr/.claude.json /home/herdr/work/'"$floor"' /home/herdr/factory-src' < "$(dirname "$0")/claude-trust.py"

  # two extra permissions for node managers: message the building manager, use the agent-* helpers
  printf '%s' '{"permissions":{"allow":["Bash(hc send building-manager *)","Bash(agent-*)"]}}' | d sh -c 'mkdir -p ~/.claude && cat > ~/.claude/settings.json'

  # the demo's own <floor>-manager would be left in place of the factory's: remove it so the factory can start one
  d sh -c "hc kill $floor-manager >/dev/null 2>&1; hc rm $floor-manager >/dev/null 2>&1 || true"
  echo "node$n ($floor) ready"
done
