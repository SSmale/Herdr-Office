# FA-196: source this from a script that acts on the demo. It stops the script when the environment names the real floors' stack.
case "${DEMO_PROJECT:-} ${COMPOSE_PROJECT_NAME:-}" in
  *nodes-floors*) echo "refused: nodes-floors is the real floors' stack; this is a demo script (the real stack: scripts/floors.sh)" >&2; exit 2 ;;
esac
