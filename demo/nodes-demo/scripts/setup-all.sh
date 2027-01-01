#!/bin/sh
# FA-106: makes the three nodes of the real floors' stack (project nodes-floors, FA-196; run as scripts/floors.sh setup)
# real remote floors of THIS building, on this Mac. Run it again any time
# (after a guard.py change it updates only the guard on a node that is already a floor; with nothing to do it changes nothing). Docker must be running.
#
#   scripts/floors.sh setup
#
# In order: the demo key, the floors' stack, the machines node1..3 in your hc, the Linux tea binary, the nodes' agents
# (provision-agents.sh on a new node; this building's guard.py/permit.py on a stale one), the Claude token, the three floors, then a ready/state line per floor.
# The key (step 1) comes first so the nodes are started with it once and never restarted for it.
# DEMO ONLY. Key: ~/.ssh/herdr-demo (made here if missing). The script never reads, copies or changes another key and refuses
# a name outside herdr-demo*. Demo Gitea tokens are made by provision-agents.sh into factory/my/demo-tokens (not committed, never printed).
# Claude login is yours. Either set CLAUDE_CODE_OAUTH_TOKEN in the environment you run this from (a long-lived token from `claude
# setup-token`): it is written to ~/.claude-oauth-token (mode 600) of each node's herdr user, readable by the agents there, and sent
# on stdin only, never passed to compose. A node restart empties the file:
# run this again with the token. Or `docker compose exec -u herdr nodeN claude` then /login (the script ends by saying which nodes need one).
# A test copy (FLOORS_PROJECT) adds its machines as <project>-node1..3, needs a building without the real floors (SETUP_BUILDING)
# and does not run `remote.py state`.
# Test hooks (fakes on PATH): SETUP_KEY, SETUP_BUILDING, SETUP_SCRIPTS, SETUP_VENDOR, TEA_URL; HC, DOCKER, PYTHON, SSH_KEYGEN.
set -eu
# compose stores its environment in the config of any container it creates, so no child may inherit the token
token=${CLAUDE_CODE_OAUTH_TOKEN:-}; unset CLAUDE_CODE_OAUTH_TOKEN
here=$(cd "$(dirname "$0")/.." && pwd)
BUILDING=${SETUP_BUILDING:-$(cd "$here/../.." && pwd)}
SCRIPTS=${SETUP_SCRIPTS:-$here/scripts}
HC=${HC:-hc}; DOCKER=${DOCKER:-docker}; PYTHON=${PYTHON:-python3}; SSH_KEYGEN=${SSH_KEYGEN:-ssh-keygen}
DEMO_HUMAN_KEY=${SETUP_KEY:-$HOME/.ssh/herdr-demo}
TEA_VERSION=0.9.2
TEA_URL=${TEA_URL:-https://dl.gitea.com/tea/$TEA_VERSION/tea-$TEA_VERSION-linux-amd64}
NODE_FACTORY=/home/herdr/factory-src/factory
STEP=start
trap 'rc=$?; [ $rc = 0 ] || echo "setup-all: failed at step $STEP" >&2' EXIT
die() { echo "setup-all: $*" >&2; exit 1; }
case $(basename "$DEMO_HUMAN_KEY") in herdr-demo*) ;; *) STEP=key; die "refused: the key must be named herdr-demo*, not $(basename "$DEMO_HUMAN_KEY")" ;; esac
cd "$here"
. "$here/scripts/floors-env.sh"
. "$here/scripts/stacks.sh"
[ -z "$FLOORS_NODE_PREFIX" ] || [ -n "${SETUP_BUILDING:-}" ] || die "a test copy needs a building of its own: set SETUP_BUILDING=<checkout without the real floors>"
compose() { "$DOCKER" compose "$@"; }
dn() { n=$1; shift; compose exec -T -u herdr "node$n" "$@"; } # run as herdr on node N

if [ "$FLOORS_PROJECT" = nodes-floors ] && unmoved; then die "the real floors still run in nodes-demo: move them first with scripts/floors.sh move"; fi

STEP="1 demo key"
if [ ! -f "$DEMO_HUMAN_KEY" ] || [ ! -f "$DEMO_HUMAN_KEY.pub" ]; then
  mkdir -p "$(dirname "$DEMO_HUMAN_KEY")" && chmod 700 "$(dirname "$DEMO_HUMAN_KEY")" 2>/dev/null || true
  rm -f "$DEMO_HUMAN_KEY" "$DEMO_HUMAN_KEY.pub"
  "$SSH_KEYGEN" -q -t ed25519 -N "" -C herdr-demo -f "$DEMO_HUMAN_KEY"
  echo "made $DEMO_HUMAN_KEY"
