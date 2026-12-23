# The three files to see before the bundle is built (FA-064 epic)

Plain words, from reading the bundle (read only). Nothing here is written to the factory yet. `guard.py` and `permit.py` are not changed by the bundle.

## 1. `factory/start-floor.sh` (FA-066, FA-067, FA-070)
What changes, each only where a floor opts in:
- **Machine floor** (`machine` set): starts nothing here; runs `remote.py start`, which starts roles on the node only if `node_agents` is true and the node's `guard.py`/`permit.py` match this building's (SHA-256), with auto permission mode, no bypass flag, no MCP.
- **Gateway:** every agent starts through `gateway-env.sh`, which sets the gateway from `factory/my/gateway.env` and does nothing if that file is missing.
- **No Remote Control:** a manager skips `--remote-control` if `factory/my/no-remote-control` exists.
- **Second dev:** `DEV2` in a floor's roles starts a second dev.
- **Codex roles** (`CXR`, `CXS`, `CXT`): started with `gateway-codex.sh`, the Codex CLI. **Its own sandbox replaces the guard hooks for those agents**: this is the one real loosening, and only for a floor that lists those roles.
- **Local merge:** see file 2.

## 2. `factory/roles/_local-merge.md` (FA-068)
Three lines added to a manager's prompt, only on a local-only floor with `merge` on: the manager merges a reviewed, tested branch into main itself and does not ask the human to merge. Today the manager asks.

## 3. `provision-agents.sh` (FA-073, demo only)
Run by hand against the Docker demo, never by the factory. For each node it: copies `tea` in and logs it into the demo Gitea with a token passed on stdin; clones the floor's repository; and writes node settings that let node managers run `hc send building-manager *` and `agent-*` helpers. The token is the human's, kept in a file only they read. Not run here.

## Decision wanted
One OK for these three, or say which to change.
