#!/bin/sh
# The node's `tea`, installed by provision-agents.sh. FA-140: tea 0.9.2 crashes at random under qemu without GOGC=off.
# FA-144: a role's agent acts as its own account, and a refused merge says which role and merge mode refused it (tea does not).
d=$HOME/.gitea-roles/${AGENT_ROLE:-none}
[ ! -d "$d/tea" ] || export XDG_CONFIG_HOME="$d"
GOGC=off "$(dirname "$0")/tea.bin" "$@"
rc=$?
case "$rc:${1:-} ${2:-}" in
  0:*) ;;
  *:pull*' merge'|*:pull*' m'|*:'pr merge'|*:'pr m')
    [ ! -s "$d/account" ] || python3 -I "$HOME/factory-src/factory/gitea_roles.py" refused "$(cat "$d/account")" >&2 ;;
esac
exit $rc