fi

STEP="2 floors stack"
DEMO_HUMAN_KEY_PUB=$(cat "$DEMO_HUMAN_KEY.pub")
DEMO_HUMAN_KEY=$DEMO_HUMAN_KEY_PUB DEMO_WEB_WARN=1 sh "$SCRIPTS/floors.sh" up >/dev/null # fetches the binaries when vendor/ is missing; a stack that is up stays
pub_key=$(cut -d' ' -f2 "$DEMO_HUMAN_KEY.pub")
for n in 1 2 3; do # the key may have come after the node started
  dn $n sh -c "grep -qF '$pub_key' /home/herdr/.ssh/authorized_keys || cat >> /home/herdr/.ssh/authorized_keys" < "$DEMO_HUMAN_KEY.pub"
done

STEP="3 machines"
state_of() { "$HC" machine ls --json | "$PYTHON" -I -c 'import json,sys
for m in json.load(sys.stdin)["machines"]:
    if m["name"] == sys.argv[1]: print(m["state"])' "$1"; }
for n in 1 2 3; do
  name=${FLOORS_NODE_PREFIX}node$n; st=$(state_of $name)
  eval "port=\$DEMO_SSH_$n"
  via="ssh -p $port -i $DEMO_HUMAN_KEY -o IdentitiesOnly=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=5 herdr@127.0.0.1"
  if [ -z "$st" ]; then "$HC" machine add --name $name --install --via "$via" >/dev/null || die "hc machine add $name failed: is the stack up?"; echo "machine $name added"
  elif [ "$st" != connected ] && ! "$HC" machine login $name >/dev/null 2>&1; then # a recreated node has a new core id: add it again
    "$HC" machine rm $name >/dev/null 2>&1 || true
    "$HC" machine add --name $name --install --via "$via" >/dev/null || die "machine $name is $st and could not be added again"; fi
done
i=0; until [ -z "$(for n in 1 2 3; do [ "$(state_of ${FLOORS_NODE_PREFIX}node$n)" = connected ] || echo x; done)" ]; do
  i=$((i+1)); [ $i -gt 30 ] && die "${FLOORS_NODE_PREFIX}node1-3 are not all connected: see hc machine ls"; sleep 2
done

STEP="4 tea and tokens"
VENDOR=${SETUP_VENDOR:-$here/vendor}
TEA_BIN=$VENDOR/tea-linux-amd64
if [ ! -x "$TEA_BIN" ]; then
  mkdir -p "$VENDOR"
  curl -fsSL -o "$TEA_BIN.part" "$TEA_URL" && curl -fsSL "$TEA_URL.sha256" | cut -d' ' -f1 > "$TEA_BIN.sha" || die "could not download tea ($TEA_URL)"
  [ "$(shasum -a 256 "$TEA_BIN.part" | cut -d' ' -f1)" = "$(cat "$TEA_BIN.sha")" ] || { rm -f "$TEA_BIN.part"; die "tea sha256 mismatch"; }
  rm -f "$TEA_BIN.sha"; chmod 755 "$TEA_BIN.part"; mv "$TEA_BIN.part" "$TEA_BIN"
fi
mkdir -p "$BUILDING/factory/my" && chmod 700 "$BUILDING/factory/my" 2>/dev/null || true

STEP="5 agents on the nodes"
sum_of() { "$PYTHON" -I -c 'import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$1"; }
stale=
for n in 1 2 3; do
  theirs=$(dn $n sh -c "cat $NODE_FACTORY/guard.py $NODE_FACTORY/permit.py 2>/dev/null | sha256sum | cut -d' ' -f1" || true)
  mine=$(cat "$BUILDING/factory/guard.py" "$BUILDING/factory/permit.py" | "$PYTHON" -I -c 'import hashlib,sys;print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())')
  [ "$theirs" = "$mine" ] || stale="$stale $n"
done
fresh=
for n in 1 2 3; do # provisioning kills the node's manager: only a node without the factory, or without its tools (a recreated one)
  has=$(dn $n sh -c 'cd /home/herdr/factory-src 2>/dev/null && test -d factory && test -x ../.local/bin/tea && echo y || echo n')
  [ "$has" = y ] || fresh="$fresh $n"
done
for n in $fresh; do case " $stale " in *" $n "*) ;; *) stale="$stale $n" ;; esac; done
if [ -n "$fresh" ]; then
  [ -r "$BUILDING/factory/my/budget.json" ] || die "factory/my/budget.json is missing: run factory/setup.sh first"
  STACK_CALL=1 NODES=${fresh# } BUILDING=$BUILDING TEA_BIN=$TEA_BIN TOKEN_DIR=$BUILDING/factory/my/demo-tokens sh "$SCRIPTS/provision-agents.sh" >/dev/null
fi
for n in $stale; do # provision-agents.sh sends the committed files: send the ones in this working tree, then rebuild the node's hooks from them
  kept=
  for f in guard.py permit.py; do
    w=$(dn $n sh -c "if [ ! -e $NODE_FACTORY/$f ] || [ -w $NODE_FACTORY/$f ]; then echo y; else echo n; fi")
    if [ "$w" = y ]; then dn $n sh -c "cat > $NODE_FACTORY/$f" < "$BUILDING/factory/$f"
    else kept=1; echo "WARNING: node$n: herdr cannot write $NODE_FACTORY/$f, left as it is" >&2; fi
  done
  dn $n sh -c "cd /home/herdr/factory-src && sh factory/setup.sh >/dev/null"
  [ -z "$kept" ] || continue
  case " $fresh " in *" $n "*) echo "node$n provisioned" ;; *) echo "node$n guard updated" ;; esac
