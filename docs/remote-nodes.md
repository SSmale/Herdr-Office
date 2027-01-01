# Agents on a remote node

A floor with `machine` (see `docs/using.md`, "Remote floors") is **read-only** by default: the panel shows its terminals,
branch and last commit, and nothing starts there.

Opening an agent's chat on such a floor works as on a local one: `factory/chat.py json machine/tN` runs `chat.py` on the node (from
`node_factory`), where the agent's transcripts are, through the floor's `via`. Typing into the chat box works the same way: `desk.py type machine/tN` runs the floor's hc, with the same refusal at a prompt.

A node floor with `node_agents` also gets a mailbox terminal named `building-manager` on the node, which only appends the lines sent to it to `state/<floor>/to-building.txt` there; `remote.py state` forwards new lines to this machine's building manager, so a node manager's `hc send building-manager ...` arrives.

A node's open questions, to-dos and notes, its managers' history days, its meetings, its tickets and docs (`docs/*.md`, the tickets folder and `docs/adr/`), and today's tokens for the floor (the node's `tokens.json` if it has one, else counted here from the node's Claude session logs read with `hc exec`, so the node needs no `tokens.py`) are copied into `factory/state/<floor>/` by `remote.py state` (the timer runs it every 5 minutes, or every `remote_every` minutes from `factory/my/timer.json`: `{"remote_every": 1}`), so
they are listed and answered like a local floor's. An answer or message is written here, then copied to the node's inbox and
sent to the agent through the floor's hc (`desk.py` `tell`), with the node's own path.

## The access layer
A feature reaches a floor's files only through these entry points; `factory/test_floor_reads.py` (Python) and `factory/test_remote_access.py` (panel) fail on a bypass, each allow-list entry carrying its reason.

- `board.root_of(floor)`: the floor's checkout, or a node floor's copy under `state/<floor>/mirror/` (tickets, docs, roadmap).
- `remote.py` `fetch`, `pull`, `state`, `relay`: read the node through `hc exec --on` and write the copy (mirror, history, meetings, `tokens.json`).
- `desk.py` and `chat.py`: chat, typing and answers, run on the node through the floor's `via`.
- the panel's `run(via, ...)` in `status.js`, and the state mirror files it reads.

## What a node floor shows, and what still differs

The Board, Tickets and Docs views, the History and Meetings views, the inbox (questions, to-dos, notes), the chat and the budget
work for a node floor as for a local one. The copy is one way and lands in `factory/state/<floor>/`: `mirror/` (the node
repository's docs and tickets as they are on its `main` branch, or its default branch if there is none, never a work branch or an uncommitted edit; the card says `tickets from main at <sha>`; `board.py` reads it as it reads a local checkout), `history/`, `meetings/` and `tokens.json`.
Each is as old as the last `remote.py state` run (`remote_every`), except what you act on: the open questions, to-dos and notes, and the node's own `inbox/` (a message its agent wrote), are read live by `remote.py live <floor>` when you pick the floor in the inbox (and the managers' history, when you open History), and reused for 5 seconds so the node is not hammered. A message already in this machine's `inbox/<floor>/` is never replaced. The floor's card shows `live <n> s ago`, or `node unreachable, showing the copy from <n> s ago` when the read fails (`state/<floor>/live.json`).

Still different:

- Start floor, Product page, Pace and the build state work as for a local floor. Start floor runs `start-floor.sh`, which starts the
  roles on the node when `node_agents` is on; otherwise the card says why (the reason `remote.py ready` gives). The Product page and
  Pace live in this building (`factory/my/briefs/`, `factory/my/budget.json`). The build state of a Gitea floor is its open pull
  requests' commit checks, asked through the node by `remote.py state` (`factory/state/ci-remote/<floor>.json`) and shown by
  `ci.py` like any floor's; a floor with no checks says "no CI" on its card. `herdr-app do factory.power-<floor>` presses Start floor.
- The node's `board.json` is not copied: this machine's `board.py` builds the Board from the copied tickets.

Up, Down, Park and Comment on a node floor's ticket edit the node checkout's file through `hc exec` (no commit; the node's own agents commit), then the copy. A node that cannot be reached changes nothing.

## The flag

`"node_agents": true` on the floor in `factory/my/floors.json` lets `factory/start-floor.sh <floor>` start the floor's
`roles` on the node, with `hc run --bg --on <machine> --cwd <checkout>`. Off (the default) or missing: nothing starts.

`"gitea": true` marks a floor whose repository is on the building's own Gitea: its agents get `roles/_gitea.md` (push branches, open pull requests with `tea`, the manager merges after QA's sign-off) instead of the public-repository branches-only rule. Its tickets are Gitea issues too (one per ticket, labels `status/<x>` and `priority/<n>`, the ticket text in the body, a closed issue is done); `remote.py pull` reads them with `tea issues list` into the copy the Board shows, an issue winning over a file of the same id, and the dev agent picks up only the issue assigned to it. A floor without `"gitea"` keeps ticket files. The `tea` JSON field names are not yet checked against a live Gitea.

