#!/bin/sh
# FA-078: read-only checks that a machine reached with hc works as a remote floor.
# Usage: sh factory/remote-prove/prove-machine.sh <machine> [<floor>]
# Creates nothing and changes nothing on the machine; it only lists, reads and prints. Run it from the repository root.
set -u
machine=${1:?usage: prove-machine.sh <machine> [<floor>]}
floor=${2:-}
fail=0
step() { printf '\n== %s\n' "$1"; }
ok() { printf 'ok    %s\n' "$1"; }
bad() { printf 'FAIL  %s\n' "$1"; fail=1; }

step "1 machine is connected (hc machine ls)"
if hc machine ls --json 2>/dev/null | grep -q "\"$machine\""; then
  hc machine ls --json | grep -q 'connected' && ok "listed and connected" || bad "listed but not connected: hc machine login $machine"
else
  bad "not listed: hc machine add --name $machine --install --via \"ssh -i ~/.ssh/<key> <user>@<host>\""
fi

step "2 discover (reads this Mac's hc ls, no ssh to the node)"
python3 -I factory/remote.py discover "$machine" && ok "discover ran" || bad "discover failed"

if [ -n "$floor" ]; then
  step "3 node state for floor $floor"
  python3 -I factory/remote.py state && ok "state written" || bad "state failed"
  step "4 ready for agents (only matters with node_agents)"
  python3 -I factory/remote.py ready "$floor" && ok "ready" || printf 'note  not ready (the line above says why); fine for a read-only floor\n'
  step "5 consolidate check (read-only)"
  python3 -I factory/consolidate.py check "$floor" || printf 'note  not safe to leave yet (see above)\n'
else
  printf '\nGive a floor as the second argument to run the state, ready and consolidate checks.\n'
fi

[ "$fail" = 0 ] && printf '\nALL PASSED\n' || printf '\nSOMETHING FAILED (see FAIL lines)\n'
exit "$fail"
