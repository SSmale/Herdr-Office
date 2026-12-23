# Agents on a remote node

A floor with `machine` (see `docs/using.md`, "Remote floors") is **read-only** by default: the panel shows its terminals,
branch and last commit, and nothing starts there.

Opening an agent's chat on such a floor works as on a local one: `factory/chat.py json machine/tN` runs `chat.py` on the node (from
`node_factory`), where the agent's transcripts are, through the floor's `via`. Typing into the chat box works the same way: `desk.py type machine/tN` runs the floor's hc, with the same refusal at a prompt.

A node floor with `node_agents` also gets a mailbox terminal named `building-manager` on the node, which only appends the lines sent to it to `state/<floor>/to-building.txt` there; `remote.py state` forwards new lines to this machine's building manager, so a node manager's `hc send building-manager ...` arrives.

A node's open questions, to-dos and notes, its managers' history days, its meetings, its tickets and docs (`docs/*.md`, the tickets folder and `docs/adr/`), and today's tokens for the floor are copied into `factory/state/<floor>/` by `remote.py state` (the timer runs it every 5 minutes, or every `remote_every` minutes from `factory/my/timer.json`: `{"remote_every": 1}`), so
they are listed and answered like a local floor's. An answer or message is written here, then copied to the node's inbox and
sent to the agent through the floor's hc (`desk.py` `tell`), with the node's own path.

## What a node floor shows, and what still differs

The Board, Tickets and Docs views, the History and Meetings views, the inbox (questions, to-dos, notes), the chat and the budget
work for a node floor as for a local one. The copy is one way and lands in `factory/state/<floor>/`: `mirror/` (the node
checkout's docs and tickets, which `board.py` reads as it reads a local checkout), `history/`, `meetings/` and `tokens.json`.
Each is as old as the last `remote.py state` run (`remote_every`).

Still different:

- The tickets are the node checkout's files as they are on disk, not its `main` branch. The roadmap's increment line, ticket
  sections and the Docs tabs use that copy.
- Up, Down, Park and Comment on a node floor's ticket change the copy, which the next copy overwrites: ticket FA-080.
- Spend counts only if the node runs `tokens.py` (its timer); without it the floor shows no tokens.
- A message you send goes to the floor's manager through its hc as before; the node's own `inbox/` is not copied back.
- No Start floor, Product page, Pace or build-status (CI) buttons: those need a local checkout.
- The node's `board.json` is not copied: this machine's `board.py` builds the Board from the copied tickets.

## The flag

`"node_agents": true` on the floor in `factory/my/floors.json` lets `factory/start-floor.sh <floor>` start the floor's
`roles` on the node, with `hc run --bg --on <machine> --cwd <checkout>`. Off (the default) or missing: nothing starts.

`"gitea": true` marks a floor whose repository is on the building's own Gitea: its agents get `roles/_gitea.md` (push branches, open pull requests with `tea`, the manager merges after QA's sign-off) instead of the public-repository branches-only rule. Its tickets are Gitea issues too (one per ticket, labels `status/<x>` and `priority/<n>`, the ticket text in the body, a closed issue is done); `remote.py pull` reads them with `tea issues list` into the copy the Board shows, an issue winning over a file of the same id, and the dev agent picks up only the issue assigned to it. A floor without `"gitea"` keeps ticket files. The `tea` JSON field names are not yet checked against a live Gitea.

Start refuses unless the node runs **the same guard as this building**. `remote.py ready <floor>` checks, with
`hc exec --on <machine>`, that under `node_factory` (default `<checkout>/factory`):

- `guard.py` and `permit.py` have the same SHA-256 as this building's;
- the CLIs the floor's forge needs are on the node's PATH: always `hc`, `git`, `python3` and `claude` (`codex` on a floor with `"agent": "codex"`), plus `glab` for `"gitlab": true` or `gh` for a floor that pushes or merges on GitHub; a Gitea floor (`"gitea": true`) or a local-merge floor (`"local": true`) needs no `gh` or `glab` (`needed_clis` in `factory/remote.py`);
- the node answers (otherwise it says `unreachable`);
- `claude-hooks.json` exists and calls that folder's `guard.py`.

Agents there run `claude --permission-mode auto --settings <node_factory>/claude-hooks.json`. No bypass flag, no MCP.
Roles get the floor rules, their role text, and the push and merge rules the floor's settings allow: no push and no
merge unless it has `"push": "branches"` or `"gitea": true` (push branches), and `"merge": true` (the manager merges).

## Making the node match

1. Put this repository (same commit) on the node at the floor's `checkout`, or set `node_factory` to where its `factory/` is.
2. Generate the hooks there: run `factory/setup.sh` on the node, so `claude-hooks.json` carries the node's own paths.
3. Install the CLIs the floor needs (see above: only its own forge's), sign Claude Code in; set its gateway settings like the local ones (`factory/gateway-env.sh`).
4. Make `hc` answer at `~/.local/bin/hc` (a symlink is enough): the report scripts call it there.
5. Check: `python3 -I factory/remote.py ready <floor>` prints nothing and exits 0.

Re-run step 1 after any update of this building: a changed `guard.py` makes the node refuse until it is updated too.

## Try it with the demo
`demo/nodes-demo/` runs three node floors (`alpha`, `beta`, `gamma`) in Docker with a Gitea server, bound to 127.0.0.1. Start it with `demo/nodes-demo/scripts/demo.sh` and copy `demo/nodes-demo/floors.example.json` into `factory/my/floors.json`. `scripts/provision-agents.sh` is run by hand; it widens what a node manager may `hc send` and hands out a demo Gitea token, so read it first. The demo has been built, not yet run end to end: the QA run is the open step.

## Adding a machine floor, and why a card says it is not ready

A machine floor gets the set-up a local floor gets, through one path (`add_floor.init_floor`): manual pace and weight 1 in
`my/budget.json`, its inbox folder and its state folder. Adding it with the panel's Add floor, `add_floor.py`,
`remote.py add` or a `floors.json` entry all end there: the entry is noticed by the next `remote.py state` pass, and a
floor with `"node_agents": true` and a ready node then has its `roles` started once.

`remote.py state` writes the reason a floor is not ready to `state/<floor>/not-ready.txt` (the missing tool, the
unreachable node, a guard that differs, or "ready, no agents running yet") and removes it when there is none. The
floor's card in the panel shows that line in place of "empty" while nothing is working or waiting.