Start refuses unless the node has **every file a start needs, the same as this building's**. `remote.py ready <floor>` asks,
with one `hc exec --on <machine>`, that under `node_factory` (default `<checkout>/factory`):

- every file on the list has this building's SHA-256. The list is worked out from the scripts by `factory/nodefiles.py`
  (what `start-floor.sh`, the hooks, `report.py` and the scripts the building runs there, such as `chat.py`, import or
  name), so a new script needs no entry by hand. `claude-hooks.json` carries the node's own path;
- `my/budget.json` is there with the node floor's part of this building's, and `my/floors.json` is there;
- `hc` is at `~/.local/bin/hc`, the path `start-floor.sh` and the hooks call;
- the CLIs the floor's forge needs are on the node's PATH: always `hc`, `git`, `python3` and `claude` (`codex` on a floor with `"agent": "codex"`), plus `glab` for `"gitlab": true` or `gh` for a floor that pushes or merges on GitHub; a Gitea floor (`"gitea": true`) or a local-merge floor (`"local": true`) needs no `gh` or `glab` (`needed_clis` in `factory/remote.py`);
- the node answers (otherwise it says `unreachable`).

It names each missing and each differing file.

Agents there run `claude --permission-mode auto --settings <node_factory>/claude-hooks.json`. No bypass flag, no MCP.
Roles get the floor rules, their role text, and the push and merge rules the floor's settings allow: no push and no
merge unless it has `"push": "branches"` or `"gitea": true` (push branches), and `"merge": true` (the manager merges).

## Making the node match

