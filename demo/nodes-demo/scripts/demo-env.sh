# FA-158: source this (". scripts/demo-env.sh", from the nodes-demo folder). It picks the compose project and the host ports.
#   DEMO_PROJECT      default nodes-demo = the human's own stack (today's names and ports). A compose project name defaults to the
#                     folder name, so a run from a worktree used to be the SAME project and recreated the human's nodes.
#   DEMO_PORT_OFFSET  only with another project: added to every host port. Default: 1..899 worked out from the project name.
# A port already set (DEMO_SSH_1, DEMO_PORT_1, ...) is kept. Pure: it only sets variables (and returns 1 on a bad value).
DEMO_PROJECT=${DEMO_PROJECT:-nodes-demo}
case $DEMO_PROJECT in *[!a-z0-9_-]*|-*|_*|"") echo "demo-env: DEMO_PROJECT must be lower-case letters, digits, - or _" >&2; return 1 2>/dev/null || exit 1 ;; esac
if [ "$DEMO_PROJECT" = nodes-demo ]; then
  [ -z "${DEMO_PORT_OFFSET:-}" ] || { echo "demo-env: DEMO_PORT_OFFSET needs another DEMO_PROJECT: the default stack keeps its ports" >&2; return 1 2>/dev/null || exit 1; }
  _off=0
else
  _off=${DEMO_PORT_OFFSET:-$(( $(printf %s "$DEMO_PROJECT" | cksum | cut -d' ' -f1) % 899 + 1 ))}
  case $_off in ''|*[!0-9]*) echo "demo-env: DEMO_PORT_OFFSET must be a number" >&2; return 1 2>/dev/null || exit 1 ;; esac
fi
export COMPOSE_PROJECT_NAME=$DEMO_PROJECT
export DEMO_SSH_1=${DEMO_SSH_1:-$((2201 + _off))} DEMO_SSH_2=${DEMO_SSH_2:-$((2202 + _off))} DEMO_SSH_3=${DEMO_SSH_3:-$((2203 + _off))}
export DEMO_VNC_1=${DEMO_VNC_1:-$((6081 + _off))} DEMO_VNC_2=${DEMO_VNC_2:-$((6082 + _off))}
export DEMO_PORT_1=${DEMO_PORT_1:-$((8081 + _off))} DEMO_PORT_2=${DEMO_PORT_2:-$((8082 + _off))} DEMO_GITEA=${DEMO_GITEA:-$((3000 + _off))}
unset _off