done

STEP="5b claude token"
for n in 1 2 3; do
  if [ -z "$token" ]; then echo "node$n: no Claude token supplied"; continue; fi
  did=$(printf %s "$token" | dn $n sh -c 'umask 077; f=$HOME/.claude-oauth-token; t=$(cat); [ -n "$t" ] || exit 1
if [ "$(cat "$f" 2>/dev/null)" = "$t" ]; then chmod 600 "$f"; echo "already there"; else rm -f "$f"; printf %s "$t" > "$f" && echo written; fi')
  echo "node$n: Claude token $did"
done

STEP="6 floors"
"$PYTHON" -I "$here/scripts/add-demo-floors.py" "$BUILDING"

STEP="6b demo pull request"  # FA-157: one open pull request to comment on, so the README link opens
pr=$(STACK_CALL=1 sh "$here/scripts/seed-demo-pr.sh" 2>&1) && echo "Demo pull request: $pr (log in first: root / toor)" || echo "No demo pull request: $pr"

STEP="6c pollers"  # FA-157: a dead poller means no agent reply in Gitea
STACK_CALL=1 sh "$here/scripts/ensure-poller.sh" || echo "A poller is down: run scripts/floors.sh setup again"

STEP="7 ready and state"
remote() { (cd "$BUILDING" && HC="$HC" "$PYTHON" -I factory/remote.py "$@"); }
# state reads every floor of the building and relays their mailboxes: never from a test copy
[ -n "$FLOORS_NODE_PREFIX" ] || remote state >/dev/null 2>&1 || true
for pair in alpha:node1 beta:node2 gamma:node3; do
  floor=${pair%%:*}; node=$FLOORS_NODE_PREFIX${pair#*:}
  st=$(state_of $node)
  why=$(remote ready $floor 2>&1) && ok=ready || ok="not ready: $(echo "$why" | tail -1)"
  mgr=$("$HC" ls --json | "$PYTHON" -I -c 'import json,sys
for t in json.load(sys.stdin).get("terminals", []):
    if t.get("name") == sys.argv[1] and t["address"].startswith(sys.argv[2] + "/"): print(t["address"]); break' "$floor-manager" "$node")
  if [ -n "$mgr" ]; then lines=$("$HC" read "$mgr" 2>/dev/null | wc -l | tr -d ' '); attach="hc attach $mgr"; else lines=0; attach="no $floor-manager terminal yet"; fi
  echo "$floor: ${st:-not added}, $ok, terminal: $attach, chat log lines: $lines"
done
STEP=done
login=
for n in 1 2 3; do
  [ -n "$(dn $n sh -c 'if [ -s "$HOME/.claude-oauth-token" ] || [ -s "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/.credentials.json" ]; then echo y; fi' 2>/dev/null)" ] || login="$login node$n"
done
[ -z "${login:-}" ] || echo "Claude login still needed (once per node):$login: docker compose exec -u herdr nodeN claude, then /login"