1. Put this repository (same commit) on the node at the floor's `checkout`, or set `node_factory` to where its `factory/` is.
2. Generate the hooks there: run `factory/setup.sh` on the node, so `claude-hooks.json` carries the node's own paths.
3. Install the CLIs the floor needs (see above: only its own forge's), sign Claude Code in; set its gateway settings like the local ones (`factory/gateway-env.sh`).
4. Make `hc` answer at `~/.local/bin/hc` (a symlink is enough): the report scripts call it there.
5. Give the node `my/floors.json` (its own floor) and `my/budget.json` trimmed to that floor (this building's `paces`, `week`, Opus limits and that floor's entry, no other floor's id). With a `container` the sync below makes both.
6. Check: `python3 -I factory/remote.py ready <floor>` prints nothing and exits 0.

Re-run step 1 after any update of this building, or let the sync below keep the files in step: any changed file on the list makes the node refuse until it is updated too.

## Keeping a node in step (FA-184)
`python3 -I factory/sync-nodes.py <floor>` compares, through the floor's `via`, every file a start needs (the list above) and the node's part of `my/budget.json` (limits, paces, week and its own floor, no other floor's id; never `offline`) with this building's, and writes each that is missing or differs. `--check` only says what is missing or differs, naming the node; the health check names the same.

- All files are copied beside their targets first and then renamed by one command: a failed or cut-off sync changes nothing on the node, so its guard is never left beside half an update.
- Writing is for node containers only: the floor needs `"container": "<docker container>"`. The files are written as root with `docker exec`, owned by the node's `herdr` user (`node_user` to change it), and only after the container shows a random value just written through the floor's `via` (a hostname is the same in every copy of a compose stack). A floor with no container is compared and reported, never changed.
- Then idle agents whose start command differs from what this building's `start-floor.sh` gives over the node's own settings are restarted through it (`start-floor.sh <floor> --print` and `--only=<agent>`). A working agent is left, and so is one the new command would restrict less. An agent stopped but not started again is started by the next run.
- The node's own `factory/my/floors.json` is never changed once it exists: what start-floor.sh grants from it (push, merge, roles) stays as the node has it ([FA-185](tickets/FA-185.md)). A missing one is made for that floor only: `merge` false, no token reference, push to branches only where the building's entry pushes.
- The timer syncs every floor with a container every 10 minutes; a node that does not answer is skipped. The last report is in `factory/state/<floor>/sync.txt`.
- If Claude's classifier refuses, type the line yourself: `! python3 -I factory/sync-nodes.py <floor> --check`, then `! python3 -I factory/sync-nodes.py <floor>`.

## Shrink three nodes to one
Once the epic is tested you may keep one node and move the other floors onto it. Nothing here deletes anything; the old node, its repo and its volume stay until you remove them by hand, so the undo is to put the floor's entry back in `my/floors.json`.

1. Pick the floor that stays where it is: the one with the most real work in Gitea (tickets, pull request review, merge). The other floors move to that node.
2. For each floor that moves, run `python3 -I factory/consolidate.py check <floor>`. It prints one line per problem and exits 1: uncommitted files, commits on branches not pushed anywhere, a ticket that is not a Gitea issue, an open question or to-do of the floor. Fix each, then run it again until it says `safe to leave`.
3. Run `python3 -I factory/consolidate.py plan <floor> <kept-node>`. It prints the steps with the exact commands (create the repo on the kept node, push every branch, take the floor off the old node in `my/floors.json`, `remote.py add` it on the kept node, start its agents) and runs none of them. Run them one by one; each step is safe to stop after.
4. Try the floor on the kept node end to end: a ticket in Gitea, a pull request reviewed, a merge.
5. Only then stop the old node (`docker compose down` keeps its volumes) and, when you are sure, delete the volume yourself.

## Try remote floors on this Mac
A test run never uses the default compose project: `DEMO_PROJECT=<name> demo/nodes-demo/scripts/qa-demo.sh up` (own containers, volumes and ports; it refuses `nodes-demo`). See the demo README, "Testing without touching the human's stack".
Your real node floors run in a stack of their own, `nodes-floors`, apart from the demo (FA-196): recreating, resetting or testing the demo changes nothing on them.

One command sets up three nodes as real remote floors of this building: `demo/nodes-demo/scripts/floors.sh setup` (Docker running; run it again any time, it changes nothing when there is nothing to do).
A demo web page that never shows its floor is a warning with its URL, and setup goes on.
In order it makes the demo key `~/.ssh/herdr-demo` (never touches another key), starts the `nodes-floors` stack, adds `node1`, `node2`, `node3` with `hc machine add`, fetches the Linux `tea`
(checked against its published sha256, kept under the uncommitted `vendor/`), runs `provision-agents.sh` for each node without the factory or its tools (a new or recreated one) and copies this building's `guard.py` and `permit.py` to each node whose copy differs
(the node's hooks are rebuilt from them by its own `setup.sh`; a node that is already a floor keeps its state, settings and manager, and a guard file `herdr` cannot write is left as it is and named in a warning, so that node stays not ready. A code update on such a node is `factory/sync-nodes.py <floor>`), adds the floors `alpha`, `beta`, `gamma` through the ordinary add path (`add_floor.init_floor`) and prints one line per floor:
connected, ready (`remote.py ready`), the attach command and the manager's chat lines. A step that fails stops it with `setup-all: failed at step <n> <name>`.
A node holds the people's public keys only, so an agent on one node cannot ssh to another floor's node. A stack made
before FA-187 needs new keys: see the [demo's README](../demo/nodes-demo/README.md).
Demo Gitea tokens go to `factory/my/demo-tokens` and are never printed. The one human step is the Claude login, one of two ways:
- A long-lived token (`claude setup-token`) in `CLAUDE_CODE_OAUTH_TOKEN` in the environment you run the script from: it is written to `~/.claude-oauth-token` (mode 600) of each node's `herdr` user, and the script says `written` or `already there` per node. It goes on stdin, never on a command line or in the output. The agents on that node can read it, as they can a `/login`. The script does not pass it to `docker compose`, so no container stores it. A node restart empties the file, so run the script with the token again.
- `claude /login` once per node, kept in the node's `claudeN` volume, so `floors.sh recreate` does not lose it; it also keeps each node's factory folder (state, inbox, settings) and checkouts. The script ends by naming the nodes that still need it.
Check in the panel: `herdr-app do factory.floor-state alpha` prints nothing when the floor is connected; `herdr-app do "factory.peek-action node1/<terminal>"` puts the attach command on the clipboard.
Floors set up before FA-196 still run in `nodes-demo`: move them once with `demo/nodes-demo/scripts/floors.sh move` (see the demo's README).
To add an instance of your own see [how-to-remote-instance.md](how-to-remote-instance.md).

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

Before any of that, the machine itself can be missing (FA-105). The state pass reads `hc machine ls --json` and writes one of two lines, with the fix, to the same file:

- `machine <name> is not added: run hc machine add <name> <ssh-target>`
- `machine <name> is not connected: run hc machine login <name>`

The card shows it; the agent's **Terminal** button stays but reads `Terminal (off)` and says the line instead of opening a tab; the chat shows it where the log would be empty. A floor with a `via` is left out (its machine belongs to that other `hc`). Fixing the machine clears it at the next `remote.py state` run. Check it with `herdr-app do factory.floor-state <floor>` (the card line), `factory.peek-action <address>` (the line, or the attach command when the machine is up) and `factory.chat-<agent name>`.

The Building draws a window pane per agent on a remote floor's slab, in the agent's state colour (UX-148), fitted to the slab's eight painted windows; a floor whose node is not added or not connected is drawn broken, with no panes. A node may label an agent's role in any case (`manager`, `dev`): the panel reads it as MGR, DEV and gives the agent its desk.

## A lost connection (FA-108)
Every call through a floor's `via` is cut off after 5 s (an `ssh` via also gets `ConnectTimeout=3`), and the panel reads all floors at once, so one lost node never freezes the office. That floor's card says `unreachable: its machine did not answer, the last good state is shown`; it clears by itself at the next refresh once the connection is back. Check it with `herdr-app do factory.floor-state <floor>` (prints that line) and `herdr-app do factory.refresh-time` (puts the milliseconds one refresh took on the clipboard).
