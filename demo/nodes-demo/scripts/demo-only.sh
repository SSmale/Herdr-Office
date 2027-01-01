# FA-196: source this (". scripts/demo-only.sh", from the nodes-demo folder) from a script that acts on a running demo. It picks the
# stack as demo.sh does (DEMO_PROJECT or COMPOSE_PROJECT_NAME, default nodes-demo, and its ports) and refuses what demo.sh refuses:
# a nodes-demo that still holds the real floors, or their old copies. Without it compose takes the folder's name, which is nodes-demo.
. scripts/not-floors.sh
DEMO_PROJECT=${DEMO_PROJECT:-${COMPOSE_PROJECT_NAME:-nodes-demo}}
. scripts/demo-env.sh || exit 2
if [ "$COMPOSE_PROJECT_NAME" = nodes-demo ]; then
  . scripts/stacks.sh
  if unmoved; then echo "refused: the real floors still run in nodes-demo: move them first with scripts/floors.sh move" >&2; exit 2; fi
  if old_copies; then echo "refused: nodes-demo still holds the old copies of your real floors. Once nodes-floors works, remove them: $REMOVE_OLD" >&2; exit 2; fi
fi
