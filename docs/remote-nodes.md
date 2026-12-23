# Agents on a remote node

A floor with `machine` (see `docs/using.md`, "Remote floors") is **read-only** by default: the panel shows its terminals,
branch and last commit, and nothing starts there.

Opening an agent's chat on such a floor works as on a local one: `factory/chat.py json machine/tN` runs `chat.py` on the node (from
`node_factory`), where the agent's transcripts are, through the floor's `via`. Typing into the chat box works the same way: `desk.py type machine/tN` runs the floor's hc, with the same refusal at a prompt.

A node floor with `node_agents` also gets a mailbox terminal named `building-manager` on the node, which only appends the lines sent to it to `state/<floor>/to-building.txt` there; `remote.py state` forwards new lines to this machine's building manager, so a node manager's `hc send building-manager ...` arrives.

A node's open questions, to-dos and notes, and its managers' history days, are copied into `factory/state/<floor>/` by `remote.py state` (the timer runs it every 5 minutes, or every `remote_every` minutes from `factory/my/timer.json`: `{"remote_every": 1}`), so
they are listed and answered like a local floor's. An answer or message is written here, then copied to the node's inbox and
sent to the agent through the floor's hc (`desk.py` `tell`), with the node's own path.

## The flag

`"node_agents": true` on the floor in `factory/my/floors.json` lets `factory/start-floor.sh <floor>` start the floor's
`roles` on the node, with `hc run --bg --on <machine> --cwd <checkout>`. Off (the default) or missing: nothing starts.

`"gitea": true` marks a floor whose repository is on the building's own Gitea: its agents get `roles/_gitea.md` (push branches, open pull requests with `tea`, the manager merges after QA's sign-off) instead of the public-repository branches-only rule.

Start refuses unless the node runs **the same guard as this building**. `remote.py ready <floor>` checks, with
`hc exec --on <machine>`, that under `node_factory` (default `<checkout>/factory`):

- `guard.py` and `permit.py` have the same SHA-256 as this building's;
- every CLI this machine has, of that list, is on the node's PATH;
- `claude-hooks.json` exists and calls that folder's `guard.py`.

Agents there run `claude --permission-mode auto --settings <node_factory>/claude-hooks.json`. No bypass flag, no MCP.
Roles get the floor rules, their role text, and the push and merge rules the floor's settings allow: no push and no
merge unless it has `"push": "branches"` or `"gitea": true` (push branches), and `"merge": true` (the manager merges).

## Making the node match

1. Put this repository (same commit) on the node at the floor's `checkout`, or set `node_factory` to where its `factory/` is.
2. Generate the hooks there: run `factory/setup.sh` on the node, so `claude-hooks.json` carries the node's own paths.
3. Install the same CLIs as on this machine (of `claude`, `git`, `python3`, `hc`, `gh`, `glab`, those this machine has; `CLIS` in `factory/remote.py`), sign Claude Code in; set its gateway settings like the local ones (`factory/gateway-env.sh`).
4. Make `hc` answer at `~/.local/bin/hc` (a symlink is enough): the report scripts call it there.
5. Check: `python3 -I factory/remote.py ready <floor>` prints nothing and exits 0.

Re-run step 1 after any update of this building: a changed `guard.py` makes the node refuse until it is updated too.
