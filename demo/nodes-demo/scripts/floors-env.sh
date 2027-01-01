# FA-196: source this (from the nodes-demo folder) for the real floors' stack: its compose project, files and host ports.
#   FLOORS_PROJECT  default nodes-floors. Another name is a test copy: every port moves, as for the demo (demo-env.sh).
# Ports are FLOORS_SSH_1.. etc, never the demo's DEMO_* a shell may still export (compose reads the DEMO_* set here).
FLOORS_PROJECT=${FLOORS_PROJECT:-nodes-floors}
case $FLOORS_PROJECT in nodes-demo|*[!a-z0-9_-]*|-*|_*) echo "floors-env: FLOORS_PROJECT must be a lower-case name other than nodes-demo" >&2; return 1 2>/dev/null || exit 1 ;; esac
_off=0
[ "$FLOORS_PROJECT" = nodes-floors ] || _off=$(( $(printf %s "$FLOORS_PROJECT" | cksum | cut -d' ' -f1) % 899 + 1 ))
# a test copy's machines in your hc carry its name: node1..3 are the real floors'
FLOORS_NODE_PREFIX=
[ "$FLOORS_PROJECT" = nodes-floors ] || FLOORS_NODE_PREFIX=$FLOORS_PROJECT-
export FLOORS_NODE_PREFIX FLOORS_PROJECT COMPOSE_PROJECT_NAME=$FLOORS_PROJECT COMPOSE_FILE=docker-compose.yml:docker-compose.floors.yml
export DEMO_SSH_1=${FLOORS_SSH_1:-$((2211 + _off))} DEMO_SSH_2=${FLOORS_SSH_2:-$((2212 + _off))} DEMO_SSH_3=${FLOORS_SSH_3:-$((2213 + _off))}
export DEMO_VNC_1=${FLOORS_VNC_1:-$((6091 + _off))} DEMO_VNC_2=${FLOORS_VNC_2:-$((6092 + _off))}
export DEMO_PORT_1=${FLOORS_PORT_1:-$((8091 + _off))} DEMO_PORT_2=${FLOORS_PORT_2:-$((8092 + _off))} DEMO_GITEA=${FLOORS_GITEA:-$((3010 + _off))}
unset _off
