#!/bin/sh
# ND-020, the demo's nodes as machines demo1..3 (node1..3 are the real floors', FA-196): run on YOUR computer (where your Herdr app and hc live) after scripts/demo.sh was started with DEMO_HUMAN_KEY.
# Adds demo1..3 (ssh on 127.0.0.1:2201..2203, DEMO_SSH_1..3) as machines of your hc, so the app shows each floor's space with
# its manager/dev/qa terminals under that machine. Idempotent. Usage: scripts/add-to-my-app.sh [private-key (default ~/.ssh/id_ed25519)]
# The floors are named "<floor> (remote)" (space.rename) only when the app is open and the name does not already end in (remote). Tabs still named 1/2/3 are named Manager/Dev/QA.
set -eu
key=${1:-$HOME/.ssh/id_ed25519}
case $key in /*) ;; *) key=$PWD/$key ;; esac
cd "$(dirname "$0")/.."
. scripts/demo-only.sh
[ -f "$key" ] || { echo "no private key $key (pass it as the first argument; its .pub must be the DEMO_HUMAN_KEY given to demo.sh)" >&2; exit 1; }
HC=${HC:-hc}; APP=${APP:-herdr-app}
i=0; fail=0
for n in demo1 demo2 demo3; do
  i=$((i+1)); eval "port=\${DEMO_SSH_$i:-220$i}"
  via="ssh -p $port -i $key -o IdentitiesOnly=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=5 herdr@127.0.0.1"
  st=$($HC machine ls --json | jq -r --arg n "$n" '.machines[]|select(.name==$n)|.state')
  if [ -z "$st" ]; then
    $HC machine add --name "$n" --install --via "$via" >/dev/null && echo "machine $n added" || { echo "FAILED: hc machine add $n (is the stack up, and is your key in DEMO_HUMAN_KEY?)" >&2; fail=1; continue; }
  elif [ "$st" != connected ]; then
    $HC machine login "$n" >/dev/null 2>&1 && echo "machine $n logged in again" || echo "machine $n is $st" >&2
  else echo "machine $n already connected"; fi
done
sleep 2
$HC ls --json | jq -r '.terminals[]|select(.address|test("^demo[0-9]/"))|"\(.address)  \(.name)"' | sort
# Name the floors "<floor> (remote)" in the app. The app already groups spaces under their machine's name, but only the floor name
# says "remote" to a person. Only when the window is open, and only for a space on a machine that still has its plain name.
if $APP ls >/dev/null 2>&1; then
  $APP ls | jq -r '.spaces[]|select(.machine != null and .machine != "" and (.name|endswith("(remote)")|not))|"\(.id)\t\(.name)"' | while IFS="$(printf '\t')" read -r id name; do
    $APP do space.rename --id "$id" --name "$name (remote)" >/dev/null && echo "space $id named \"$name (remote)\""
  done
  # Tabs of a floor show as 1/2/3: name them after the role (Manager, Dev, QA) when the name is still a bare number.
  $APP ls | jq -r '.spaces[]|select(.machine != null and .machine != "")|.tabs[]|select(.name|test("^[0-9]+$"))|select(.terminals[0].name != null)|"\(.id)\t\(.terminals[0].name|split("-")|last|ascii_upcase[:1] + .[1:] | if . == "Qa" then "QA" else . end)"' | while IFS="$(printf '\t')" read -r id role; do
    $APP do tab.rename --id "$id" --name "$role" >/dev/null && echo "tab $id named \"$role\""
  done
else echo "the Herdr app is not open: open it, then run this again to name the floors (remote)"; fi
[ $fail = 0 ]
